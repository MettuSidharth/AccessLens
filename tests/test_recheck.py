"""Independent regression cases for parser-repair and whitespace boundaries."""
import unittest,random
from accesslens import inspect,PASS,FAIL,NA,MANUAL
from test_accesslens import html,statuses

class BrowserRepair(unittest.TestCase):
    def test_implicit_repair_requires_manual(self):
        wrappers=[
          "<li hidden><li><img></li></li>",
          "<button hidden><button><img></button></button>",
          "<form><form hidden><img></form></form>",
          "<p hidden><aside><img></aside></p>",
          "<p hidden><h3><img></h3></p>",
          "<dl><dd hidden><dt><img></dt></dd></dl>",
          "<h1 hidden><h2><img></h2></h1>",
          "<a hidden><a><img></a></a>",
          ]
        for body in wrappers:
            with self.subTest(body=body):
                r=inspect(html(body))
                self.assertEqual([f['status'] for f in r['findings']],[MANUAL]*3)
                self.assertTrue(r['parse_issues'])
    def test_invalid_head_child(self):
        self.assertEqual(statuses(html('',"<title>Q</title><div hidden><img></div>")),[MANUAL]*3)
    def test_ascii_and_non_ascii_idrefs(self):
        prefix="<span id='a'>One</span><span id='b'>Two</span>"
        self.assertEqual(statuses(html(prefix+"<img aria-labelledby='a\u00a0b'>"))[-1],MANUAL)
        self.assertEqual(statuses(html(prefix+"<img aria-labelledby='a\tb'>"))[-1],PASS)
        self.assertEqual(statuses(html("<span id='a\u00a0b'>One</span><img aria-labelledby='a\u00a0b'>"))[-1],PASS)
    def test_media_fallback_manual(self):
        for tag in ('video','audio','canvas'):
            with self.subTest(tag=tag):
                self.assertEqual(statuses(html(f"<{tag}><img alt='Map'></{tag}>"))[-1],MANUAL)
    def test_valid_list_nesting_still_conservative(self):
        self.assertEqual(statuses(html("<ul><li><ul><li><img></li></ul></li></ul>")),[PASS,PASS,FAIL])
class LargerSource(unittest.TestCase):
    def test_seeded_many_pages(self):
        rng=random.Random(654923)
        cases=[("<img alt='A'>",PASS),("<img>",FAIL),("<img hidden>",NA),("<img title='Fallback'>",MANUAL),("<img alt=''>",PASS)]
        for n in range(100):
            rows=[rng.choice(cases) for _ in range(20)]
            r=inspect(html("".join(x for x,_ in rows)))
            self.assertEqual([f['status'] for f in r['findings']],[PASS,PASS,*[s for _,s in rows]])
    def test_thousands_of_images(self):
        body=''.join("<img alt='A'><img><img hidden><img title='X'>" for _ in range(1000))
        result=inspect(html(body))
        self.assertEqual(len(result['findings']),4002)
        self.assertEqual(result['counts'],{PASS:1002,FAIL:1000,NA:1000,MANUAL:1000})
    def test_byte_and_node_limits(self):
        with self.assertRaisesRegex(ValueError,'200 KB'): inspect('é'*100001)
        with self.assertRaisesRegex(ValueError,'complexity'):inspect(html('<img>'*5000))
if __name__=='__main__':unittest.main()
