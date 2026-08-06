#!/usr/bin/env node
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";
import { z } from "zod";
import { searchWeb } from "./tools/search.js";
import { analyzeWithHy3 } from "./tools/analyze.js";
import { deepResearch } from "./tools/research.js";

const server = new Server(
  { name: "hy3-mcp-server", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

// Define tool schemas
const SearchSchema = z.object({
  query: z.string().describe("Search query"),
  maxResults: z.number().min(1).max(10).default(5).describe("Maximum number of results"),
});

const AnalyzeSchema = z.object({
  content: z.string().describe("Content to analyze"),
  instruction: z.string().optional().describe("Specific analysis instruction"),
  thinking: z.boolean().default(true).describe("Enable Hy3 deep thinking mode"),
});

const ResearchSchema = z.object({
  topic: z.string().describe("Research topic"),
  depth: z.enum(["quick", "standard", "deep"]).default("standard").describe("Research depth"),
});

const FormatReportSchema = z.object({
  content: z.string().describe("Content to format into a structured report"),
  title: z.string().optional().describe("Report title"),
  format: z.enum(["markdown", "json"]).default("markdown").describe("Output format"),
});

// Tool handlers
server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "hy3_search",
      description: "Search the web for information on a topic. Returns relevant sources with titles and summaries.",
      inputSchema: { type: "object", properties: { query: { type: "string" }, maxResults: { type: "number", default: 5 } }, required: ["query"] },
    },
    {
      name: "hy3_analyze",
      description: "Send content to Hy3 for deep reasoning and analysis. Supports structured thinking and evidence-based conclusion generation.",
      inputSchema: { type: "object", properties: { content: { type: "string" }, instruction: { type: "string" }, thinking: { type: "boolean", default: true } }, required: ["content"] },
    },
    {
      name: "hy3_research",
      description: "End-to-end research: web search + Hy3 analysis + structured report generation. Returns a complete research report with citations.",
      inputSchema: { type: "object", properties: { topic: { type: "string" }, depth: { type: "string", enum: ["quick", "standard", "deep"], default: "standard" } }, required: ["topic"] },
    },
    {
      name: "hy3_format_report",
      description: "Format content into a well-structured markdown or JSON report. Useful for turning analysis results into readable outputs.",
      inputSchema: { type: "object", properties: { content: { type: "string" }, title: { type: "string" }, format: { type: "string", enum: ["markdown", "json"], default: "markdown" } }, required: ["content"] },
    },
  ],
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    switch (name) {
      case "hy3_search": {
        const { query, maxResults } = SearchSchema.parse(args);
        const results = await searchWeb(query, maxResults);
        const formatted = results.map((r, i) =>
          `### Result ${i + 1}: ${r.title}\nURL: ${r.url}\n${r.content.slice(0, 500)}`
        ).join("\n\n---\n\n");
        return { content: [{ type: "text", text: formatted || "No results found." }] };
      }

      case "hy3_analyze": {
        const { content, instruction, thinking } = AnalyzeSchema.parse(args);
        const result = await analyzeWithHy3({ content, instruction, thinking });
        return { content: [{ type: "text", text: result }] };
      }

      case "hy3_research": {
        const { topic, depth } = ResearchSchema.parse(args);
        const { report, sources } = await deepResearch({ topic, depth });
        const sourceList = sources.length
          ? "\n\n---\n### Sources\n" + sources.map(s => `- [${s.title}](${s.url})`).join("\n")
          : "";
        return { content: [{ type: "text", text: report + sourceList }] };
      }

      case "hy3_format_report": {
        const { content, title, format } = FormatReportSchema.parse(args);
        if (format === "json") {
          const jsonReport = JSON.stringify({
            title: title || "Report",
            generatedAt: new Date().toISOString(),
            content,
          }, null, 2);
          return { content: [{ type: "text", text: jsonReport }] };
        }
        const mdReport = title ? `# ${title}\n\n${content}` : content;
        return { content: [{ type: "text", text: mdReport }] };
      }

      default:
        throw new Error(`Unknown tool: ${name}`);
    }
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    return { content: [{ type: "text", text: `Error: ${message}` }], isError: true };
  }
});

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("hy3-mcp-server running on stdio");
}

main().catch((error) => {
  console.error("Fatal error:", error);
  process.exit(1);
});
