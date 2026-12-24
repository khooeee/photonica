// Connects the controls to the simulator.

import { createChipView } from "./chip_view.js";
import { createRealView } from "./real_view.js";

const FULL_TURN = 2 * Math.PI;
const PRESETS = {
  "Do nothing": [[1, 0], [0, 1]],
  Swap: [[0, 1], [1, 0]],
  "Add and subtract": [[1, 1], [1, -1]],
  "Rotate 45°": [[0.71, -0.71], [0.71, 0.71]],
};
const HEATER_NAMES = ["1  Mix", "2  Scale path 1", "3  Scale path 2", "4  Scale path 2", "5  Mix again"];

const find = (id) => document.getElementById(id);
const drawChip = createChipView(find("chip"));
let drawReal = null; // set the first time the real chip is shown
let lastDrawn = null;

const state = {
  matrix: [[0.5, -0.8], [0.3, 0.9]],
  inputs: [1, 0.5],
  wavelength: 1.55,
  chip: null, // the manufactured chip
  program: null, // the result of the last tuning
  tunedChip: null, // the chip that tuning was done on
  phases: null, // where the heaters are now
};

const matrixSliders = [0, 1].map((row) => [0, 1].map((column) =>
  slider(find("matrix"), {
    name: `Row ${row + 1}, column ${column + 1}`, min: -1, max: 1, step: 0.01,
    onInput: (value) => { state.matrix[row][column] = value; update({ tune: true }); },
  })));

const inputSliders = [0, 1].map((i) => slider(find("inputs"), {
  name: `Input ${i + 1}`, min: -1, max: 1, step: 0.01,
  onInput: (value) => { state.inputs[i] = value; update(); },
}));

const heaterSliders = HEATER_NAMES.map((name, i) => slider(find("heaters"), {
  name, min: 0, max: 360, step: 1, format: (value) => `${Math.round(value)}°`,
  onInput: (value) => { state.phases[i] = (value / 360) * FULL_TURN; update(); },
}));

const colourSlider = slider(find("colour"), {
  name: "Wavelength", min: 1520, max: 1580, step: 0.5, format: (value) => `${value.toFixed(1)} nm`,
  onInput: (value) => { state.wavelength = value / 1000; update(); },
});

const appliedCells = [0, 1, 2, 3].map(() => find("applied").appendChild(document.createElement("div")));

for (const [name, matrix] of Object.entries(PRESETS)) {
  button(find("presets"), name, () => setMatrix(matrix));
}
button(find("presets"), "Random", () => {
  const random = () => Math.round((Math.random() * 2 - 1) * 100) / 100;
  setMatrix([[random(), random()], [random(), random()]]);
});

find("simple-tab").addEventListener("click", () => showView(false));
find("real-tab").addEventListener("click", () => showView(true));
find("tune").addEventListener("click", () => update({ tune: true }));
find("flawed").addEventListener("click", () => changeChip(true));
find("perfect").addEventListener("click", () => changeChip(false));

function setMatrix(matrix) {
  state.matrix = matrix.map((row) => [...row]);
  showControls();
  update({ tune: true });
}

async function showView(real) {
  find("chip").toggleAttribute("hidden", real);
  find("real").hidden = !real;
  find("simple-tab").setAttribute("aria-pressed", String(!real));
  find("real-tab").setAttribute("aria-pressed", String(real));
  if (!real || drawReal) return;
  find("caption").textContent = "Drawing the chip…";
  drawReal = () => {}; // so a second click does not draw it twice
  try {
    const shapes = await ask("draw", {});
    drawReal = createRealView(shapes, {
      svg: find("real-chip"), parts: find("parts"), caption: find("caption"), scale: find("scale"),
    });
    if (lastDrawn) drawReal(lastDrawn);
  } catch (problem) {
    drawReal = null;
    find("caption").textContent = problem.message;
  }
}

