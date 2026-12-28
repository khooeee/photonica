// A number with two decimals, never "-0.00".

export function tidy(value) {
  return (Math.abs(value) < 0.005 ? 0 : value).toFixed(2);
}
