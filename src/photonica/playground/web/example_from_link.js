// Start Playground with the weights and one input column from How it works.
export function exampleFromLink(hash) {
  const params = new URLSearchParams(hash.slice(1));
  const numbers = (key) => params.get(key)?.split(",").map((x) => x.trim() ? Number(x) : NaN);
  const matrix = numbers("matrix");
  const inputs = numbers("inputs");
  if (matrix?.length !== 4 || inputs?.length !== 2 || !matrix.some(Boolean)) return;
  if (![...matrix, ...inputs].every((x) => Math.abs(x) <= 1 && Number.isInteger(x * 10))) return;
  return { matrix: [matrix.slice(0, 2), matrix.slice(2)], inputs };
}
