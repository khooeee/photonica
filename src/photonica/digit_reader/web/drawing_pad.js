// A square to draw in. Calls onChange with the pen lines, or with a picture that was shown.

import { createSquares } from "./squares.js";
import { add } from "../../shared/web/svg.js";

export function createDrawingPad(svg, onChange) {
  const drawSquares = createSquares(add(svg, "g", { transform: "scale(0.125)" }));
  let strokes = [];
  let lines = [];
  let pen = null; // the finger or mouse that is drawing

  function wipe(picture = []) {
    for (const line of lines) line.remove();
    strokes = [];
    lines = [];
    pen = null;
    drawSquares(picture);
  }

  function addPoint(event) {
    const box = svg.getBoundingClientRect();
    const inside = (value) => Math.min(1, Math.max(0, value));
    strokes.at(-1).push([
      inside((event.clientX - box.left) / box.width),
      inside((event.clientY - box.top) / box.height),
    ]);
    // A repeated first point makes a single tap show up as a dot.
    const points = [strokes.at(-1)[0], ...strokes.at(-1)];
    lines.at(-1).setAttribute("points", points.map((point) => point.join(",")).join(" "));
    onChange({ strokes });
  }

  svg.addEventListener("pointerdown", (event) => {
    if (pen !== null || event.button !== 0) return;
    if (strokes.length === 0) wipe(); // drawing replaces a shown picture
    pen = event.pointerId;
    svg.setPointerCapture(pen);
    strokes.push([]);
    lines.push(add(svg, "polyline", {}));
    addPoint(event);
  });
  svg.addEventListener("pointermove", (event) => {
    if (event.pointerId === pen) addPoint(event);
  });
  for (const end of ["pointerup", "pointercancel"]) {
    svg.addEventListener(end, (event) => {
      if (event.pointerId === pen) pen = null;
    });
  }

  return {
    clear() {
      wipe();
      onChange({ strokes });
    },
    show(picture) {
      wipe(picture);
      onChange({ picture });
    },
  };
}
