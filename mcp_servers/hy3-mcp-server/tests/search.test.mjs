import test from "node:test";
import assert from "node:assert/strict";

process.env.HY3_API_KEY = "test-key";
process.env.TAVILY_API_KEY = "";

const { searchWeb } = await import("../dist/tools/search.js");

test("searchWeb returns empty results when Tavily is not configured", async () => {
  const results = await searchWeb("anything");
  assert.deepEqual(results, []);
});