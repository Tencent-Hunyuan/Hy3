import assert from "node:assert/strict";
import test from "node:test";

import { parseDuration } from "../src/duration.js";

test("parses a single duration component", () => {
  assert.equal(parseDuration("45s"), 45);
  assert.equal(parseDuration("15m"), 900);
  assert.equal(parseDuration("2h"), 7200);
});

test("parses composite duration components", () => {
  assert.equal(parseDuration("1h30m"), 5400);
  assert.equal(parseDuration("2m10s"), 130);
  assert.equal(parseDuration("1h2m3s"), 3723);
});

test("allows surrounding whitespace", () => {
  assert.equal(parseDuration(" 1h30m "), 5400);
});

test("rejects malformed or ambiguous durations", () => {
  assert.throws(() => parseDuration(""), /Invalid duration/);
  assert.throws(() => parseDuration("1hfoo30m"), /Invalid duration/);
  assert.throws(() => parseDuration("1h30"), /Invalid duration/);
  assert.throws(() => parseDuration("1h20h"), /Invalid duration/);
  assert.throws(() => parseDuration("30m1h"), /Invalid duration/);
});
