# Questions to understand
- Why is alt presence insufficient? Empty alt can be decorative, aria-label or labelledby may name an image, hidden markup changes applicability.
- Why not regex? Comments/templates/RCDATA can contain tag-like text; state and ancestry matter.
- Why index IDs? Repeated label references become dictionary lookups; duplicate IDs are detectable.
- Why needs manual? The code has no DOM repair, CSS computation or accessibility tree and must not claim unsupported semantics.
- Why is PASS not WCAG compliance? Three narrow source checks cannot assess contrast, semantics, keyboard navigation or full criteria.
- What does benchmark measure? Exact scoped outcomes on author-labelled fictional examples, not independent websites.
- How do you keep submitted HTML safe? Treat as data, parse only, textContent output, no fetch/render/execute, loopback server and bounded requests.
- Personal extension: select an ACT rule and implement its precise applicability first. Add independent pass/fail/manual tests; compare actual browser/AT evidence in isolated fixture tests.
