# AccessLens
**Evidence-first static accessibility inspection.**

![Source inspection workflow](docs/workflow.svg)

## Abstract
A developer may add an alt attribute or page title yet still miss a real issue: markup might be in a comment or inert template, the first title may be empty, a hidden image may not be an applicable target, or an ARIA ID reference may be ambiguous. AccessLens parses a bounded subset of HTML source, reconstructs explicit nesting, indexes IDs, and checks narrowly scoped language, title and native-image evidence. Each finding includes source location, reasoning and a suggested next step. When browser parsing, CSS, script, accessibility-tree semantics or name computation are uncertain, it asks for manual testing rather than guessing.

This is a local educational prototype, **not a complete ACT implementation, WCAG audit or accessibility certification**. The four displayed outcomes refer to this tool's source-level scope.

## Run
Python 3.10+ standard library only. From the extracted folder:

```bash
python -B demo_server.py
```

Open [http://127.0.0.1:8768/](http://127.0.0.1:8768/). Select a fixture or type authorized HTML source. Inspect, filter findings, select Jump to source to highlight evidence. The baseline panel illustrates simple regex limitations. Ctrl+C stops the server. Only loopback, no source execution, fetch, storage or sign-in. HTML is displayed with textContent, never embedded as executable markup.

CLI:
```bash
python -B accesslens.py data/example.html
python -B benchmark.py
python -B -m unittest discover -s tests -v
```

## Rules and scope
| W3C ACT reference | Source-level evidence checked | Not checked |
|---|---|---|
| [b5c3f8](https://www.w3.org/WAI/standards-guidelines/act/rules/b5c3f8/) | Explicit nonempty root lang value, ASCII whitespace | BCP47 validity, actual page language, dynamic changes |
| [2779a5](https://www.w3.org/WAI/standards-guidelines/act/rules/2779a5/) | First HTML title text outside inert/foreign content | Semantic descriptiveness, higher-level protocol title, runtime |
| [23a2a8](https://www.w3.org/WAI/standards-guidelines/act/rules/23a2a8/) | Ordinary native img alternative naming / decorative pattern, direct hidden ancestor, simple ARIA label reference | Full accessibility tree, computed CSS, accessible-name algorithm, image purpose, all semantic image roles |

PASS = evidence meets scoped expectation; FAIL = source evidence is missing/contradictory within supported subset; INAPPLICABLE = no scoped target or hidden image marker; NEEDS MANUAL = cannot safely determine. Empty alt and presentation roles are treated as positive decorative evidence, not assertions of correct decorative purpose or a guarantee of identical official ACT outcomes across technologies. W3C rule wording is referenced, not redistributed; all fixture HTML is independently authored.

The [December 26 recheck](docs/RECHECK.md) adds parser-boundary regressions and larger synthetic inputs. The original benchmark below remains historical fixture evidence.

## Reproducible comparison
6 development and 21 held-out illustrative pages authored with explicit expected **scoped** outcomes. The examples are not blind third-party test sets, actual websites or the full ACT test suite. They deliberately challenge the source approach: comments, duplicate titles, Unicode whitespace, hidden ancestors, conflicting focus, ARIA references, CSS, script, implicit structure and inert elements.

| Held-out | Naive regex | Scoped parser |
|---|---:|---:|
| Exact outcome arrays (pages) | 1 / 21 | 21 / 21 |
| Correct aligned outcomes | 38 / 66 | 66 / 66 |
| False PASS against authored labels | 17 | 0 |
| False FAIL against authored labels | 10 | 0 |
| NEEDS MANUAL | 0 | 13 |

Manual referrals count as correct only where the authored scoped label is manual. Target count disagreements invalidate index-aligned comparison for a page; the benchmark records count mismatches separately. This is educational evidence that a parser is better than the deliberately shallow baseline on these cases. No production accuracy, recall across websites or WCAG conformance claim.

See [fixtures and reasons](data/fixtures.json), [benchmark results](data/benchmark-results.json), [design](docs/design.md), [interview questions](docs/interview.md).

## Authorship and credit
AI-assisted educational starter project. W3C ACT rule references and standards are credited above; no W3C endorsement, formal ACT consistency result or full standards implementation is claimed. Test source is fictional and independently authored. Python standard library only. Original source license not yet selected. Review and modify personally before describing your contributions in interviews.
