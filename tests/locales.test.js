import test from "node:test";
import assert from "node:assert/strict";
import fr from "../locales/fr.json" with { type: "json" };
import en from "../locales/en.json" with { type: "json" };
test("FR / EN", () => {
  assert.deepEqual(Object.keys(fr).sort(), Object.keys(en).sort());
  for (const key in en)
    if (Array.isArray(en[key])) assert.equal(en[key].length, fr[key].length);
});
