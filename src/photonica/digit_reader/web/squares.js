// An 8x8 picture as the AI sees it. The result draws a new picture, with some squares outlined.

import { add } from "../../shared/web/svg.js";

const SIZE = 8;

export function createSquares(parent) {
  const squares = Array.from({ length: SIZE * SIZE }, (_, i) =>
    add(parent, "rect", { x: i % SIZE, y: Math.floor(i / SIZE), width: 1, height: 1, "fill-opacity": 0 }));

  return function draw(picture, outlined = []) {
    squares.forEach((square, i) => {
      square.setAttribute("fill-opacity", picture[i] ?? 0);
      square.classList.toggle("busy", outlined.includes(i));
    });
  };
}
