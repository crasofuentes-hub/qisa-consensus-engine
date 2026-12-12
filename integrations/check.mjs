import assert from "node:assert/strict";
import { audit } from "./qisa.mjs";

const config = { python: process.argv[2] || "python" };
const input = {
  title: "Test load",
  unit: "items",
  initial: 0,
  policy: { method: "weighted_majority", target: 4 },
  proposals: [
    { name: "A", value: 4, confidence: 0.7 },
    { name: "B", value: 10, confidence: 0.3 },
  ],
};
const report = await audit("run", input, config);
assert.equal(report.data.result.value, 4);
const pin = { ...config, expected: report.data.digest };
const verified = await audit("verify", report.raw, pin);
assert.equal(verified.data.pinned, true);
assert.equal((await audit("replay", report.raw, pin)).raw, report.raw);
await assert.rejects(audit("verify", report.raw.replace("Test load", "Changed"), pin));
input.proposals[0].confidence = 0.3;
const split = await audit("run", input, config);
assert.equal(split.data.result.abstained, true);
assert.equal(split.data.result.value, null);
console.log(
  "Node bridge OK: selection, pinned verification, exact replay, alteration rejection, abstention",
);
