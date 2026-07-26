# Architecture and trust boundaries

Hy3 Misconception Tutor is a local `stdio` MCP server. It turns a learner's
own course materials into an evidence-grounded teach-back loop:

```text
import -> browse/retrieve -> explain -> learner teach-back
       -> diagnose against evidence -> targeted review -> re-check
```

Retrieval is infrastructure. The product behavior is the diagnosis loop.

## Responsibility boundary

The local server performs deterministic work:

- resolve and validate paths against `HY3_ALLOWED_ROOTS`;
- read one size-bounded file snapshot, recheck its resolved allow-root membership
  and identity after reading, then extract text from text-layer PDF, Markdown,
  and plain-text files;
- hash, deduplicate, chunk, classify, and index documents;
- store metadata and manual course/tag classification in SQLite;
- perform script-aware lexical retrieval;
- bind source IDs to stored file locations and excerpts;
- redact absolute paths from every MCP result;
- reject model-produced source IDs that were not in the request evidence;
- enforce input budgets, conservative formative-language checks, and MCP tool
  schemas.

Hy3 performs model-dependent work:

- select and synthesize evidence from retrieved candidates;
- produce a level-appropriate grounded explanation;
- compare a learner's teach-back with the supplied evidence;
- identify supported points, omissions, and possible misconceptions;
- generate formative questions focused on diagnosed gaps.

PDF parsing, SQLite, FTS5/BM25, classification storage, source binding, and MCP
compatibility are server capabilities, not Hy3 capabilities.

## Retrieval design

SQLite is the source of truth. FTS virtual tables are disposable indexes.
Queries may activate more than one route:

- Latin-script queries use `porter unicode61`;
- CJK sequences of at least three characters use FTS5 `trigram`; for a long
  sequence, trigram windows are sampled across the full query rather than only
  from its prefix;
- two-character CJK terms use a pre-tokenized bigram index.

Mixed-script queries run their applicable Latin and CJK routes together.
Per-route rankings are combined with reciprocal rank fusion. Exact duplicate
`source_id` results are collapsed, and a selected chunk suppresses immediately
adjacent chunks from the same document so a result set is not consumed by one
passage.

The two-character route is required because FTS5 trigram cannot match a query
shorter than three Unicode characters. Diagnosis performs independent searches
for the learner's teach-back and the topic, then round-robin merges those result
sets before applying the evidence budget. Text longer than one retrieval query
is split into overlapping bounded windows. Window order covers the start, end,
middle, and then the largest remaining gaps; learner and topic windows are
interleaved before exact and adjacent-chunk suppression.

This is lexical retrieval, not an embedding or vector search system. Any claim
that a model-assisted expansion or reranking stage improves retrieval must be
supported by an ablation before it becomes a default.

## Content identity and classification

The content hash is unique in the local library. Identical bytes have one
authoritative document record, one current path, one course, and one tag set.
Reimporting that content updates the existing title, path, course, and tags. It
does not create parallel course copies. If the parser/chunk version changes,
the server replaces the old chunks and indexes atomically.

Import first resolves requested files against the configured absolute allow
roots. Parsing then reads a bounded byte snapshot and compares file identity,
size, modification time, resolved path, and allow-root membership before and
after the read. A changed or retargeted file is rejected rather than partially
imported. Every file in a multi-file request is parsed successfully before any
database change is made. A well-formed PDF's catalog page count is checked
before page-tree access, extraction has a 2,000-page ceiling, and the parsed
batch has a 25,000,000-character ceiling before storage. SQLite import holds an
immediate write transaction across the content lookup, comparison, optional
reindex, and metadata update so another process cannot make that comparison
stale. A malicious PDF that lies in its catalog count remains a `pypdf`
dependency boundary rather than a claim of parser sandboxing.

## Citation semantics

Each chunk receives a deterministic server-issued `source_id` derived from its
content hash, parser version, ordinal, location, and text. The ID is immutable
for that chunk version and changes when the version changes. It is an integrity
identifier, not a secret, credential, or authorization boundary.

The model receives evidence blocks containing a source ID, document title,
logical location, and the exact excerpt left after the global character budget
is applied. It does not receive the absolute path. The model may cite only IDs
from those blocks. After validation, the server resolves cited IDs to SQLite
metadata and returns the same bounded excerpt—not a longer local copy—to the
MCP client.

The server can guarantee:

- a returned ID existed in the candidate set supplied to Hy3;
- its file and location were generated from stored metadata;
- the displayed excerpt is exactly the bounded text supplied to Hy3 for that
  source.

It cannot automatically guarantee that a citation semantically entails every
claim. Claim-level citation entailment remains an evaluation metric.

Location precision depends on the source:

- PDF: one-based page number;
- Markdown: heading plus source line range;
- plain text: source line range.

Character offsets in extracted PDFs are intentionally not promised.

## Privacy and security

Local:

- the SQLite database stays in the platform user-data directory unless
  `HY3_STUDY_DATA_DIR` overrides it;
- SQLite is not encrypted by this project;
- absolute source paths stay in SQLite and are redacted to `file_name` in MCP
  results;
- source files are read only after real-path allowlist validation and a stable
  snapshot recheck.

Sent to the configured Hy3-compatible endpoint:

- the learner's question or free-text explanation;
- the exact bounded excerpts selected by local retrieval;
- requested level, language, and question-generation controls.

The complete library and SQLite database are not uploaded, but "local library"
does not mean that no content leaves the machine.

The API key is read only from the process environment. It must never be placed
in source files, client recordings, logs, fixtures, or committed databases.
Normal server logs go to `stderr`; `stdout` is reserved for MCP JSON-RPC.

## Failure handling

- Local import and browse remain available without `HY3_API_KEY`.
- A Hy3-backed tool without a key returns an actionable tool error.
- Model JSON is validated with Pydantic.
- Malformed model output gets at most one repair attempt.
- A second validation failure is returned as an explicit tool error.
- Unknown source IDs are rejected rather than silently dropped.
- No-evidence questions return an abstention result instead of calling Hy3.
- Common English and Chinese grading, score, mastery, and definitive
  “already mastered” terms are rejected by a conservative lexical guard. This
  is defense in depth, not semantic certification or proof that every possible
  non-formative statement is detected.

## Deliberate non-goals for the first release

- scanned-PDF OCR;
- DOCX page citations;
- vector databases or embedding services;
- knowledge graphs;
- automatic moving or authoritative auto-classification of files;
- grading, mastery scores, or claims of pedagogical correctness;
- multi-user access or a public HTTP deployment;
- claims that hallucinations are eliminated.
