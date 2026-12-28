import { add } from "../../shared/web/svg.js";

// Draw three periods. CSS moves the visible two by one full period per cycle,
// keeping every trace in sync even when the user changes a number mid-cycle.
export function wave(svg, amplitude, delay = 0) {
  svg.setAttribute("viewBox", "0 -2.2 200 4.4");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.classList.toggle("flat", amplitude === 0);
  const path = svg.firstElementChild ?? add(svg, "path", {});
  const points = [];
  for (let x = 0; x <= 300; x += 2) {
    const y = -amplitude * Math.sin(2 * Math.PI * (x / 100 + delay / 360));
    points.push(x + "," + y.toFixed(4));
  }
  path.setAttribute("d", "M" + points.join(" "));
}
