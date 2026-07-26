# Hy3 Misconception Tutor MCP

A local `stdio` MCP server that diagnoses what a learner has misunderstood.
It retrieves authoritative passages from the learner's own course materials,
uses Hy3 to compare those passages with the learner's teach-back, and returns
confirmed understanding, omissions, and possible misconceptions with
server-verified source locations. It can then generate review questions focused
on the diagnosed gaps.

> Retrieval is infrastructure. The diagnosis loop is the product.

This package is an activity submission for
[Tencent-Hunyuan/Hy3 issue #3](https://github.com/Tencent-Hunyuan/Hy3/issues/3).
It targets the `rhinobird2026` branch.

**Current evidence:** local lint/format, 75 tests including real stdio on Python
3.12 and 3.14, package build, isolated wheel CLI validation, an exact full-SHA
Git-subdirectory CLI install, and a verified-SHA stdio tool-list/browse session
pass. [Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) is open.
A real TokenHub call, CodeBuddy, Cursor, and demo media are still pending.
Python 3.10 is the declared minimum but could not be downloaded in this sandbox
for a separate runtime test.

## Why this is not another generic RAG server

The primary workflow is active learning:

```text
import materials
  -> get a grounded explanation
  -> explain the idea back in your own words
  -> diagnose confirmed points, omissions, and misconceptions
  -> generate questions for only those gaps
  -> answer and re-check
```

The local library exists to supply evidence for that loop. It is deliberately
not presented as a Hy3 indexing capability: parsing, SQLite, lexical retrieval,
and source binding are implemented by this server.

## MCP tools

| Tool | Hy3 call | Purpose |
|---|---:|---|
| `hy3_tutor_import_materials` | No | Import text-layer PDF, Markdown, or TXT files into a manually named course with optional tags. Paths are restricted to configured roots; identical content has one record, and reimport updates its authoritative course, tags, title, and path. |
| `hy3_tutor_browse_materials` | No | List or lexically search imported material by query, course, and tags. Works without an API key. |
| `hy3_tutor_explain` | Yes | Retrieve evidence and generate a level-aware explanation whose claims cite only server-issued source IDs. |
| `hy3_tutor_diagnose` | Yes | Compare a learner's free-text teach-back with retrieved evidence and return confirmed points, omissions, possible misconceptions, and a next step. |
| `hy3_tutor_review_questions` | Yes | Generate formative questions targeted at named or diagnosed gaps, grounded in the same evidence. |

Hy3-backed calls use at most one initial model request plus one defensive repair
request if the returned JSON fails schema validation.

## Supported input

- PDF with an extractable text layer;
- Markdown (`.md`, `.markdown`);
- UTF-8 plain text (`.txt`).

Scanned PDFs need OCR and are not supported in the first release. PDF citations
are page-level; Markdown citations use heading and line range; plain text uses
line range.

## Requirements

- Python 3.10 or newer;
- [`uv`](https://docs.astral.sh/uv/) for the primary installation path, or
  `pipx` as an alternative;
- a Hy3-compatible OpenAI API credential for Hy3-backed tools;
- one or more explicit local directories containing learning material.

Local import and browse work without `HY3_API_KEY`.

Use an API credential whose current service terms permit programmatic
application access. Do not assume that a personal subscription/Token Plan key
permits a custom backend; confirm the applicable Tencent terms or organizer
guidance. The default endpoint is the TokenHub OpenAI-compatible API, but a
self-hosted compatible Hy3 endpoint can be configured.

## Install and run

### From a Git commit after `uv` is installed

```powershell
uvx --from "git+https://github.com/QianMo0729/Hy3.git@f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3#subdirectory=mcp_servers/misconception_tutor" hy3-misconception-tutor
```

The pinned command was validated from that exact commit through CLI startup.
If a client cannot resolve `uvx`, run `where.exe uvx` on Windows and use the
returned absolute path as its command. If an unusually long custom
`UV_CACHE_DIR` hits the legacy Windows path-length limit, retry with a short
absolute cache path.

Development fallback, only after the feature branch has been pushed:

```powershell
git clone --branch codex/hy3-misconception-tutor-mcp https://github.com/QianMo0729/Hy3.git
cd Hy3
uv tool install .\mcp_servers\misconception_tutor
hy3-misconception-tutor
```

Normal invocation starts an MCP `stdio` server and waits silently. Do not expect
a terminal prompt or web page.

### Local development

```powershell
cd mcp_servers\misconception_tutor
uv sync --extra test
Copy-Item .env.example .env
# Edit .env with local absolute paths and, if needed, a real API key.
uv run hy3-misconception-tutor --version
uv run --env-file .env hy3-misconception-tutor --check-config
uv run pytest
```

The server does not load `.env` automatically. Copy `.env.example` to an
untracked `.env` only for local development, and pass it explicitly with
`uv run --env-file .env ...`. MCP clients must receive the same values through
their own local configuration or process environment.

## Configuration

No API key is hard-coded or stored in SQLite.

| Variable | Required | Default | Meaning |
|---|---:|---|---|
| `HY3_API_KEY` | For Hy3 tools | none | Hy3-compatible API credential. |
| `HY3_BASE_URL` | No | `https://tokenhub.tencentmaas.com/v1` | OpenAI-compatible API base URL. |
| `HY3_MODEL` | No | `hy3` | Model identifier. |
| `HY3_ALLOWED_ROOTS` | For import | none | Absolute allowed material directories separated by `;` on Windows or `:` on macOS/Linux. |
| `HY3_STUDY_DATA_DIR` | No | platform user-data directory | Absolute directory for the SQLite library. Never inferred from the MCP client's working directory. |
| `HY3_REQUEST_TIMEOUT_SECONDS` | No | `120` | Per-request timeout, 5–600 seconds. |
| `HY3_REASONING_EFFORT` | No | `low` | Explicit reasoning setting: `low` or `high`. |
| `HY3_MAX_EVIDENCE_CHARS` | No | `48000` | Hard evidence-character budget per model request. |
| `HY3_MAX_OUTPUT_TOKENS` | No | `16000` | Model thinking-plus-output token limit, range 256–128000. |

Multiple allowed roots on Windows:

```powershell
$env:HY3_ALLOWED_ROOTS = "C:\Study\CourseA;D:\Books"
$env:HY3_API_KEY = "<set-locally-do-not-commit>"
uv run hy3-misconception-tutor --check-config
```

`--check-config` prints a key-redacted summary and never displays the key.
Explicit roots and data directories must be absolute. Unexpanded `${VAR}`,
`%VAR%`, and `REPLACE_WITH_...` example values are rejected before storage or
network access.

## CodeBuddy project setup

CodeBuddy uses a repository-root `.mcp.json`. A sanitized example is provided at
[`configs/codebuddy.mcp.example.json`](configs/codebuddy.mcp.example.json).
The example uses CodeBuddy's `${VAR}` environment interpolation. When a
variable is unset, CodeBuddy preserves the literal `${VAR}` and reports a
diagnostic warning. This server then rejects that
unexpanded value instead of treating it as a key or path. Define
`HY3_API_KEY` and an absolute `HY3_ALLOWED_ROOTS` before starting CodeBuddy.

The equivalent project-scoped CLI setup below registers only the launch
command; the required environment still has to be supplied locally:

```powershell
codebuddy mcp add --scope project hy3-misconception-tutor -- uvx --from "git+https://github.com/QianMo0729/Hy3.git@f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3#subdirectory=mcp_servers/misconception_tutor" hy3-misconception-tutor
```

Approve the project MCP server when CodeBuddy first asks. The following is the
planned demo prompt; it has not yet been validated in a real CodeBuddy run:

```text
Import C:\Study\Hy3\README_CN.md into the course "Hy3 Self-Study" with the tags
"Hy3" and "reasoning". Then explain preserved reasoning using evidence. I will
explain it back; diagnose only what my explanation misses or gets wrong.
```

The CodeBuddy recording must include at least one complete Hy3-backed call, not
only server registration or a tool list.

## Cursor project setup

Copy [`configs/cursor.mcp.example.json`](configs/cursor.mcp.example.json) to a
local `.cursor/mcp.json`, replace the literal `REPLACE_WITH_...` values, and do
not commit the filled file. The example intentionally does not rely on
`${env:VAR}` interpolation. Leaving a sanitized placeholder unchanged causes a
clear configuration error. Pre-run the `uvx` command in a normal terminal to
warm its cache and reduce first-start latency or client timeout risk.

Planned prompt, not yet validated in a real Cursor run:

```text
Use hy3_tutor_diagnose for the "Hy3 Self-Study" course. Topic: context length.
My explanation: "Because Hy3 has a 256K context window, TokenHub accepts a full
256K-token document in every request and retrieval is unnecessary." Show the
supported part, omissions, and misconceptions with source locations, then
create three questions focused on the mistakes.
```

## Privacy and source trust

Stored locally:

- source metadata, chunks, hashes, course/tag classification, and indexes;
- absolute source paths and an unencrypted SQLite database in the configured
  data directory.

Sent to the configured Hy3 endpoint:

- the learner's question or free-text explanation;
- the exact bounded evidence excerpts selected from the local library;
- level/language/question controls.

The entire library is not uploaded, but retrieved excerpts and the learner's
own explanation do leave the machine. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full boundary.

Absolute paths are not sent to Hy3 and are redacted from MCP tool results;
clients receive the file name, stored page/heading/line location, and excerpt.
For every cited source returned by a model-backed tool, the displayed excerpt
is the same bounded excerpt that was supplied to Hy3.

`source_id` values are deterministic server-issued identifiers. They are stable
for an unchanged parser/chunk version and change when that chunk version
changes. They are not secrets or access tokens. A model may return only IDs
that were supplied with the request; unknown IDs are rejected. This proves
source identity and location, not semantic entailment, which is measured
separately.

## Retrieval and duplicate semantics

The local lexical retriever supports mixed-script queries:

- English/Latin text: FTS5 `porter unicode61`;
- CJK sequences of at least three characters: FTS5 `trigram`, with windows
  sampled across long queries so tail terms are not silently discarded;
- exactly two CJK characters: a pre-tokenized bigram route;
- mixed Latin/CJK queries: both applicable routes, combined with reciprocal
  rank fusion.

Results are deduplicated by exact `source_id`; adjacent chunks from the same
document are suppressed to improve evidence diversity. Diagnosis searches the
topic and the learner's teach-back independently, then round-robin merges the
two result sets. Inputs longer than one lexical query are split into bounded,
overlapping windows ordered for start/end/middle coverage before those result
sets are merged. The bigram route is required for terms such as “推理” and
“引用”, which a trigram index cannot match.

Content hash is unique in the library. Reimporting identical bytes updates the
single record's authoritative title, path, course, and tags; it does not create
independent copies in multiple courses.

## Validation status

Local deterministic and packaging checks now pass. External service and client
claims remain pending:

| Gate | Status |
|---|---|
| Ruff lint and format checks | Passed locally |
| Unit and real-stdio protocol tests | 75 passed on local Python 3.12 and 3.14 |
| Clean sdist and wheel build with `uv_build` | Passed locally |
| Isolated wheel CLI `--version` | Passed locally |
| Full-SHA Git-subdirectory `uvx` install and CLI `--version` | Passed at `f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3` |
| Fresh verified-SHA stdio tool list and local browse call | Passed; five tools listed |
| Real TokenHub `hy3` call | Not run; no test credential |
| CodeBuddy complete Hy3-backed call | Not run |
| Cursor complete Hy3-backed call | Not run |
| Demo GIF/video | Not recorded |
| Pull request to `rhinobird2026` | [Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) |

See [`docs/VALIDATION.md`](docs/VALIDATION.md) for the pre-registered quality
protocol. These targets are project acceptance criteria, not claims about Hy3
in general.

## Relationship to prior submissions

[PR #55](https://github.com/Tencent-Hunyuan/Hy3/pull/55) is a broad local
knowledge-base MCP implementation. This project does not claim novelty for
document import, lexical retrieval, or validated source IDs.

Its deliberate difference is a diagnosis-first learning loop: a learner must
explain a concept in their own words, Hy3 compares that explanation with
retrieved course evidence, and subsequent questions target only the identified
gaps. The submission is also intended to be validated against the official
TokenHub `hy3` endpoint in CodeBuddy and Cursor. Those claims remain pending
until the corresponding evidence is recorded.

## Limitations

- Model diagnoses are formative suggestions, not grades or certified
  assessments.
- A conservative lexical guard rejects common English and Chinese grading or
  definitive-mastery language. It is not a semantic safety proof or a
  certification mechanism.
- The project cannot promise that every model claim is correct or every
  citation entails it.
- Extraction can fail on scans, complex multi-column layouts, formulas, and
  tables.
- Classification is manual and authoritative. Identical content cannot hold
  multiple independent course/tag assignments in the first release.
- Automatic file movement, mastery scoring, spaced repetition, OCR, embeddings,
  and multi-user service are outside the first release.
- The pinned Git install is CLI-validated; real-client support remains unclaimed
  until tested on the documented client versions.

## License

Apache-2.0, matching the parent Hy3 repository.
