# Evaluation data

Do not commit imported course material or a populated personal SQLite database.
Create a local JSONL file whose gold evidence refers to source IDs produced by a
controlled, redistributable test corpus:

```json
{"id":"zh-short-01","query":"混元","gold_source_ids":["src_0123_0000"],"language":"zh","short_cjk":true,"course":"Hy3","tags":["reasoning"]}
```

Required fields:

- `id`: unique case identifier;
- `query`: lexical query;
- `gold_source_ids`: one or more chunks that independently suffice.

Optional fields:

- `language`: `zh`, `en`, or another reporting stratum;
- `short_cjk`: whether the head query is a two-character CJK term;
- `course`: case-insensitive course filter;
- `tags`: tags that all must match.

Run:

```powershell
uv run python scripts\run_retrieval_eval.py `
  --database C:\path\to\study_library.sqlite3 `
  --cases C:\path\to\reviewed-cases.jsonl `
  --output C:\path\to\retrieval-report.json
```

Gold IDs must be labeled before running the comparison. Do not generate them
from the system's own top results; that would make Recall@k circular.
