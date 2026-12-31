"""Scoped static HTML accessibility inspection. No rendered DOM, execution or network."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass,field,asdict
from html import unescape
from html.parser import HTMLParser
import argparse,json,re
from pathlib import Path

RULES={
 "b5c3f8":("HTML page language declaration","3.1.1"),
 "2779a5":("Non-empty HTML page title","2.4.2"),
 "23a2a8":("Image name or decorative markup","1.1.1"),
}
PASS="PASS";FAIL="FAIL";NA="INAPPLICABLE";MANUAL="NEEDS MANUAL"
VOID=set("area base br col embed hr img input link meta param source track wbr".split())
INERT={"template","svg","math","iframe","object","noscript","textarea","xmp","noembed","noframes","plaintext"}
UNSUPPORTED={"table","thead","tbody","tfoot","tr","td","th","select","option","optgroup","plaintext","noscript","frameset","frame"}
ASCII="\t\n\f\r "
P_IMPLICIT_CLOSE=set("address article aside blockquote details dialog div dl fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hgroup hr main menu nav ol p pre search section table ul".split())
HTML_REPAIR_REPEAT={"a", "button", "form", "nobr"}
HEAD_ALLOWED={"base","basefont","bgsound","link","meta","title","noscript","noframes","style","script","template"}

def idref_tokens(value):
    # ID references are split on ASCII whitespace; NBSP can be part of one ID.
    return re.findall(r"[^\t\n\f\r ]+",value or "")
def clean(s):return (s or "").strip(ASCII)
@dataclass(eq=False)
class Node:
    tag:str
    attrs:dict
    line:int
    col:int
    raw:str
    parent:Node|None=None
    children:list=field(default_factory=list)
    text:list=field(default_factory=list)
    def ancestors(self):
        n=self.parent
        while n is not None:
            yield n;n=n.parent

class SourceParser(HTMLParser):
    # HTMLParser otherwise parses markup-like text within title/textarea as tags.
    CDATA_CONTENT_ELEMENTS=("script","style","title","textarea","iframe","xmp","noembed","noframes")
    def __init__(self):
        super().__init__(convert_charrefs=True);self.stack=[];self.nodes=[];self.issues=[]
    def handle_starttag(self,tag,attrs):
        if len(self.nodes)>=5000 or len(self.stack)>=100:raise ValueError("Input complexity limit (5,000 tags / 100 nesting levels).")
        line,col=self.getpos()
        keys=[k for k,v in attrs]
        if len(keys)!=len(set(keys)):self.issues.append(f"Duplicate attributes at line {line}.")
        node=Node(tag,{k:(v if v is not None else "") for k,v in attrs},line,col+1,self.get_starttag_text()[:500],self.stack[-1] if self.stack else None)
        if node.parent:node.parent.children.append(node)
        self.nodes.append(node)
        if not self.inert(node):
            ancestor_tags={a.tag for a in node.ancestors()}
            if tag in P_IMPLICIT_CLOSE and "p" in ancestor_tags:
                self.issues.append(f"Implicit paragraph closing at line {line}.")
            if tag in HTML_REPAIR_REPEAT and tag in ancestor_tags:
                self.issues.append(f"Nested <{tag}> may cause browser repair at line {line}.")
            if tag in {"li","dd","dt"}:
                # A new, explicitly nested list can legally contain its own items.
                item_tags={"li"} if tag=="li" else {"dd","dt"}
                boundary={"ul","ol","menu"} if tag=="li" else {"dl"}
                for ancestor in node.ancestors():
                    if ancestor.tag in boundary:break
                    if ancestor.tag in item_tags:
                        self.issues.append(f"Nested list item may cause browser repair at line {line}.");break
            if tag in {"h1","h2","h3","h4","h5","h6"} and ancestor_tags.intersection({"h1","h2","h3","h4","h5","h6"}):
                self.issues.append(f"Nested heading may cause browser repair at line {line}.")
            if "head" in ancestor_tags and tag not in HEAD_ALLOWED:
                self.issues.append(f"Unexpected <{tag}> inside head at line {line}; possible browser repair.")
        if (tag in UNSUPPORTED and not self.inert(node)) or tag in {"foreignobject","annotation-xml"}:self.issues.append(f"Unsupported browser parsing context <{tag}> at line {line}.")
        if tag not in VOID:self.stack.append(node)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:
            if not self.inert(self.nodes[-1]):self.issues.append(f"Self-closing non-void HTML element at line {self.nodes[-1].line}.")
            self.handle_endtag(tag)
    def handle_endtag(self,tag):
        if tag in VOID:self.issues.append(f"Unexpected closing void element at line {self.getpos()[0]}.");return
        if self.stack and self.stack[-1].tag==tag:self.stack.pop()
        else:
            self.issues.append(f"Unbalanced closing </{tag}> at line {self.getpos()[0]}.")
            for idx in range(len(self.stack)-1,-1,-1):
                if self.stack[idx].tag==tag:
                    del self.stack[idx:];break
    def handle_data(self,d):
        if self.stack:self.stack[-1].text.append(unescape(d) if self.stack[-1].tag in {"title","textarea"} else d)
    @staticmethod
    def inert(n):
        return any(a.tag in INERT for a in n.ancestors())
    def finish(self,source):
        self.feed(source);self.close()
        if self.stack:self.issues.append("Unclosed elements; browser repair requires inspection.")
        return self

@dataclass
class Finding:
    rule:str
    status:str
    line:int|None
    column:int|None
    target:str
    evidence:str
    reason:str
    recommendation:str

def finding(rule,status,node,reason,recommendation="",evidence=None):
    return Finding(rule,status,node.line if node else None,node.col if node else None,
                   node.tag if node else "document",evidence if evidence is not None else node.raw if node else "",reason,recommendation)
def image_name(n,ids,style_or_runtime):
    a=n.attrs;family=[n,*n.ancestors()]
    def out(status,reason,rec=""):
        return finding("23a2a8",status,n,reason,rec)
    if n.tag!="img":return out(MANUAL,"ARIA image role is outside this native-img implementation.","Inspect actual accessible name and role.")
    if style_or_runtime or any("style" in x.attrs or "inert" in x.attrs or x.tag in {"details","dialog","video","audio","canvas"} for x in family):
        return out(MANUAL,"CSS or runtime code can change visibility or names.","Inspect the live accessibility tree.")
    focus=any(k in a for k in ("tabindex","contenteditable","usemap","ismap")) or "contenteditable" in {k for x in family for k in x.attrs}
    hidden=next((x for x in family if "hidden" in x.attrs or clean(x.attrs.get("aria-hidden")).lower()=="true"),None)
    if hidden:
        if focus or "hidden" in hidden.attrs and clean(hidden.attrs.get("hidden")).lower()=="until-found":
            return out(MANUAL,"Hidden state and potential focus need live inspection.","Check keyboard focus and accessibility tree.")
        return out(NA,f"Excluded by hidden markup on <{hidden.tag}> at line {hidden.line}.")
    if any("role" in x.attrs for x in n.ancestors()):return out(MANUAL,"Ancestor role can change child exposure.","Inspect actual accessibility tree.")
    if focus:return out(MANUAL,"Potentially focusable image; decorative role conflict is browser-dependent.","Inspect accessible role and keyboard focus.")
    if "role" in a and clean(a["role"]).lower() not in ("img","none","presentation"):
        return out(MANUAL,"Explicit role requires semantic applicability check.","Inspect live role and name.")
    if "aria-labelledby" in a:
        refs=idref_tokens(a["aria-labelledby"])
        if not refs or len(set(refs))!=len(refs):return out(MANUAL,"Empty or repeated label references.","Review ARIA reference resolution.")
        values=[]
        for ref in refs:
            matches=ids.get(ref,[])
            if len(matches)!=1:return out(MANUAL,f"Label reference {ref!r} is missing or non-unique.","Fix ID reference or inspect actual name fallback.")
            label=matches[0]
            if label.tag not in {"span","p","div"} or label.children or any(k!="id" for k in label.attrs) or not "".join(label.text).strip():
                return out(MANUAL,"Referenced label is not a plain text-only target.","Inspect actual accessible-name computation.")
            values.append(clean("".join(label.text)))
        if clean(a.get("role")).lower() in ("presentation","none"):return out(MANUAL,"Label and decorative role may conflict.","Inspect actual semantic role.")
        return out(PASS,"Unique plain-text aria-labelledby target(s): "+", ".join(values))
    if clean(a.get("role")).lower() in ("presentation","none"):
        if any(k.startswith("aria-") for k in a):return out(MANUAL,"ARIA state may override decorative role.","Inspect actual semantic role.")
        return out(PASS,"Explicit decorative role in the scoped static markup.","Confirm the image truly is decorative.")
    if (a.get("aria-label") or "").strip():
        return out(PASS,"Non-empty aria-label in source.","Confirm the name conveys the image's purpose.")
    if (a.get("alt") or "").strip():
        return out(PASS,"Non-empty alt text in source.","Confirm its meaning describes the image.")
    if "title" in a or any(k.startswith("aria-") and k!="aria-hidden" for k in a):
        return out(MANUAL,"Fallback name or other ARIA semantics need live inspection.","Inspect computed name; add meaningful alt where appropriate.")
    if a.get("alt")=="" and "role" not in a:
        return out(PASS,"Empty alt marks a native image decorative in this static convention.","Confirm it is decorative; test browser/AT support.")
    if a.get("alt") is not None and a["alt"]!="":
        return out(MANUAL,"Whitespace-only alt is not an explicit empty decorative alternative.","Use meaningful alt or exactly empty alt if decorative.")
    return out(FAIL,"No non-empty name source or explicit decorative markup.","Add meaningful alt; use alt=\"\" only for a genuinely decorative image.")

def inspect(source):
    if not isinstance(source,str) or len(source.encode("utf-8"))>200000:raise ValueError("Provide HTML text up to 200 KB.")
    p=SourceParser().finish(source);nodes=[n for n in p.nodes if not p.inert(n)]
    roots=[n for n in nodes if n.tag=="html"]
    if len(roots)!=1 or roots[0].parent is not None or any(n.parent is None and n.tag!="html" for n in nodes):
        p.issues.append("Expected one explicit top-level html element; implicit or fragmented document requires DOM inspection.")
    dynamic=any(n.tag=="script" or any(k.startswith("on") for k in n.attrs) for n in nodes)
    style=any(n.tag=="style" or n.tag=="link" and "stylesheet" in n.attrs.get("rel","").lower().split() for n in nodes)
    if p.issues:
        return result([finding(r,MANUAL,roots[0] if roots else None,"Source structure outside supported subset: "+p.issues[0],"Inspect the browser DOM.") for r in RULES],p.issues)
    root=roots[0]
    if dynamic:
        lang=finding("b5c3f8",MANUAL,root,"Script or event handler may change document language.","Inspect live document.")
        title=finding("2779a5",MANUAL,root,"Script or event handler may change title.","Inspect live document.")
    else:
        lang=finding("b5c3f8",PASS if clean(root.attrs.get("lang")) else FAIL,root,
            "Non-empty root lang declaration; language validity and content match are not checked." if clean(root.attrs.get("lang")) else "Root lang is absent or empty.","Check actual language tag and content." if clean(root.attrs.get("lang")) else "Declare the page language on the html element.")
        titles=[n for n in nodes if n.tag=="title" and root in list(n.ancestors())]
        first=titles[0] if titles else None
        if not first:title=finding("2779a5",FAIL,root,"No HTML title found outside inert/foreign contexts.","Add a descriptive title in head.")
        else:
            content="".join(first.text)
            title=finding("2779a5",PASS if content.strip() else FAIL,first,
                "First HTML title contains non-whitespace text." if content.strip() else "First HTML title is empty or whitespace.","Confirm that the title describes this page.",first.raw+content[:300]+"</title>")
    images=[n for n in nodes if n.tag=="img" or "img" in clean(n.attrs.get("role")).lower().split()]
    fs=[lang,title]
    ids={}
    for n in nodes:
        if n.attrs.get("id"):ids.setdefault(n.attrs["id"],[]).append(n)
    if images:fs.extend(image_name(n,ids,style or dynamic) for n in images)
    else:fs.append(finding("23a2a8",MANUAL if dynamic else NA,None,"No static native/ARIA image targets; runtime may introduce images." if dynamic else "No native or declared ARIA image targets in the supported source.","Inspect live page." if dynamic else ""))
    return result(fs,[])
def result(fs,issues):
    counts=Counter(f.status for f in fs)
    return {"findings":[asdict(f) for f in fs],"counts":{k:counts[k] for k in (PASS,FAIL,NA,MANUAL)},"parse_issues":issues,
            "scope":"Static source triage only; not full ACT or WCAG conformance."}

def naive(source):
    """Deliberately simple regex baseline, no DOM/context, 1 image outcome per regex match."""
    lang=PASS if re.search(r'<html\b[^>]*\blang\s*=',source,re.I) else FAIL
    title=PASS if re.search(r'<title\b[^>]*>.+?</title\s*>',source,re.I|re.S) else FAIL
    images=re.findall(r'<img\b[^>]*>',source,re.I)
    return [lang,title,*([PASS if re.search(r'\balt\s*=',i,re.I) else FAIL for i in images] or [NA])]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html",type=Path);parser.add_argument("--out",type=Path)
    args=parser.parse_args();result_data=inspect(args.html.read_text(encoding="utf-8"));render=json.dumps(result_data,indent=2,ensure_ascii=False)
    if args.out:args.out.write_text(render+"\n",encoding="utf-8")
    else:print(render)
if __name__=="__main__":main()
