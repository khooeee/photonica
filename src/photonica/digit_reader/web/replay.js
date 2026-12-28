// Plays back every 2x2 multiplication the chip did to read one digit.

import { createChipView } from "../../shared/web/chip_view.js";
import { button, slider } from "../../shared/web/controls.js";

// `load` fetches the steps. `outline` marks the squares a step is working on.
export function createReplay({ svg, buttons, controls, sliders, note, load, outline }) {
  const drawChip = createChipView(svg);
  const intro = note.textContent;
  let steps = []; // the steps with light in them
  let total = 0;
  let current = 0;
  let speed = 6; // steps a second
  let timer = null;
  let moveSlider = null;
  let loading = null; // identifies the newest load, so an older one can be ignored

  const play = button(buttons, "Watch", () => {
    if (timer) pause();
    else if (steps.length) start();
    else open();
  });

  async function open() {
    const mine = {};
    loading = mine;
    play.disabled = true;
    note.textContent = "Collecting the steps…";
    try {
      const all = await load();
      if (loading !== mine) return;
      total = all.length;
      steps = all.map((step, i) => ({ ...step, number: i + 1 })).filter((step) => step.inputs.some(Boolean));
    } catch (problem) {
      if (loading === mine) note.textContent = problem.message;
      return;
    } finally {
      if (loading === mine) play.disabled = false;
    }
    if (steps.length === 0) {
      note.textContent = "Draw a digit first.";
      return;
    }
    addSliders();
    controls.hidden = false;
    show(0);
    start();
  }

  function addSliders() {
    sliders.replaceChildren();
    moveSlider = slider(sliders, {
      name: "Step", min: 1, max: steps.length, step: 1,
      format: (value) => `${value} of ${steps.length}`,
      onInput: (value) => { pause(); show(value - 1); },
    });
    slider(sliders, {
      name: "Speed", min: 1, max: 60, step: 1, format: (value) => `${value} steps a second`,
      onInput: (value) => { speed = value; },
    })(speed);
  }

  function start() {
    if (current === steps.length - 1) show(0);
    play.textContent = "Pause";
    const next = () => {
      show(current + 1);
      if (current < steps.length - 1) timer = setTimeout(next, 1000 / speed);
      else pause();
    };
    timer = setTimeout(next, 1000 / speed);
  }

  function pause() {
    clearTimeout(timer);
    timer = null;
    play.textContent = "Watch";
  }

  function show(index) {
    current = index;
    const step = steps[index];
    drawChip(step);
    moveSlider(index + 1);
    outline(step.round === 1 ? [step.column, step.column + 1] : []);
    note.textContent = `${describe(step)} ${total - steps.length} of the ${total} steps are skipped, because they have no light.`;
  }

  return {
    // The steps no longer match what is on the page.
    reset() {
      loading = null;
      pause();
      steps = [];
      controls.hidden = true;
      play.disabled = false;
      note.textContent = intro;
      outline([]);
    },
  };
}

function describe({ round, row, column }) {
  const pair = (first) => `${first} and ${first + 1}`;
  return round === 1
    ? `Round 1: adding squares ${pair(column + 1)} to clues ${pair(row + 1)}.`
    : `Round 2: adding clues ${pair(column + 1)} to the scores for digits ${pair(row)}.`;
}
