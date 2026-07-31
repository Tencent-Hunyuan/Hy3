from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from .config import Settings
from .hy3_client import OpenAIHy3Reasoner
from .models import AccessibilityReview, ComparisonReport, FixPlanReport, ScanReport
from .service import AccessLensService


def create_server(service: AccessLensService) -> FastMCP:
    server = FastMCP(
        "Hy3 AccessLens",
        instructions=(
            "Evidence-first static accessibility review for local HTML, JSX, TSX, Vue, and "
            "Svelte files. Static checks are deterministic; Hy3 adds bounded impact analysis "
            "and repair planning. Results assist review and do not certify WCAG compliance."
        ),
    )

    read_only = ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    )

    @server.tool(
        name="accesslens_scan_file", annotations=read_only, structured_output=True
    )
    def scan_file(path: str) -> ScanReport:
        """Scan one allowed local UI source file and return evidence-backed static findings.

        Args:
            path: Absolute or working-directory-relative path under ACCESSLENS_ALLOWED_ROOTS.
        """

        return service.scan_file(path)

    @server.tool(
        name="accesslens_review_page", annotations=read_only, structured_output=True
    )
    async def review_page(path: str, context: str = "") -> AccessibilityReview:
        """Ask Hy3 to prioritize static findings and explain their user impact.

        Args:
            path: Allowed local UI source file to scan before Hy3 analysis.
            context: Optional user flow or product context, limited to 500 characters.
        """

        return await service.review_file(path, context=context)

    @server.tool(
        name="accesslens_plan_fixes", annotations=read_only, structured_output=True
    )
    async def plan_fixes(path: str, finding_ids: list[str]) -> FixPlanReport:
        """Ask Hy3 for a read-only repair plan for current deterministic finding IDs.

        Args:
            path: Allowed local UI source file whose findings will be recomputed.
            finding_ids: One or more finding IDs returned by accesslens_scan_file.
        """

        return await service.plan_fixes(path, finding_ids)

    @server.tool(
        name="accesslens_compare_files", annotations=read_only, structured_output=True
    )
    def compare_files(before_path: str, after_path: str) -> ComparisonReport:
        """Compare two allowed UI source files and report resolved or introduced rules.

        Args:
            before_path: Original local UI source file under an allowed root.
            after_path: Candidate fixed file under an allowed root.
        """

        return service.compare_files(before_path, after_path)

    return server


def build_default_server() -> FastMCP:
    settings = Settings.from_env()
    reasoner = OpenAIHy3Reasoner(settings) if settings.api_key else None
    return create_server(AccessLensService(settings, reasoner=reasoner))


def main() -> None:
    build_default_server().run(transport="stdio")
