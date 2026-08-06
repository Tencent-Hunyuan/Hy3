import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const root = path.dirname(fileURLToPath(import.meta.url));
const transport = new StdioClientTransport({
  command: process.execPath,
  args: [path.join(root, "..", "dist", "index.js")],
  env: {
    ...process.env,
    HY3_API_KEY: process.env.HY3_API_KEY || "smoke-test-key",
  },
});

const client = new Client({ name: "hy3-smoke", version: "1.0.0" });
await client.connect(transport);
const tools = await client.listTools();
console.log("connected; tools:", tools.tools.map((t) => t.name).join(", "));

const result = await client.callTool({
  name: "hy3_format_report",
  arguments: { content: "MCP smoke test passed", title: "Smoke Report", format: "markdown" },
});
console.log("call result:", result.content?.[0]?.text ?? JSON.stringify(result));

await client.close();