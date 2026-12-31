# Technical recheck — December 26, 2026

The original 27 fictional fixtures and their historical benchmark labels are preserved. This follow-up probes changed inputs and additional failure cases rather than asserting general accessibility conformance.

## Diagnosed issues

| Additional source | Previous output | Revised scoped behavior |
|---|---|---|
| A hidden list item accidentally wraps a second list item | Unnamed image marked INAPPLICABLE | NEEDS MANUAL: browser can implicitly close the prior item. |
| Nested button or form, or paragraph containing an element that closes it implicitly | Unnamed image could inherit a hidden ancestor that the browser repairs away | NEEDS MANUAL; original evidence is retained and browser inspection is advised. |
| `aria-labelledby="a b"` uses a non-breaking space, with two distinct ID values `a` and `b` | PASS by splitting the value as Python Unicode whitespace | NEEDS MANUAL unless the exact ID reference can be resolved. ASCII-separated references remain supported, as does a unique ID containing a non-breaking space. |
| Native image nested in video/audio/canvas fallback | PASS/FAIL even though actual exposure depends on rendering/support | NEEDS MANUAL. |

The revision is conservative, not a complete HTML5 tree builder. It adds selected known repair contexts, distinguishes explicitly nested lists from same-scope repeated items, and tokenizes ID references only on ASCII whitespace. Browser repair, fallback accessibility-tree exposure, and full computed names still need real browser/assistive-technology checks.

## Reproducible tests

```sh
python -B -m unittest discover -s tests -v
```

The Windows-independent Python suite ran in the cloud: **22/22 test methods passed**, including the 14 original test methods and all 27 original fixture arrays. Eight additional test methods cover repair, fallback, ID reference whitespace, valid list nesting, input bounds and larger independently generated data. A fixed seed generated 100 pages with 20 ordinary images each (2,000 image outcomes verified). A separate 4,000-image page returned exactly 1,002 PASS, 1,000 FAIL, 1,000 INAPPLICABLE and 1,000 NEEDS MANUAL results including the two document-level checks. These are rule-focused synthetic tests, not independent website accuracy.

The portfolio static edition replays inspection output for known fictional fixtures; it is not a Python service and custom source editing is intentionally disabled there. The local `demo_server.py` accepts authorized HTML text and executes the real Python inspector, never the supplied markup. Existing loopback HTTP tests still pass. A JavaScript handler test with a mocked DOM exercised 27 recorded fixture selections, 135 filter changes and 26 jump-to-source handlers; no real Chromium executable was available, so live rendering, keyboard focus and browser accessibility-tree behavior were not verified by that test. The original benchmark results are preserved as historical evidence.
