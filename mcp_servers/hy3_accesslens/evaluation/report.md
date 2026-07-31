# Deterministic evaluation report

This report covers the checked-in `checkout-static-repair` fixture. It is an offline,
deterministic evaluation and is not presented as a live Hy3 API run.

Run from the package directory:

```bash
python scripts/run_eval.py
```

Recorded on 2026-07-31 with Python 3.13.5 on Windows:

| Check | Result |
| --- | --- |
| Original page finding count | `12` |
| Candidate page finding count | `0` |
| Comparison verdict | `improved` |
| Introduced covered rules | none |
| Overall result | pass |

Resolved rule groups: `aria-reference`, `button-name`, `document-language`,
`document-title`, `duplicate-id`, `form-control-label`, `heading-order`,
`iframe-title`, `image-alt`, `link-name`, and `positive-tabindex`.

The command output is the source of truth; update this snapshot only after rerunning it
on the committed source.

## Evidence classes

- **Deterministic fixture:** this report and the automated test suite.
- **Protocol evidence:** `scripts/stdio_smoke.py`, which starts a subprocess and uses an
  MCP client session.
- **Live Hy3 evidence:** requires a real `HY3_API_KEY` and reachable endpoint; fixture
  adapters in tests are not counted as live evidence.
- **Native client evidence:** must be captured from CodeBuddy/Cursor after importing the
  supplied configurations; protocol smoke output alone is not counted as a GUI demo.
