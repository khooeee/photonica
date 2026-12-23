// Draws the chip and lights up each stretch of waveguide.
// This is a simplified picture: the real chip loops the outputs back to the left.

const SVG = "http://www.w3.org/2000/svg";

// Where each block's arms start, and how far its arms sit from its centre line.
const BLOCKS = { mix_in: [190, 200], gain_top: [480, 100], gain_bottom: [480, 300], mix_out: [790, 200] };

const ROUTES = {
  input_1: "M40,110 H110 q10,0 10,10 V185 q0,10 10,10 H190",
  input_2: "M40,290 H110 q10,0 10,-10 V215 q0,-10 10,-10 H190",
  "mix_in.upper_out": "M350,195 H400 q10,0 10,-10 V115 q0,-10 10,-10 H480",
  "mix_in.lower_out": "M350,205 H400 q10,0 10,10 V285 q0,10 10,10 H480",
  "gain_top.upper_out": "M640,95 H710 q10,0 10,10 V185 q0,10 10,10 H790",
  "gain_top.lower_out": "M640,105 H690",
  "gain_bottom.upper_out": "M640,295 H690",
  "gain_bottom.lower_out": "M640,305 H710 q10,0 10,-10 V215 q0,-10 10,-10 H790",
  "mix_out.upper_out": "M950,195 H1000 q10,0 10,-10 V120 q0,-10 10,-10 H1100",
  "mix_out.lower_out": "M950,205 H1000 q10,0 10,10 V280 q0,10 10,10 H1100",
};

// Heater number, block, and whether it sits on the upper arm.
const HEATERS = [["mix_in", true], ["gain_top", true], ["gain_bottom", true], ["gain_bottom", false], ["mix_out", true]];

const NAMES = [
  [270, 205, "Mix"], [560, 105, "Scale path 1"], [560, 305, "Scale path 2"], [870, 205, "Mix again"],
];

export function createChipView(svg) {
  const routes = { ...ROUTES };
  for (const [name, [x, y]] of Object.entries(BLOCKS)) {
    routes[`${name}.upper_arm`] = armPath(x, y, -1);
    routes[`${name}.lower_arm`] = armPath(x, y, 1);
  }

  for (const d of Object.values(routes)) add(svg, "path", { d, class: "guide" });
  for (const y of [105, 295]) add(svg, "circle", { cx: 693, cy: y, r: 6, class: "dump" });

  const beams = {};
  for (const [name, d] of Object.entries(routes)) {
    beams[name] = [add(svg, "path", { d, class: "beam" }), add(svg, "path", { d, class: "flow" })];
  }

  const heaters = HEATERS.map(([block, upper], index) => {
    const [x, y] = BLOCKS[block];
    const armY = upper ? y - 45 : y + 45;
    label(svg, x + 80, upper ? armY - 12 : armY + 24, index + 1, "middle");
    return add(svg, "line", { x1: x + 35, x2: x + 125, y1: armY, y2: armY, class: "heater" });
  });

  for (const [x, y, text] of NAMES) label(svg, x, y, text, "middle", "name");
  [110, 290].forEach((y, i) => {
    label(svg, 28, y - 16, `Input ${i + 1}`, "end", "name");
    label(svg, 1112, y - 16, `Output ${i + 1}`, "start", "name");
  });
  const inputs = [110, 290].map((y) => label(svg, 28, y + 6, "", "end"));
  const outputs = [110, 290].map((y) => label(svg, 1112, y + 6, "", "start"));

  return function draw({ inputs: sent, answer, light, phases }) {
    const brightness = { ...light, input_1: sent[0] ** 2, input_2: sent[1] ** 2 };
    for (const [name, parts] of Object.entries(beams)) {
      const strength = Math.sqrt(brightness[name] / 2); // both inputs can meet in one path
      for (const part of parts) part.style.opacity = strength;
    }
    heaters.forEach((heater, i) => { heater.style.opacity = 0.3 + 0.7 * (phases[i] / (2 * Math.PI)); });
    inputs.forEach((text, i) => { text.textContent = sent[i].toFixed(2); });
    outputs.forEach((text, i) => { text.textContent = answer[i].toFixed(2); });
  };
}

function armPath(x, y, side) {
  const bend = 10 * side;
  return `M${x},${y + 5 * side} h10 q10,0 10,${bend} v${20 * side} q0,${bend} 10,${bend} h100 `
    + `q10,0 10,${-bend} v${-20 * side} q0,${-bend} 10,${-bend} h10`;
}

function label(svg, x, y, text, anchor, className = "") {
  const element = add(svg, "text", { x, y, "text-anchor": anchor, class: className });
  element.textContent = text;
  return element;
}

function add(svg, tag, attributes) {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  svg.append(element);
  return element;
}
