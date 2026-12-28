import { multiply, exitPowers } from "./optical_math.js";
import { wave } from "./wave.js";

const find = (id) => document.getElementById(id);
const number = (x, places = 1) => x.toFixed(places).replace("-", "−");
const columns = [find("first"), find("second")];
const products = document.querySelectorAll(".terms > div");
const outputs = document.querySelectorAll(".sums > div");
const motion = find("motion");
const tips = [
  "In row 2, −0.5 flips the second wave. The waves cancel. Try Column 2.",
  "Now input 2 is negative. Row 1 goes dark and row 2 flips the wave back.",
];
let edited = false;
let selected = 0;

function sliders(parent, name, isInput) {
  return [0, 1].map((row) => [0, 1].map((col) => {
    const cell = parent.appendChild(document.createElement("label"));
    cell.className = (isInput ? row : col) === 0 ? "blue" : "gold";
    const text = cell.appendChild(document.createElement("span"));
    const track = cell.appendChild(document.createElement("input"));
    Object.assign(track, { type: "range", min: -1, max: 1, step: 0.1 });
    track.setAttribute("aria-label", name + ", row " + (row + 1) + ", column " + (col + 1));
    track.addEventListener("input", () => {
      if (isInput) selected = col;
      edited = true;
      draw();
    });
    if (isInput) track.addEventListener("focus", () => selectColumn(col));
    return { cell, text, track };
  }));
}

const weights = sliders(find("weights"), "Weight", false);
const signals = sliders(find("signals"), "Input", true);
const results = [0, 1].map(() => [0, 1].map(() =>
  find("result").appendChild(document.createElement("output"))));

function read(grid) {
  return grid.map((row) => row.map(({ text, track }) => {
    text.textContent = number(track.valueAsNumber);
    return track.valueAsNumber;
  }));
}

function selectColumn(column) {
  selected = column;
  draw();
}

function draw() {
  const a = read(weights);
  const b = read(signals);
  const result = multiply(a, b);
  const input = b.map((row) => row[selected]);

  find("tip").textContent = edited
    ? "Each column of B gets its own pass through the same weights."
    : tips[selected];
  columns.forEach((button, i) => button.setAttribute("aria-pressed", String(i === selected)));
  result.forEach((row, r) => row.forEach(({ sum }, col) => {
    const value = results[r][col];
    value.textContent = number(sum, 2);
    value.setAttribute("aria-label", "Row " + (r + 1) + ", column " + (col + 1));
    for (const cell of [signals[r][col].cell, value]) {
      cell.classList.toggle("selected", col === selected);
      cell.classList.toggle("inactive", col !== selected);
    }
  }));

  input.forEach((x, i) => {
    find("x" + (i + 1)).textContent = number(x);
    wave(find("input" + (i + 1)), x);
  });
  outputs.forEach((output, r) => {
    const { terms, sum } = result[r][selected];
    terms.forEach((term, i) => {
      const product = products[2 * r + i];
      product.querySelector("span").textContent = "× " + number(a[r][i]);
      product.querySelector("strong").textContent = number(term, 2);
      wave(product.querySelector("svg"), term);
    });
    wave(output.querySelector("svg"), sum);
    output.querySelector("em").textContent = interference(terms, sum);
    output.querySelector(".blue").textContent = number(terms[0], 2);
    output.querySelector(".gold").textContent = (terms[1] < 0 ? "− " : "+ ") + number(Math.abs(terms[1]), 2);
    output.querySelector("strong").textContent = number(sum, 2);
  });

  // The standalone page works without the chip simulator.
  const link = find("simulate");
  if (!link) return;
  // The chip tuner needs a nonzero matrix. The ideal diagram also handles zero.
  link.hidden = !a.flat().some(Boolean);
  link.hash = new URLSearchParams({ matrix: a.flat().join(","), inputs: input.join(",") });
}

function interference([one, two], sum) {
  if (!one && !two) return "No waves";
  if (!one || !two) return "One wave";
  if (one * two > 0) return "Reinforce";
  return sum === 0 ? "Cancel" : "Partly cancel";
}

function drawMixer() {
  const delay = find("delay").valueAsNumber;
  find("degrees").textContent = delay + "°";
  wave(find("laser"), 1);
  wave(find("heated"), Math.SQRT1_2, delay);
  wave(find("reference"), Math.SQRT1_2);
  const powers = exitPowers(delay);
  const percent = (power) => {
    if (power > 0 && power < 0.01) return "<1%";
    if (power < 1 && power > 0.99) return ">99%";
    return Math.round(power * 100) + "%";
  };
  find("upper").textContent = percent(powers[0]);
  find("lower").textContent = percent(powers[1]);
  find("transmission").textContent = "Exit 1 has " + number(Math.sqrt(powers[0]), 2)
    + " × the incoming wave height and " + percent(powers[0]) + " of the power.";
  document.querySelectorAll("meter").forEach((meter, i) => { meter.value = powers[i]; });
}

function setGrid(grid, values) {
  grid.forEach((row, r) => row.forEach(({ track }, c) => { track.value = values[r][c]; }));
}

function reset() {
  setGrid(weights, [[0.5, 0.5], [0.5, -0.5]]);
  setGrid(signals, [[1, 1], [1, -1]]);
  edited = false;
  find("delay").value = 120;
  selectColumn(0);
  drawMixer();
}

function pause(paused) {
  document.body.classList.toggle("paused", paused);
  motion.textContent = paused ? "Play waves" : "Pause waves";
}

columns.forEach((button, i) => button.addEventListener("click", () => selectColumn(i)));
find("reset").addEventListener("click", reset);
find("delay").addEventListener("input", drawMixer);
motion.addEventListener("click", () => pause(!document.body.classList.contains("paused")));
pause(matchMedia("(prefers-reduced-motion: reduce)").matches);
reset();