// A new chip keeps the old heater settings, so you can see them go wrong.
async function changeChip(flawed) {
  try {
    state.chip = await ask("chip", { flawed });
  } catch (problem) {
    showProblem(problem);
    return;
  }
  const { width, thickness } = state.chip;
  find("chip-note").textContent = flawed
    ? `Its light paths came out ${width.toFixed(1)} nm wide and ${thickness.toFixed(1)} nm thick, not 500 and 220. Each heater also starts at an unknown delay.`
    : "Made exactly to plan.";
  update({ tune: state.program === null });
}

// While one request is running, remember only the newest change.
let busy = false;
let waiting = null;

async function update({ tune = false } = {}) {
  if (busy) {
    waiting = { tune: tune || Boolean(waiting?.tune) };
    return;
  }
  busy = true;
  try {
    if (tune) {
      state.program = await ask("tune", { chip: state.chip, matrix: state.matrix, program: state.program });
      state.phases = [...state.program.phases];
      state.tunedChip = state.chip;
    }
    const { chip, tunedChip, matrix, inputs, program, phases, wavelength } = state;
    showResult(await ask("run", { chip, tunedChip, matrix, inputs, program, phases, wavelength }));
  } catch (problem) {
    showProblem(problem);
  } finally {
    busy = false;
    const next = waiting;
    waiting = null;
    if (next) update(next);
  }
}

async function ask(action, request) {
  const response = await fetch(`/api/${action}`, { method: "POST", body: JSON.stringify(request) })
    .catch(() => { throw new Error("The simulator stopped. Start it again with: uv run photonica play"); });
  const answer = await response.json();
  if (!response.ok) throw new Error(answer.error);
  return answer;
}

function showControls() {
  state.matrix.forEach((row, r) => row.forEach((value, c) => matrixSliders[r][c](value)));
  state.inputs.forEach((value, i) => inputSliders[i](value));
  state.phases?.forEach((phase, i) => heaterSliders[i]((phase / FULL_TURN) * 360));
  colourSlider(state.wavelength * 1000);
}

function showResult({ matrix, answer, correct, light }) {
  showControls();
  matrix.flat().forEach((value, i) => { appliedCells[i].textContent = tidy(value); });
  lastDrawn = { inputs: [...state.inputs], answer, light, phases: [...state.phases] };
  drawChip(lastDrawn);
  drawReal?.(lastDrawn);

  const error = Math.max(...answer.map((value, i) => Math.abs(value - correct[i])));
  const wanted = correct.map(tidy).join(" and ");
  const right = error < 0.005;
  find("verdict").textContent = right
    ? `Correct: ${wanted}`
    : `Off by ${error.toFixed(2)}. The correct answer is ${wanted}.`;
  const heatersMoved = state.phases.some((phase, i) => phase !== state.program.phases[i]);
  find("tune").classList.toggle("suggested", heatersMoved || state.chip !== state.tunedChip);
}

function showProblem(problem) {
  find("verdict").textContent = problem.message;
}

function tidy(value) {
  return (Math.abs(value) < 0.005 ? 0 : value).toFixed(2);
}

function button(parent, name, onClick) {
  const element = parent.appendChild(document.createElement("button"));
  element.type = "button";
  element.textContent = name;
  element.addEventListener("click", onClick);
}

// Adds a labelled slider and returns a function that moves it.
function slider(parent, { name, min, max, step, onInput, format = (value) => value.toFixed(2) }) {
  const label = parent.appendChild(document.createElement("label"));
  label.className = "slider";
  const title = label.appendChild(document.createElement("span"));
  title.textContent = name;
  const output = label.appendChild(document.createElement("output"));
  const input = label.appendChild(document.createElement("input"));
  Object.assign(input, { type: "range", min, max, step });
  input.addEventListener("input", () => {
    output.textContent = format(input.valueAsNumber);
    onInput(input.valueAsNumber);
  });
  return (value) => {
    if (document.activeElement !== input || !input.matches(":active")) input.value = value;
    output.textContent = format(value);
  };
}

showControls();
changeChip(false);
