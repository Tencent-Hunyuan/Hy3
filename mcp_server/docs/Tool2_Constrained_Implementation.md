# Tool2: Constraint-Governed Implementation Assistant

## Overview

`implement_with_constraints` converts natural-language development requirements into a **confirmable, verifiable, and traceable change contract**. It lets Hy3 understand the request and project structure, then fixes the allowed files, interface rules, dependency policy, validation plan, and expected outputs in a contract. No project file is changed until the user explicitly confirms that contract.

It changes AI implementation from "edit first, inspect later" to "agree first, confirm, implement, and verify." Users can see exactly what will be changed, what must not be changed, and how completion will be proven before any write occurs.

## Tool Information

| Item | Value |
| --- | --- |
| MCP tool name | `implement_with_constraints` |
| Parameter | `request: string` |
| Meaning | A natural-language development request. Confirmation includes the prior `contract_id` and clear execution intent. |
| Output | A change contract before confirmation; implementation status, operation-level diff, validation results, and constraint evidence after confirmation. |

The tool is included in Hy3 Developer MCP Server after one server installation and client connection. Users describe the task normally in the MCP client; JSON is not required.

## Contract-Protected Workflow

```text
User request and constraints
  -> Collect project baseline: Git state, files, dependencies, symbols, tests
  -> Hy3 compiles a structured change contract
  -> Validate ambiguity, conflicts, scope, and dependency policy
  -> User reviews and explicitly confirms
  -> Recheck that the project baseline has not changed
  -> Hy3 generates edits inside the allowed paths
  -> Scope, interface, dependency, syntax, internal-API, and validation checks
  -> Return concrete failures for targeted repair, up to three constrained attempts
  -> Keep verified edits and return diff plus evidence
```

### Contract First

The contract records `goal`, `inputs`, `outputs`, `steps`, `allowed_files`, `forbidden_files`, file-creation and deletion policy, dependency policy, public-interface lock, smoke-test rules, output requirements, ambiguities, and conflicts.

When important behavior cannot be established from the request and project facts, Tool2 returns a contract-review result rather than treating a guess as permission.

### Explicit User Confirmation

The first request returns `confirmation_required` and a `contract_id`; it does not write project files. After reviewing the contract, the user confirms it:

```text
contract_id: 0123456789abcdef0123456789abcdef
Confirm and execute this contract.
```

The contract ID is a confirmation credential for that exact project state. Tool2 validates the Git baseline and workspace snapshot before it writes, ensuring the user confirms the same project and the same restrictions.

### Restricted Generation and Targeted Repair

After confirmation, Hy3 receives context only from contract-permitted files and returns complete file edits. Tool2 checks paths and forbidden files before applying a candidate, then runs deterministic project validation. A failed candidate is restored and receives concrete validation feedback for the next attempt; the confirmed scope and dependency policy never expand during repair.

## Verification System

| Check | Protection |
| --- | --- |
| Git state and snapshots | Confirms the project did not change after contract compilation |
| Change scope | Limits edits to `allowed_files`; rejects unauthorized creation or deletion |
| File protection | Rejects sensitive files, protected directories, symlinks, and project escapes |
| File types | Supports controlled Python, Python-project configuration, and UTF-8 text-document changes |
| Python syntax | Parses changed Python files with AST |
| Public interfaces | Can lock public function, class, and method signatures |
| Imports and dependencies | Detects unapproved and forbidden dependencies and metadata changes |
| Internal APIs | Checks local symbols, calls, and dynamic-behavior risks |
| Smoke tests | Runs only user-confirmed, read-only, parameter-validated test commands |
| Output contract | Verifies explicitly permitted output paths and expected text |

Every completed result includes `constraint_evidence`, proving the requested goal, file scope, prohibited items, interface rules, dependency policy, and validations.

## User Examples

### Strict Documentation Change

```text
Project path: D:/project
Only modify README.md. Do not change source code, scripts, images, or any other files.
Do not add dependencies or files. Do not run commands.

Add a Quick Start prerequisite explaining that TAP clients need Linux root privileges or CAP_NET_ADMIN.
```

### Constrained Feature Work

```text
Project path: D:/project
Add request timeout retries to src/client.py without changing public interfaces.
Only modify src/client.py and tests/test_client.py. Do not add dependencies.
After confirmation, run python -m pytest -q tests/test_client.py.
```

### Confirmation

```text
Confirm the contract from the previous step.
```

In an actual MCP call, the agent carries the prior `contract_id`; users do not need to remember or invent it.

## Implementation Result

| Field | Description |
| --- | --- |
| `status` | Such as `implemented` or an implementation state |
| `contract_id`, `contract` | The confirmed contract that was executed |
| `attempts` | Generation and targeted-repair attempts used |
| `changed_files` | Actual project files changed |
| `diff` | Operation-level unified diff |
| `validation_issues` | Structured failures, empty on success |
| `constraint_evidence` | Evidence for every confirmed constraint |
| `git_status_before`, `git_status_after` | Git state before and after writing |

Tool2 explains not only what changed, but also why it was authorized, why it stayed within scope, and which checks passed. After a successful implementation, Tool3 can independently review the real Git diff.

## Best-Fit Scenarios

- Bug fixes and feature work with strict file boundaries
- Maintenance that must preserve public interfaces
- Changes that may not add dependencies
- Teams that require plan review before AI writes code
- Engineering workflows requiring diffs, validation, and contract evidence for every AI change

Tool2 keeps control with the user while placing Hy3 implementation inside auditable, verifiable engineering guardrails.

