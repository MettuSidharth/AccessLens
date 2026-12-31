import unittest,json,threading,urllib.request,urllib.error
from pathlib import Path
from accesslens import inspect,naive,PASS,FAIL,MANUAL,NA
from demo_server import Handler,ThreadingHTTPServer,run
BASE=Path(__file__).resolve().parents[1]
def html(body,head="<title>Map</title>",lang="en"):
    return f'<html lang="{lang}"><head>{head}</head><body>{body}</body></html>'
def statuses(source):
    return [f["status"] for f in inspect(source)["findings"]]
class Rules(unittest.TestCase):
    def test_expected_fixtures(self):
        for row in json.loads((BASE/"data/fixtures.json").read_text()):
            with self.subTest(row["id"]):self.assertEqual(statuses(row["html"]),row["expected"])
    def test_line_evidence(self):
        r=inspect('<html lang="en">\n<head><title>Topic</title></head>\n<body><img src="a"></body></html>')
        f=r["findings"][2];self.assertEqual((f["line"],f["column"]),(3,7));self.assertEqual(f["evidence"],'<img src="a">')
    def test_title_entities_and_body(self):
        self.assertEqual(statuses(html('',"<title>&amp;</title>"))[1],PASS)
        self.assertEqual(statuses(html('',"<title>\u00a0</title>"))[1],FAIL)
        self.assertEqual(statuses(html("<title>Body title</title>",""))[1],PASS)
        self.assertEqual(statuses(html("<title></title>","<title>First</title>"))[1],PASS)
    def test_lang_xml_not_html(self):
        self.assertEqual(statuses("<html xml:lang='en'><title>Page</title></html>")[0],FAIL)
        self.assertEqual(statuses(html("",lang="notvalid"))[0],PASS)
    def test_inert_image_text(self):
        self.assertEqual(statuses(html("<textarea><img></textarea><!--<img>--><template><img></template>"))[-1],NA)
    def test_multiple_actual_images(self):
        self.assertEqual(statuses(html("<!-- <img><img> --><img alt='A'><img>"))[2:],[PASS,FAIL])
        self.assertNotEqual(len(naive(html("<!-- <img><img> --><img alt='A'><img>"))),4)
    def test_label_cases(self):
        self.assertEqual(statuses(html("<span id='a'>One</span><span id='b'>Two</span><img aria-labelledby='a b'>"))[-1],PASS)
        self.assertEqual(statuses(html("<img aria-labelledby='unknown' alt='A'>"))[-1],MANUAL)
    def test_hidden_and_role(self):
        self.assertEqual(statuses(html("<div hidden><img tabindex='0' alt=''></div>"))[-1],MANUAL)
        self.assertEqual(statuses(html("<img role='none' aria-label='A'>"))[-1],MANUAL)
    def test_runtime_and_css(self):
        self.assertEqual(statuses(html("<img alt='A'><script>1</script>")),[MANUAL]*3)
        self.assertEqual(statuses(html("<img alt='A'>","<style>img{display:none}</style><title>Map</title>")),[PASS,PASS,MANUAL])
    def test_duplicate_and_complexity(self):
        self.assertEqual(statuses("<html lang='en' lang='fr'><title>Map</title></html>"),[MANUAL]*3)
        with self.assertRaises(ValueError):inspect("x"*200001)
        with self.assertRaises(ValueError):inspect(html("<div>"*101+"</div>"*101))
    def test_input_type(self):
        for v in (None,[],4):
            with self.assertRaises(ValueError):inspect(v)
    def test_untrusted_source_preserved_not_rendered(self):
        src=html('<img src="https://example.invalid/no.png" onerror="alert(1)">')
        self.assertEqual(statuses(src),[MANUAL]*3)
        self.assertNotIn("http",inspect(src)["findings"][0]["recommendation"])
class Http(unittest.TestCase):
    def test_run(self):
        r=run({"source":html("<img>")});self.assertEqual(r["counts"]["FAIL"],1)
        with self.assertRaises(ValueError):run({"source":123})
    def test_http(self):
        s=ThreadingHTTPServer(("127.0.0.1",0),Handler);t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        url=f"http://127.0.0.1:{s.server_port}"
        try:
            with urllib.request.urlopen(url) as r:
                self.assertIn(b"AccessLens",r.read());self.assertIn("default-src 'none'",r.headers["Content-Security-Policy"])
            with urllib.request.urlopen(url+"/api/presets") as r:self.assertGreaterEqual(len(json.load(r)),21)
            req=urllib.request.Request(url+"/api/inspect",data=json.dumps({"source":html("<img>")}).encode(),headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req) as r:self.assertEqual(json.load(r)["counts"]["FAIL"],1)
            req.add_header("Origin","https://example.invalid")
            with self.assertRaises(urllib.error.HTTPError) as cm:urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code,403)
            req=urllib.request.Request(url+"/api/inspect",data=b'{"source":null}',headers={"Content-Type":"application/json"})
            with self.assertRaises(urllib.error.HTTPError) as cm:urllib.request.urlopen(req)
            self.assertEqual(cm.exception.code,400)
        finally:s.shutdown();s.server_close();t.join()
if __name__=="__main__":unittest.main()
