// One pass per input column. Keep each wave's signed contribution for the diagram.
export function multiply(weights, inputs) {
  return weights.map((row) => inputs[0].map((_, column) => {
    // Sliders move in tenths. Add integer hundredths so 0.3 × 0.3 and
    // −0.1 × 0.9 cancel exactly, including on the wave display.
    const [a, b] = row.map((weight, i) => Math.round(weight * inputs[i][column] * 100));
    return { terms: [a / 100, b / 100], sum: (a + b) / 100 };
  }));
}

// With ideal 50/50 splitters, the two exit fields are (1 ± exp(iθ)) / 2.
// Power is the squared magnitude of the field.
export function exitPowers(degrees) {
  const upper = (1 + Math.cos(degrees * Math.PI / 180)) / 2;
  return [upper, 1 - upper];
}
