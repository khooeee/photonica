// The digit reader page: draw a digit, and the simulated chip guesses it.

import { ask, button, slider } from "../../shared/web/controls.js";
import { createDigitBars } from "./digit_bars.js";
import { createDrawingPad } from "./drawing_pad.js";
import { newestOnly } from "./newest_only.js";
import { createReplay } from "./replay.js";
import { createSquares } from "./squares.js";

const DRIFT_PATTERN = [1, -0.8, 0.6, -1, 0.7]; // how much each heater drifts, compared with the others

const find = (id) => document.getElementById(id);
const drawBars = createDigitBars(find("bars"));
const drawSeen = createSquares(find("seen"));

const state = {
  drawing: { strokes: [] },
  picture: [], // the drawing as the AI sees it
  chip: null, // as it was made, or as it was at the last tuning
  tunedChip: null, // the chip that tuning was done on
  drift: 0, // degrees since then
};

const read = newestOnly(async () => {
  try {
    showAnswer(await ask("digits/read", request()));
  } catch (problem) {
    find("guess-note").textContent = problem.message;
  }
});

const replay = createReplay({
  svg: find("chip"),
  buttons: find("replay-buttons"),
  controls: find("replay-controls"),
  sliders: find("replay-sliders"),
  note: find("replay-note"),
  load: () => ask("digits/steps", request()),
  outline: (squares) => drawSeen(state.picture, squares),
});

const pad = createDrawingPad(find("pad"), (drawing) => {
  state.drawing = drawing;
  find("pad-note").textContent = "";
  update();
});

button(find("pad-buttons"), "Clear", () => pad.clear());
button(find("pad-buttons"), "Show me a test digit", async () => {
  try {
    const { picture, label } = await ask("digits/sample", {});
    pad.show(picture);
    find("pad-note").textContent = `Someone wrote this as a ${label}. The AI never saw it in training.`;
  } catch (problem) {
    find("pad-note").textContent = problem.message;
  }
});

const tuneButton = button(find("chip-buttons"), "Tune for me", tune);
button(find("chip-buttons"), "Make a flawed chip", () => changeChip(true));
button(find("chip-buttons"), "Use a perfect chip", () => changeChip(false));

const moveDrift = slider(find("drift"), {
  name: "Heater drift since tuning", min: 0, max: 45, step: 1, format: (value) => `${value}°`,
  onInput: (value) => { state.drift = value; update(); },
});

function update() {
  if (!state.chip) return null;
  replay.reset();
  tuneButton.classList.toggle("suggested", !isTuned());
  return read();
}

// A new chip keeps the old heater settings, so you can see it go wrong.
async function changeChip(flawed) {
  try {
    state.chip = await ask("chip", { flawed });
  } catch (problem) {
    find("chip-note").textContent = problem.message;
    return;
  }
  state.tunedChip ??= state.chip;
  setDrift(0);
  const { width, thickness } = state.chip;
  find("chip-note").textContent = flawed
    ? `Its light paths came out ${width.toFixed(1)} nm wide and ${thickness.toFixed(1)} nm thick, not 500 and 220. Each heater also starts at an unknown delay.`
    : "Made exactly to plan.";
  await update();
}

async function tune() {
  if (!state.chip) return;
  state.chip = driftedChip();
  state.tunedChip = state.chip;
  setDrift(0);
  tuneButton.disabled = true;
  find("score").textContent = "Tuning 592 steps…";
  await update();
  tuneButton.disabled = false;
}

function setDrift(degrees) {
  state.drift = degrees;
  moveDrift(degrees);
}

function driftedChip() {
  const radians = (state.drift / 180) * Math.PI;
  const offsets = state.chip.offsets.map((offset, i) => offset + radians * DRIFT_PATTERN[i]);
  return { ...state.chip, offsets };
}

function isTuned() {
  return JSON.stringify(driftedChip()) === JSON.stringify(state.tunedChip);
}

function request() {
  return { chip: driftedChip(), tunedChip: state.tunedChip, ...state.drawing };
}

function showAnswer({ picture, accuracy, confidence, ordinary }) {
  state.picture = picture;
  drawSeen(picture);
  find("score").textContent = `${(accuracy * 100).toFixed(1)}%`;
  const guess = confidence ? confidence.indexOf(Math.max(...confidence)) : null;
  drawBars(confidence, guess);
  find("guess").textContent = guess ?? "?";
  find("guess-note").textContent = confidence ? compare(guess, confidence[guess], ordinary) : "Draw a digit to start.";
}

function compare(guess, share, ordinary) {
  const sure = `${Math.round(share * 100)}% sure.`;
  return guess === ordinary
    ? `${sure} An ordinary computer says ${ordinary} too.`
    : `${sure} An ordinary computer says ${ordinary}, so the chip's errors changed the guess.`;
}

find("score").textContent = "Tuning 592 steps…";
changeChip(false);
