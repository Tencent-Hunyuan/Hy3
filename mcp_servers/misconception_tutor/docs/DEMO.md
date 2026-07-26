# Real-client demo checklist

Status: not yet executed.
[Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) is open, but
there is currently no real TokenHub call, CodeBuddy call, Cursor call, or
GIF/video. The activity requires evidence from at least two MCP clients; the
planned pair is CodeBuddy and Cursor. Do not replace either run with MCP
Inspector, the local real-stdio test, or a unit test.

## Shared preparation

1. Use a standard Hy3-compatible credential whose terms permit application/API
   access.
2. Use the committed examples pinned to
   `f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3`. Its Git-subdirectory install and
   CLI startup have already been checked; record the exact command used by each
   real client.
3. Put the key in the local process/client configuration only. The server does
   not auto-load `.env`; local terminal checks must use
   `uv run --env-file .env ...` explicitly.
4. Use a clean test directory and a fresh absolute SQLite data directory.
5. Use an Apache-2.0-licensed text-layer document such as this repository's
   `README.md` and `finetune/README.md`.
6. Record the exact server commit SHA, `uv` version, OS, and client version.
7. Run the `uvx` command once before opening the client to warm the cache and
   reduce first-start timeout risk.
8. Verify `hy3-misconception-tutor --check-config` without showing the key.

### CodeBuddy configuration

Use the repository-root `.mcp.json` example. CodeBuddy leaves an unset
`${VAR}` placeholder literal; the server intentionally rejects that value.
Before launching CodeBuddy, define `HY3_API_KEY` and an absolute
`HY3_ALLOWED_ROOTS` in the environment visible to that process. Confirm the
effective values with CodeBuddy diagnostics and the redacted server
`--check-config` output.

### Cursor configuration

Copy the sanitized example to a local `.cursor/mcp.json` and replace the
literal `REPLACE_WITH_TOKENHUB_API_KEY` and
`REPLACE_WITH_ABSOLUTE_MATERIAL_ROOT` values. Do not use `${env:...}` for this
demo and do not commit the filled file. The server rejects unchanged
`REPLACE_WITH_...` values.

## Scenario

Use the same learning loop in both clients:

1. Import the material as course `Hy3 Self-Study`, tags `Hy3` and `reasoning`.
2. Ask for an evidence-grounded explanation of Hy3 context length or reasoning.
3. Provide an intentionally incomplete teach-back:

   > Hy3 has a 256K context window, so a hosted endpoint necessarily accepts a
   > full 256K-token input and retrieval is unnecessary.

4. Call `hy3_tutor_diagnose`.
5. Show the returned confirmed point, omission or misconception, and
   server-rendered file name, redacted source location, and evidence excerpt.
6. Call `hy3_tutor_review_questions` for three questions focused on the
   diagnosed gaps.

The second client must execute a real Hy3-backed call. Merely connecting to the
same already-populated database is insufficient.

For every returned citation, verify that the excerpt shown to the client is the
same bounded excerpt used in that model request. Treat `source_id` as a
server-issued chunk-version identifier, not as a secret or proof that the cited
passage semantically entails the model claim.

## Recording requirements

- Produce one GIF or video per client.
- Record at least 1000 pixels wide so tool names and citations remain legible.
- Show the user prompt, tool invocation, and final result.
- Avoid settings pages containing secret values.
- Show only the sanitized example placeholders in any visible JSON; never show
  the locally filled Cursor file or resolved CodeBuddy values.
- Check terminal history and notifications before recording.
- Review every frame before committing the media.

If a key appears in any frame, revoke it immediately and do not commit the
recording. Removing a later Git commit does not reliably remove a secret from
history.

## Evidence log template

Every field remains pending until a real run supplies it.

| Field | CodeBuddy | Cursor |
|---|---|---|
| Date | Pending | Pending |
| OS | Pending | Pending |
| Client version | Pending | Pending |
| Server commit | Pending | Pending |
| Install command | Pending | Pending |
| Configuration path/method | Pending | Pending |
| Hy3 endpoint/model | Pending | Pending |
| Successful Hy3-backed tool | Pending | Pending |
| Recording path | Pending | Pending |
| Limitations observed | Pending | Pending |
