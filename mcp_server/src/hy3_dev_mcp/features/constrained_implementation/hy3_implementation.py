"""Hy3 structured contract compilation and constrained file-edit generation."""

from __future__ import annotations

import json
from typing import Protocol

from openai import OpenAI

from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ChangeContract,
    FileEdit,
    ImplementationInputError,
    ValidationIssue,
)
from hy3_dev_mcp.features.constrained_implementation.workspace import (
    ProjectInventory,
)


class ImplementationAnalyzer(Protocol):
    """Compiles user requirements and proposes bounded source edits."""

    def compile_contract(
        self,
        request: str,
        constraints: tuple[str, ...],
        inventory: ProjectInventory,
    ) -> ChangeContract:
        """Compile a structured contract without changing files."""

    def generate_edits(
        self,
        contract: ChangeContract,
        source_context: dict[str, str],
        issues: tuple[ValidationIssue, ...],
        attempt: int,
    ) -> tuple[FileEdit, ...]:
        """Generate only complete replacements for contract-allowed files."""


class Hy3ImplementationAnalyzer:
    """Call a Hy3 OpenAI-compatible API for constrained implementation work."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float,
    ) -> None:
        self._client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
            max_retries=1,
        )
        self._model = model

    def compile_contract(
        self,
        request: str,
        constraints: tuple[str, ...],
        inventory: ProjectInventory,
    ) -> ChangeContract:
        """Use Hy3 to turn a request into a confirmation-ready contract."""
        content = self._complete(
            system=(
                "You compile software requirements into strict implementation "
                "contracts. Do not write code. Do not invent project files, "
                "dependencies, APIs, test commands, or user approvals. When "
                "information is missing, place it in ambiguities. When requirements "
                "conflict, place the exact conflict in conflicts."
            ),
            prompt=_contract_prompt(request, constraints, inventory),
        )
        return _parse_contract(content)

    def generate_edits(
        self,
        contract: ChangeContract,
        source_context: dict[str, str],
        issues: tuple[ValidationIssue, ...],
        attempt: int,
    ) -> tuple[FileEdit, ...]:
        """Use Hy3 to generate complete content only for approved files."""
        content = self._complete(
            system=(
                "You are a constrained Python implementation worker. Return only "
                "the requested JSON. You may edit only allowed_files, must preserve "
                "all immutable contract restrictions, and must make the minimum "
                "change needed. Do not use dynamic imports, eval, exec, getattr, "
                "globals, or filesystem access outside the project."
            ),
            prompt=_edit_prompt(contract, source_context, issues, attempt),
        )
        return _parse_file_edits(content)

    def _complete(self, system: str, prompt: str) -> str:
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception as error:
            raise ImplementationAnalysisError(
                "Hy3 implementation request failed. Check HY3 API configuration and connectivity."
            ) from error
        return response.choices[0].message.content or ""


class ImplementationAnalysisError(RuntimeError):
    """Raised when Hy3 fails to produce valid constrained output."""


def _contract_prompt(
    request: str,
    constraints: tuple[str, ...],
    inventory: ProjectInventory,
) -> str:
    return f"""
User development request:
{request}

Additional user constraints:
{json.dumps(list(constraints), ensure_ascii=False)}

Read-only project inventory:
{json.dumps(inventory.to_prompt_payload(), ensure_ascii=False)}

Return exactly one JSON object:
{{
  "goal": "concise Chinese implementation goal",
  "inputs": ["known input files or data"],
  "outputs": ["known output files or behavior"],
  "steps": ["implementation step"],
  "allowed_files": ["project-relative source/config path"],
  "forbidden_files": ["project-relative path"],
  "allow_new_files": false,
  "allow_delete_files": false,
  "allow_new_dependencies": false,
  "allowed_new_dependencies": [],
  "forbidden_dependencies": [],
  "lock_public_interfaces": true,
  "allow_dependency_install": false,
  "allow_smoke_test": false,
  "smoke_test_command": [],
  "allow_output_files": false,
  "expected_output_paths": [],
  "expected_output_text": {{}},
  "validation_checks": [
    "change_scope",
    "forbidden_files",
    "public_signatures",
    "imports",
    "internal_api",
    "python_syntax"
  ],
  "ambiguities": [],
  "conflicts": []
}}

Rules:
1. allowed_files must only contain paths present in the inventory unless
   allow_new_files is true.
2. Never claim user approval for new dependencies, dependency installation,
   file deletion, smoke tests, output files, or public interface changes unless
   the request explicitly says so.
3. If requested behavior requires information not present in the request or
   inventory, add a precise ambiguity instead of guessing.
4. If "only one file" conflicts with creating another file, or dependency
   restrictions conflict with a requested library, put that in conflicts.
