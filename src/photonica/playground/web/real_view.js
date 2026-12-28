// Shows the real chip drawing, lit by the simulation. All positions are in µm.

import { createCamera } from "./camera.js";
import { add } from "../../shared/web/svg.js";

const WHOLE_CHIP = [-380, -385, 1610, 770];
const PARTS = [
  ["Whole chip", null, "Scroll to zoom, drag to move. The light paths are thickened until you zoom in."],
  ["Fibre coupler", "coupler", "Light from a fibre lands here. The tiny ridges bend it sideways into the chip."],
  ["Splitter", "splitter", "Two paths run so close together that light leaks across. A single beam comes out split in half."],
  ["Heater", "heater", "A metal strip above the light path. Warming it slows the light underneath."],
  ["Light dump", "dump", "Unwanted light ends here. The path narrows to a tip so the light fades out instead of bouncing back."],
];
const FIBRES = [["in1", "Input 1"], ["in2", "Input 2"], ["out1", "Output 1"], ["out2", "Output 2"]];
const SCALE_STEPS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500];
const TEXT_SIZE = 14; // screen pixels at any zoom

export function createRealView(shapes, { svg, parts, caption, scale }) {
  add(svg, "path", { d: shapes.metal, class: "metal" });
  const heaters = shapes.heaters.map(({ path }) => add(svg, "path", { d: path, class: "warm" }));
  const beams = Object.entries(shapes.light).map(([name, d]) => {
    add(svg, "path", { d, class: "silicon" });
    return [name, [add(svg, "path", { d, class: "halo" }), add(svg, "path", { d, class: "lit" })]];
  });

  const labels = shapes.heaters.map(({ box: [left, top, width] }, i) => {
    const text = add(svg, "text", { x: left + width / 2, y: top, dy: "-0.4em", "text-anchor": "middle" });
    text.textContent = `Heater ${i + 1}`;
    return text;
  });
  const values = Object.fromEntries(FIBRES.map(([port]) => {
    const [x, y] = shapes.fibres[port];
    const text = add(svg, "text", { x: x - 45, y, dy: "0.35em", "text-anchor": "end" });
    labels.push(text);
    return [port, text];
  }));

  const flyTo = createCamera(svg, (micronsPerPixel) => {
    for (const text of labels) text.setAttribute("font-size", TEXT_SIZE * micronsPerPixel);
    const length = SCALE_STEPS.find((step) => step / micronsPerPixel >= 60) ?? SCALE_STEPS.at(-1);
    scale.style.width = `${length / micronsPerPixel}px`;
    scale.firstElementChild.textContent = length >= 1 ? `${length} µm` : `${length * 1000} nm`;
  });

  for (const [name, part, text] of PARTS) {
    const button = parts.appendChild(document.createElement("button"));
    button.type = "button";
    button.textContent = name;
    button.addEventListener("click", () => {
      caption.textContent = text;
      flyTo(part ? withMargin(shapes.parts[part]) : WHOLE_CHIP);
    });
  }
  caption.textContent = PARTS[0][2];
  flyTo(WHOLE_CHIP, { instantly: true });

  return function draw({ inputs, answer, light, phases }) {
    const brightness = { ...light, input_1: inputs[0] ** 2, input_2: inputs[1] ** 2, unused: 0 };
    for (const [name, layers] of beams) {
      const strength = Math.sqrt(brightness[name] / 2); // both inputs can meet in one path
      for (const layer of layers) layer.style.opacity = strength;
    }
    heaters.forEach((heater, i) => { heater.style.opacity = 0.3 + 0.6 * (phases[i] / (2 * Math.PI)); });
    const numbers = { in1: inputs[0], in2: inputs[1], out1: answer[0], out2: answer[1] };
    for (const [port, name] of FIBRES) values[port].textContent = `${name}: ${numbers[port].toFixed(2)}`;
  };
}

function withMargin([left, top, width, height]) {
  const margin = 0.15 * Math.max(width, height);
  return [left - margin, top - margin, width + 2 * margin, height + 2 * margin];
}
