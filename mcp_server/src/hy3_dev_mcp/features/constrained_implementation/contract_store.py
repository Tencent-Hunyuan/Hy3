"""In-memory storage for user-confirmable constrained implementation contracts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from hy3_dev_mcp.features.constrained_implementation.schemas import ChangeContract
from hy3_dev_mcp.features.constrained_implementation.workspace import (
    ProjectInventory,
    WorkspaceSnapshot,
)


class ContractStoreError(RuntimeError):
    """Raised when a contract confirmation cannot be resolved safely."""


@dataclass(frozen=True)
class PendingContract:
    """A short-lived compiled contract waiting for explicit user confirmation."""

    contract: ChangeContract
    project_root: str
    inventory: ProjectInventory
    snapshot: WorkspaceSnapshot
    git_status: tuple[str, ...]
    created_at: datetime


class ContractStore:
    """Keep confirmation state in process memory instead of project files."""

    def __init__(self, ttl_minutes: int = 30) -> None:
        self._ttl = timedelta(minutes=ttl_minutes)
        self._contracts: dict[str, PendingContract] = {}

    def save(
        self,
        contract: ChangeContract,
        project_root: str,
        inventory: ProjectInventory,
        snapshot: WorkspaceSnapshot,
        git_status: tuple[str, ...],
    ) -> str:
        """Store a ready contract and return an opaque confirmation identifier."""
        self._drop_expired()
        contract_id = uuid4().hex
        self._contracts[contract_id] = PendingContract(
            contract=contract,
            project_root=project_root,
            inventory=inventory,
            snapshot=snapshot,
            git_status=git_status,
            created_at=datetime.now(timezone.utc),
        )
        return contract_id

    def consume(
        self,
        contract_id: str,
        project_root: str | None = None,
    ) -> PendingContract:
        """Return one saved contract once, optionally checking its project root."""
        self._drop_expired()
        pending = self._contracts.get(contract_id)
        if not pending:
            raise ContractStoreError(
                "The contract_id is unknown or expired. Compile and confirm a new contract."
            )
        if project_root is not None and pending.project_root != project_root:
            raise ContractStoreError(
                "The contract_id belongs to a different project_path."
            )
        del self._contracts[contract_id]
        return pending

    def _drop_expired(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [
            contract_id
            for contract_id, pending in self._contracts.items()
            if now - pending.created_at > self._ttl
        ]
        for contract_id in expired:
            del self._contracts[contract_id]
