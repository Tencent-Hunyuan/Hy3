import test from "node:test";
import assert from "node:assert/strict";
import { formatReport } from "../dist/format.js";

test("formatReport produces markdown with title", () => {
  const out = formatReport({ content: "body", title: "Title" });
  assert.equal(out, "# Title\n\nbody");
});

test("formatReport returns plain content without title", () => {
  const out = formatReport({ content: "body" });
  assert.equal(out, "body");
});

test("formatReport produces JSON with metadata", () => {
  const out = JSON.parse(formatReport({ content: "body", title: "Title", format: "json" }));
  assert.equal(out.title, "Title");
  assert.equal(out.content, "body");
  assert.ok(out.generatedAt);
});