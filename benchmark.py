"""Compare naive regex with scoped source evidence on author-labelled examples."""
import json,time
from pathlib import Path
from collections import Counter
from accesslens import inspect,naive
def measure(cases,method):
    out=Counter();errors=[];start=time.perf_counter()
    for c in cases:
        predicted=method(c["html"]);expected=c["expected"]
        out["pages"]+=1;out["exact_pages"]+=predicted==expected
        if len(predicted)!=len(expected):out["target_count_disagreements"]+=1
        # Compare per-position outcomes only when the number of targets is identical.
        if len(predicted)==len(expected):
            for p,e in zip(predicted,expected):
                out["aligned_outcomes"]+=1;out["correct_outcomes"]+=p==e
                if p=="NEEDS MANUAL":out["manual_outcomes"]+=1
                if p=="PASS" and e!="PASS":out["false_passes"]+=1
                if p=="FAIL" and e!="FAIL":out["false_fails"]+=1
        if predicted!=expected:errors.append({"id":c["id"],"expected":expected,"predicted":predicted})
    return {**dict(out),"errors":errors,"elapsed_ms":round(1000*(time.perf_counter()-start),3)}
def main():
    cases=json.loads((Path(__file__).parent/"data/fixtures.json").read_text())
    print(json.dumps({k:{name:measure([c for c in cases if c["set"]==k],f) for name,f in [("naive",naive),("scoped",lambda s:[x["status"] for x in inspect(s)["findings"]])]} for k in ("development","holdout")},indent=2))
if __name__=="__main__":main()
