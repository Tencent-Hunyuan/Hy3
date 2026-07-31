from typing import Protocol

from .models import FixPlan, Hy3Review, ScanReport


class Hy3Reasoner(Protocol):
    """External reasoning boundary implemented by the Hy3 API adapter."""

    async def review(self, report: ScanReport, context: str) -> Hy3Review: ...

    async def plan_fixes(self, report: ScanReport, finding_ids: list[str]) -> FixPlan: ...
