import assert from "node:assert/strict";
import test from "node:test";

import { exampleFromLink } from "../src/photonica/playground/web/example_from_link.js";
import { exitPowers, multiply } from "../src/photonica/how_it_works/web/optical_math.js";

test("flipping one input swaps which output goes dark", () => {
  const product = multiply([[0.5, 0.5], [0.5, -0.5]], [[1, 1], [1, -1]]);
  assert.deepEqual(product.map((row) => row.map(({ sum }) => sum)), [[1, 0], [0, 1]]);
  assert.deepEqual(product[1][0].terms, [0.5, -0.5]);
  assert.deepEqual(product[1][1].terms, [0.5, 0.5]);
});

test("each entry pairs a weight row with an input column, including exact decimal cancellation", () => {
  const product = multiply([[0.3, -0.1], [-1, 0.4]], [[0.3, -1], [0.9, 0]]);
  assert.deepEqual(product[0][0], { terms: [0.09, -0.09], sum: 0 });
  assert.equal(product[0][1].sum, -0.3);
  assert.equal(product[1][0].sum, 0.06);
  assert.equal(product[1][1].sum, 1);
});

test("a heater redirects the light while preserving total power", () => {
  assert.deepEqual(exitPowers(0), [1, 0]);
  assert.deepEqual(exitPowers(90), [0.5, 0.5]);
  assert.ok(Math.abs(exitPowers(120)[0] - 0.25) < 1e-12);
  assert.deepEqual(exitPowers(180), [0, 1]);
  for (let degree = 0; degree <= 180; degree++) {
    const [a, b] = exitPowers(degree);
    assert.equal(a + b, 1);
    assert.ok(a >= 0 && b >= 0);
  }
});

test("Playground takes one column and ignores invalid examples", () => {
  assert.deepEqual(exampleFromLink("#matrix=0.5%2C0.5%2C0.5%2C-0.5&inputs=1%2C-1"),
    { matrix: [[0.5, 0.5], [0.5, -0.5]], inputs: [1, -1] });
  for (const hash of ["", "#matrix=1&inputs=1,1", "#matrix=0,0,0,0&inputs=1,1",
    "#matrix=0,1,2,3&inputs=1,0", "#matrix=0,1,0,1&inputs=1,oops", "#matrix=0,1,0,1&inputs=1,"]) {
    assert.equal(exampleFromLink(hash), undefined);
  }
});
