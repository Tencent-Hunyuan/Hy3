import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
let client;
let transport;

before(async () => {
  transport = new StdioClientTransport({
    command: process.execPath,
    args: [path.join(root, "dist", "index.js")],
    env: { ...process.env, HY3_API_KEY: "test-key", TAVILY_API_KEY: "" },
  });
  client = new Client({ name: "hy3-test", version: "1.0.0" });
  await client.connect(transport);
});

after(async () => {
  if (client) await client.close();
});

test("listTools returns the four expected tools", async () => {
  const tools = await client.listTools();
  const names = tools.tools.map((tool) => tool.name);
  assert.deepEqual(names, ["hy3_search", "hy3_analyze", "hy3_research", "hy3_format_report"]);
});

test("hy3_format_report returns markdown", async () => {
  const result = await client.callTool({
    name: "hy3_format_report",
    arguments: { content: "hello", title: "Demo", format: "markdown" },
  });
  assert.equal(result.content[0].text, "# Demo\n\nhello");
});

test("hy3_format_report returns JSON", async () => {
  const result = await client.callTool({
    name: "hy3_format_report",
    arguments: { content: "hello", format: "json" },
  });
  const parsed = JSON.parse(result.content[0].text);
  assert.equal(parsed.content, "hello");
});

test("hy3_search without Tavily key returns guidance", async () => {
  const result = await client.callTool({
    name: "hy3_search",
    arguments: { query: "test", maxResults: 3 },
  });
  assert.match(result.content[0].text, /No search results found/);
});