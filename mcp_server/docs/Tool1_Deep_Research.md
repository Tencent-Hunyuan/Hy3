# Tool1: Deep Research Assistant

## Overview

`deep_research` is the real-time, evidence-driven research engine of Hy3 Developer MCP Server. A user only needs to ask a natural-language question. The tool lets Hy3 discover relevant technical material online, safely retrieves page bodies, identifies versions and sections, and produces a traceable research report with citations.

It turns questions such as "Where is the latest documentation?", "Which version applies?", and "What supports this conclusion?" into one MCP workflow. It is designed for API integration, framework upgrades, version differences, release information, and technical decisions that need verifiable evidence rather than a list of search results.

## Tool Information

| Item | Value |
| --- | --- |
| MCP tool name | `deep_research` |
| Required parameter | `question: string` |
| Meaning | A natural-language research question. It can include a technology, product, requested version, URL, domain, comparison target, or facts to verify. |
| Output | A structured report with conclusions, verbatim citations, sources, version evidence, conflicts, uncertainties, and research statistics. |

The user does not need to write JSON, search queries, or fetch commands. The agent passes the user's question to `question`. When no concrete research topic is present, the tool asks for clarification instead of spending a Hy3 search request.

## Setup and Availability

This tool is included in the **Hy3 Developer MCP Server**. Install and configure the server once from the `mcp_server` root:

```powershell
.\install.ps1
.\api_key.ps1
```

Then add the stdio `command`, `args`, and `cwd` printed by `install.ps1` to the MCP client. Runtime configuration is read from the local Git-ignored `.env`: `HY3_API_KEY`, `HY3_BASE_URL`, and `HY3_MODEL`. Tool1 uses Hy3 TokenHub web search and does not require a separate search API key.

## User Examples

```text
Find the official release date for DeepSeek V4 Flash and its API integration documentation.
```

```text
What is the official asyncio.TaskGroup usage in Python 3.14? Explain task creation,
exception aggregation, and cancellation propagation with official documentation evidence.
```

```text
I use Polars 2.4.0. Explain LazyFrame.collect from that version's official documentation
and compare it with the current stable version.
```

```text
Research the OpenAI-compatible API documentation under https://example.com/docs.
Focus on streaming, tool calling, and authentication.
```

When the user supplies a URL or official domain, Tool1 treats it as a high-priority entry point and constrains subsequent discovery. Without an entry point, Hy3 performs web discovery itself; the external agent does not search on Hy3's behalf.

## Research Pipeline

```text
Natural-language question
  -> Parse technology, version, URL/domain, and research goals
  -> Plan complementary documentation, API-reference, and release queries
  -> Hy3 web discovery
  -> Public-web safety checks and concurrent body retrieval
  -> Extract title, version, date, sections, anchors, and relevant text
  -> Source prioritization and relevance filtering
  -> Hy3 evidence-bound analysis
  -> Verbatim citation and source binding validation
  -> At most one targeted evidence-gap follow-up search
  -> Structured report and research statistics
```

### Research Planning and Versions

Tool1 identifies the technology, requested version, capabilities to verify, and research goals. A requested version remains a hard research boundary and is never silently replaced. When no version is given, stable-version confirmation becomes a research goal and the report states the version assumption.

The tool plans complementary goals for official API references, version-specific behavior, release notes, stable-version confirmation, and version differences. This allows one research call to answer both "how do I use it?" and "what changed in this version?".

### Hy3 Web Discovery and Budgeting

Hy3 discovers candidate pages through TokenHub `web_search_options`. Documentation, API-reference, and release-note queries share one global search budget. The default is `4`, configurable through `RESEARCH_SEARCH_QUERY_LIMIT` from `1` to `6`.

If first-round page bodies do not cover a research goal, Tool1 performs at most one targeted follow-up search within the remaining budget. Search titles are never used as final evidence.

### Secure Retrieval and Content Extraction

Every candidate URL must pass public-web safety checks. Tool1 accepts only HTTP/HTTPS and rejects localhost, private, loopback and reserved addresses, unsafe redirects, embedded credentials, and path escapes. Fetching includes DNS validation, response-size limits, timeouts, and sensitive-value redaction.

Candidate pages are fetched concurrently with stable ordering and isolated per-page failures. The extractor collects page titles, canonical URLs, version and date signals, body text, section headings, anchors, API parameters, examples, limitations, and release information. Navigation, footers, scripts, styles, repeated templates, and irrelevant content are removed before analysis.

### Source Policy and Evidence Binding

Official technical documentation and API references are preferred for behavior claims. Release notes and announcements are used for stable versions, release dates, and version differences. Automatically discovered sources are marked `auto_discovered` and returned with their URLs for review. A source enters the evidence set only after its page body has been retrieved, extracted, and filtered for relevance.

Hy3 analyzes only the evidence bodies retrieved by Tool1. Findings are classified as `fact`, `inference`, or `version_difference`. The summary, version basis, and every key finding are bound to source IDs and citations. Tool1 validates that citations can be located verbatim in extracted text. Material conflicts are listed separately, and unsupported areas are explicitly retained as uncertainties.

## Report Structure

| Field | Description |
| --- | --- |
| `status` | Research state, such as `success` or an evidence-insufficient state |
| `question`, `technology` | Original request and detected technology |
| `requested_version` | Version specified by the user |
| `research_plan` | Goals, query plan, version strategy, and coverage |
| `summary` | Evidence-backed answer to the question |
| `key_findings` | Classified findings with sources and verbatim citations |
| `sources` | Source title, URL, kind, sections, retrieval time, and verification label |
| `version_assumption`, `stable_version_evidence` | Version scope and stable-version evidence |
| `uncertainties`, `conflicts`, `warnings` | Items requiring review or further evidence |
| `research_stats` | Queries, candidates, sources read and used, rounds, concurrency, duration, and goal coverage |

## Best-Fit Scenarios

- Current API, SDK, model, framework, and product research
- Version-specific configuration, parameters, and official examples
- Upgrade planning, deprecations, migration requirements, and behavior changes
- Release-date, feature-availability, and integration verification
- Technical proposals and design reviews that need citations and version scope

Tool1 returns conclusions together with sources, version assumptions, and original evidence so the result can directly support engineering decisions and downstream implementation.

