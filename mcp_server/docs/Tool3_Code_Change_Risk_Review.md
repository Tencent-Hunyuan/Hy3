# Tool3: Code Change Risk Review Assistant

## What It Does

`review_code_changes` is the Hy3 Developer MCP Server tool dedicated to **finding bugs in real Git diffs**.

It reviews completed code changes and asks the engineering questions that matter: Can this change make the feature behave incorrectly? Does it miss null, error, boundary, or concurrency paths? Do callers still work? Are APIs, configuration, protocols, and data formats compatible? Has a security boundary weakened? Do tests cover the risky behavior?

Tool3 does more than check whether the right files changed. Even when a change fully complies with a Tool2 contract, Tool3 independently determines whether the code itself can introduce logic bugs, behavior regressions, compatibility failures, network or data-processing errors, or security risks. It is the second engineering-quality gate after implementation.

```text
Real Git diff
  -> Tool3 reads complete changes and project context
  -> Hy3 actively searches for bugs, regressions, and risk
  -> Structured report with real paths, lines, evidence, impact, and fixes
```

## Tool Information

| Item | Value |
| --- | --- |
| MCP tool name | `review_code_changes` |
| Parameter | `request?: string` |
| Meaning | An optional natural-language review request with project path, uncommitted/staged/commit scope, focus areas, and approved read-only checks |
| Inputs | Git diff, before-and-after code, callers, related tests, configuration, and approved check output |
| Output | Severity-sorted bug and risk report with verifiable evidence and minimal-fix guidance |

Tool3 is included with one Hy3 Developer MCP Server installation and client connection. It is always read-only: it does not format, write, install dependencies, or alter Git state.

## How Users Request a Bug Review

### Review Uncommitted Changes

```text
Project path: D:/project
Review the current uncommitted Git changes. Find bugs, behavior regressions,
compatibility issues, security risks, and missing tests. Read-only review only.
```

### Review Staged Changes or a Commit Range

```text
Project path: D:/project
Review staged changes, focusing on public API compatibility and configuration-field changes.
```

```text
Project path: D:/project
Review the range from main to HEAD. Focus on exception paths, edge cases, and concurrency bugs.
```

### Include an Approved Read-Only Check

```text
Project path: D:/project
Review the current changes and run this approved read-only check:
python -m pytest -q tests/test_client.py
Focus on whether any failures are caused by this diff.
```

Without a project path, Tool3 reviews uncommitted changes in the Git worktree associated with the MCP Server startup directory. It supports uncommitted, staged, and commit-range reviews, and includes readable untracked files in uncommitted review.

## Bugs and Risks It Looks For

### Functional Correctness and Regressions

Tool3 inspects diffs and surrounding behavior for errors such as:

- Reversed conditions, missing branches, and incorrect default behavior
- Empty collections, nulls, zero values, oversized input, and index-boundary mistakes
- Swallowed exceptions, incorrect status handling, resource leaks, and timeout errors
- Incorrect update ordering for caches, counters, transactions, and retries
- Races, duplicate side effects, cancellation mistakes, and reentrancy problems
- Parsing, forwarding, serialization, validation, protocol, network, and file-processing errors

It evaluates the modified behavior against existing behavior and call chains, not merely against syntax.

### Cross-File Impact and Compatibility

Tool3 collects before-and-after code, project callers, tests, and configuration to identify broken callers, changed return or exception semantics, incompatible API changes, renamed references, altered environment variables, JSON/configuration fields, data formats, protocols, scripts, and documentation promises.

### Security and Stability

The review targets security and reliability issues related to the change: insufficient validation of input, paths, URLs, commands, deserialization, and permissions; sensitive data exposure; weakened authentication, authorization, isolation, or file/network boundaries; unbounded retries and caches; blocking calls; loops; resource leaks; injection; privilege escalation; and denial-of-service risks.

Sensitive values are redacted before evidence is sent to Hy3, including common keys, tokens, authorization values, private-key blocks, and URL query credentials.

### Test Gaps and Unrelated Changes