5. Use only Python source or Python project configuration paths for this first version.
""".strip()


def _edit_prompt(
    contract: ChangeContract,
    source_context: dict[str, str],
    issues: tuple[ValidationIssue, ...],
    attempt: int,
) -> str:
    return f"""
Confirmed contract:
{json.dumps(contract.to_dict(), ensure_ascii=False)}

Allowed file context:
{json.dumps(source_context, ensure_ascii=False)}

Attempt number: {attempt}
Previous deterministic validation failures:
{json.dumps([issue.to_dict() for issue in issues], ensure_ascii=False)}

Return exactly one JSON object:
{{
  "edits": [
    {{
      "path": "one path from allowed_files",
      "content": "complete UTF-8 file content"
    }}
  ]
}}

Rules:
1. Return complete replacement content, not patches.
2. Do not include any path outside allowed_files.
3. Make no edit if the contract cannot be satisfied; return an empty edits list.
4. Every retry must specifically address the supplied deterministic failures.
5. Do not relax or reinterpret any confirmed contract field.
""".strip()


def _parse_contract(content: str) -> ChangeContract:
    data = _parse_json_object(content)
    try:
        return ChangeContract(
            goal=_string(data, "goal"),
            inputs=_string_items(data.get("inputs")),
            outputs=_string_items(data.get("outputs")),
            steps=_string_items(data.get("steps")),
            allowed_files=_string_items(data.get("allowed_files")),
            forbidden_files=_string_items(data.get("forbidden_files")),
            allow_new_files=_bool(data, "allow_new_files"),
            allow_delete_files=_bool(data, "allow_delete_files"),
            allow_new_dependencies=_bool(data, "allow_new_dependencies"),
            allowed_new_dependencies=_string_items(
                data.get("allowed_new_dependencies")
            ),
            forbidden_dependencies=_string_items(data.get("forbidden_dependencies")),
            lock_public_interfaces=_bool(data, "lock_public_interfaces"),
            allow_dependency_install=_bool(data, "allow_dependency_install"),
            allow_smoke_test=_bool(data, "allow_smoke_test"),
            smoke_test_command=_string_items(data.get("smoke_test_command")),
            allow_output_files=_bool(data, "allow_output_files"),
            expected_output_paths=_string_items(data.get("expected_output_paths")),
            expected_output_text=_output_text_items(data.get("expected_output_text")),
            validation_checks=_string_items(data.get("validation_checks")),
            ambiguities=_string_items(data.get("ambiguities")),
            conflicts=_string_items(data.get("conflicts")),
        )
    except ImplementationInputError as error:
        raise ImplementationAnalysisError(
            f"Hy3 returned an invalid change contract: {error}"
        ) from error


def _parse_file_edits(content: str) -> tuple[FileEdit, ...]:
    data = _parse_json_object(content)
    raw_edits = data.get("edits")
    if not isinstance(raw_edits, list):
        raise ImplementationAnalysisError("Hy3 returned an invalid edits value.")
    edits: list[FileEdit] = []
    for item in raw_edits:
        if not isinstance(item, dict):
            raise ImplementationAnalysisError("Hy3 returned an invalid file edit.")
        try:
            edits.append(
                FileEdit(
                    path=_string(item, "path"),
                    content=_string(item, "content"),
                )
            )
        except ImplementationInputError as error:
            raise ImplementationAnalysisError(
                f"Hy3 returned an invalid file edit: {error}"
            ) from error
    return tuple(edits)


def _parse_json_object(content: str) -> dict[str, object]:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0].strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end < start:
        raise ImplementationAnalysisError("Hy3 returned no JSON object.")
    try:
        value = json.loads(stripped[start : end + 1])
    except json.JSONDecodeError as error:
        raise ImplementationAnalysisError(
            "Hy3 returned invalid structured implementation output."
        ) from error
    if not isinstance(value, dict):
        raise ImplementationAnalysisError(
            "Hy3 returned invalid structured implementation output."
        )
    return value


def _string(data: dict[str, object], field_name: str) -> str:
    value = data.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise ImplementationInputError(f"{field_name} must be a non-empty string.")
    return value.strip()


def _string_items(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    )


def _output_text_items(value: object) -> tuple[tuple[str, tuple[str, ...]], ...]:
    if not isinstance(value, dict):
        return ()
    output_text: list[tuple[str, tuple[str, ...]]] = []
    for path, expected_values in value.items():
        if not isinstance(path, str) or not isinstance(expected_values, list):
            continue
        values = tuple(
            item.strip()
            for item in expected_values
            if isinstance(item, str) and item.strip()
        )
        if values:
            output_text.append((path.strip(), values))
    return tuple(output_text)


def _bool(data: dict[str, object], field_name: str) -> bool:
    if field_name not in data:
        raise ImplementationInputError(f"{field_name} must be a boolean.")
    value = data[field_name]
    if not isinstance(value, bool):
        raise ImplementationInputError(f"{field_name} must be a boolean.")
    return value
