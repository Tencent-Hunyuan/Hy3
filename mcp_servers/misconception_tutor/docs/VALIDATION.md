# Validation protocol

## Current evidence and boundary

The local implementation, package build, pinned install, and verified-source
stdio checks pass their present gates.
[Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) is open. No
real TokenHub request, CodeBuddy run, Cursor run, or recording has been
completed, so none of those external claims is made.

| Gate | Current result |
|---|---|
| `ruff check` | Passed locally |
| `ruff format --check` | Passed locally |
| Pytest, including a real stdio subprocess session | 75 passed on local Python 3.12 and 3.14 |
| Clean sdist and wheel build after switching to `uv_build` | Passed locally |
| Isolated installation of the wheel and CLI `--version` | Passed locally |
| Git-subdirectory `uvx` install and CLI `--version` from a full commit SHA | Passed at `f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3` |
| Fresh checkout verified at that SHA: stdio initialize, tool list, and local browse | Passed; five tools listed and browse returned normally |
| Real TokenHub `hy3` request | Not run; no test credential |
| Complete CodeBuddy Hy3-backed tool call | Not run |
| Complete Cursor Hy3-backed tool call | Not run |
| GIF/video | Not recorded |
| PR targeting `rhinobird2026` | [Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) |

The 75 tests establish deterministic behavior under the local Python 3.12 and
3.14 environments. Python 3.10 is the declared minimum, but its runtime
download timed out in this sandbox, so it is not listed as tested. These checks
do not establish model quality, TokenHub compatibility, or real-client
compatibility.

The exact Git URL installed and returned the expected CLI version. A later
attempt to repeat the entire stdio session from an artificially long validation
cache hit the legacy Windows path-length limit at 263 characters. The same
verified commit completed MCP initialization, listed all five tools, and ran the
local browse tool from a fresh shorter checkout. Consequently, CLI installation
and verified-source stdio are recorded separately rather than treating the
path-limited attempt as a protocol pass.

## Deterministic gates

The automated suite covers the following implementation contracts:

- explicit roots and data directories must be absolute, and unexpanded
  `${VAR}`, `%VAR%`, or `REPLACE_WITH_...` values are rejected;
- paths outside `HY3_ALLOWED_ROOTS` are rejected;
- final resolved targets outside an allowed root are rejected, including the
  allow-root recheck after reading; a platform-specific symlink/junction
  runtime case was not available in this Windows sandbox;
- imported files are size-bounded stable snapshots whose identity and
  allow-root membership are rechecked after reading;
- a well-formed PDF's declared page count is checked before page-tree access,
  extraction stops at a 2,000-page ceiling, and a multi-file request has a
  combined extracted-character budget before any database write;
- identical content has one authoritative record; reimport updates its current
  title, path, course, and tags instead of creating duplicate chunks or
  multi-course copies;
- source IDs are deterministic and immutable for one parser/chunk version, and
  stale IDs stop resolving after a version change;
- Latin porter, CJK trigram, two-character CJK bigram, mixed-script routing,
  long-CJK window sampling, reciprocal-rank fusion, exact deduplication, and
  adjacent same-document suppression have regression coverage;
- diagnosis retrieves the topic and learner teach-back independently;
- long inputs use bounded overlapping windows ordered across their full length,
  including middle-query retrieval regression coverage;
- concurrent imports hold the SQLite write lock across compare and update, so
  metadata cannot be committed from a stale pre-reindex row;
- all rendered source IDs came from the candidate set sent to Hy3;
- the excerpt returned for a cited source is exactly the bounded excerpt sent
  to the model;
- absolute paths remain in SQLite and MCP results expose only a file name plus
  logical source location;
- common learner-directed English and Chinese grading/mastery phrases trigger
  the conservative formative-language guard without blocking ordinary domain
  terms such as a retrieval score;
- normal `stdio` startup emits no ordinary text on `stdout`;
- a missing API key produces an MCP tool error while local import and browse
  remain available.

The lexical formative-language guard is deliberately conservative. Passing it
does not certify pedagogical correctness, prove that output is non-evaluative,
or replace human review.

## Packaging and external acceptance gates

The package is committed, the examples are pinned to a full SHA, the exact Git
URL passed CLI installation, a fresh checkout verified the same SHA, and the
Draft PR targets `rhinobird2026`.

Before the PR can be marked ready, all of the following still need evidence:

1. With a permitted credential, complete a real TokenHub `hy3` structured call
   and record a sanitized response.
2. Complete at least one real Hy3-backed tool call in both CodeBuddy and Cursor.
3. Record and review the required GIF/video evidence.
4. Add the sanitized evidence to this document and the Draft PR.

## Retrieval and learning-quality set

The following is a proposed evaluation protocol and has not yet been run.
Prepare 60 manually reviewed cases, split evenly between Chinese and English:

- 20 single-section questions;
- 10 cross-section questions;
- 10 cross-document questions;
- 10 questions whose answer is absent;
- 10 teach-backs with deliberately injected misconceptions.

At least ten Chinese cases must use a two-character technical head term such as
“推理”, “引用”, or “梯度”. Gold evidence is labeled at chunk granularity before
running the evaluation.

Report:

- Recall@8 and Recall@20, separately for Chinese and English;
- recall for the two-character CJK stratum;
- claim-level citation entailment from human review;
- abstention rate on unanswerable questions;
- misconception false-positive rate;
- structured-output validity and repair rate;
- hard-failure rate across at least 100 tool invocations;
- p50/p95 latency, input/output tokens, and estimated request cost.

Initial engineering targets—not measured results or model claims—are:

- English Recall@8 >= 80%;
- Chinese Recall@8 >= 70%;
- unanswerable-question abstention >= 80%;
- misconception false-positive rate <= 20%;
- zero unknown source IDs in returned results.

If a threshold is missed, publish the result and limitation rather than tuning
the test set until it passes.

## Required ablations

If the quality evaluation is run, compare at minimum:

1. lexical retrieval only;
2. lexical retrieval plus Hy3 evidence selection/synthesis;
3. any proposed query-expansion or reranking variant.

Model-assisted expansion or reranking must remain disabled by default unless it
shows a repeatable benefit that justifies its extra latency, tokens, and failure
surface.

## Real-client evidence

No real-client evidence exists yet. For each future tested client, record:

- OS and client version;
- server commit SHA and install command;
- project configuration method;
- exact user prompt and selected MCP tool;
- sanitized successful result;
- known limitations.

Produce one GIF or video per client. Each recording must show a complete
Hy3-backed call, not only a green connection state or a tool list. Review every
frame for leaked credentials before committing the media.