Tool3 identifies business logic changes without relevant tests, missing edge and error-path coverage, and unrelated formatting or broad rewrites that can hide real risk. Test suggestions are tied to an identified risk rather than being generic advice.

## Evidence-Driven Review Pipeline

```text
Natural-language review goal
  -> Parse project, scope, focus, and approved checks
  -> Read Git state, file metadata, and unified diff
  -> Identify source, test, config, data, sensitive, and high-risk files
  -> Collect before-and-after files, callers, and related tests
  -> Run approved read-only checks and redact output
  -> Send complete evidence in batches to Hy3
  -> Validate each finding's path, line, and substantive evidence
  -> Merge duplicates and return severity-sorted Chinese findings
  -> Compare Git status before and after to prove read-only behavior
```

For staged review, Tool3 uses the Git index as after-context. For commit-range review, it uses the requested `head_ref` as after-context. This keeps reports precise to the selected change range rather than mixing in later working-tree edits.

Large diffs are reviewed in complete evidence batches, each retaining relevant context. Findings are then deduplicated and merged, preserving coverage as project and diff size grow.

## Controlled Read-Only Checks

With explicit user approval, Tool3 can use real test, lint, type-check, and security-scan output as review evidence. Commands run as argument arrays rather than through a shell and must pass a strict allowlist and parameter policy:

- `pytest` read-only runs are accepted; report, coverage, temporary-directory, and cache-writing parameters are rejected.
- `ruff` accepts only `check`; fixing, formatting, and `noqa` modification are rejected.
- `mypy` rejects type installation and cache-directory writes.
- `bandit` and `pyright` reject report-output and stub-generation behavior.
- Installers, deletion commands, shells, unapproved commands, and dangerous parameters are rejected.

Tool3 compares project snapshots and Git state before and after every check, then supplies only redacted output to Hy3.

## Report Format

Each confirmed finding contains:

| Field | Meaning |
| --- | --- |
| `severity` | Priority, such as blocking, important, normal, or suggestion |
| `title` | One-sentence description of the bug or risk |
| `path`, `line` | Real file and code location |
| `evidence` | Diff, code, or contextual evidence supporting the judgment |
| `impact` | The likely failure, regression, compatibility, or security consequence |
| `minimal_fix` | The smallest practical repair direction |
| `test_suggestion` | A concrete scenario that reproduces and validates the risk |

The report also includes `changed_files`, `risk_signals`, `check_results`, `remaining_validation_boundaries`, and `git_status_before` / `git_status_after`. Findings without real paths and substantive evidence are filtered out.

## Example: Detecting a Real Logic Regression

Assume a virtual switch previously drops unknown destination MAC addresses. A change replaces that behavior with:

```python
vswitch_socket.sendto(ethernet_frame, next(iter(mac_address_table.values())))
```

Tool3 can identify the bug: unknown unicast frames are no longer dropped but are sent to an arbitrary client in the MAC table. In a multi-client environment, an unrelated host can receive the frame. The report links the original Drop behavior, current diff, and documented forwarding policy, then recommends restoring Drop or implementing a clearly defined flood strategy that excludes the source and is covered by multi-client tests.

The code may parse correctly, change only one file, and comply with an allowed-file contract, yet still contain a production logic bug. Tool3 is built to find exactly this class of issue.

## Working with Tool1 and Tool2

```text
Tool1: obtain current official documentation, version facts, and evidence
  -> Tool2: turn a requirement into a confirmed, constrained implementation
    -> Tool3: independently find bugs, regressions, and test gaps in the real Git diff
```

Together, the three tools form a full workflow from understanding the current source of truth, to controlled implementation, to independent risk discovery.

## Best-Fit Scenarios

- Pre-commit, pre-merge, pull-request, and release review
- Independent bug review after Hy3 or other AI-generated code
- Regression analysis for multi-file refactors, API changes, configuration upgrades, and protocol changes
- Reviews that need test, lint, type-check, or security-scan evidence
- Production repositories where the review process must never change files

Tool3 grounds Hy3 analysis in real Git diffs, real call relationships, and real verification output, so every finding can be located in code, discussed in context, and turned into a focused repair.

