// Pan and zoom for a drawing measured in µm: scroll, pinch, drag or double-click.

const CLOSEST = 3; // µm across the screen
const FARTHEST = 2400;

export function createCamera(svg, onMove) {
  // The middle of the view and its width. The height follows from the element's shape.
  let view = { x: 0, y: 0, width: FARTHEST };
  let flight = 0;

  const shape = () => (svg.clientHeight || 1) / (svg.clientWidth || 2);

  function look(next) {
    view = { ...next, width: Math.min(FARTHEST, Math.max(CLOSEST, next.width)) };
    const height = view.width * shape();
    svg.setAttribute("viewBox", `${view.x - view.width / 2} ${view.y - height / 2} ${view.width} ${height}`);
    onMove(view.width / (svg.clientWidth || 1));
  }

  // Zoom while keeping the spot under the pointer still.
  function zoomAt(event, factor) {
    cancelAnimationFrame(flight);
    const box = svg.getBoundingClientRect();
    const width = Math.min(FARTHEST, Math.max(CLOSEST, view.width * factor));
    const shift = (view.width - width) / box.width;
    look({
      x: view.x + (event.clientX - box.left - box.width / 2) * shift,
      y: view.y + (event.clientY - box.top - box.height / 2) * shift,
      width,
    });
  }

  svg.addEventListener("wheel", (event) => {
    event.preventDefault();
    const speed = event.ctrlKey ? 0.01 : 0.002; // a trackpad pinch arrives as ctrl + scroll
    const lines = event.deltaMode === 1 ? 16 : 1;
    zoomAt(event, Math.exp(Math.max(-300, Math.min(300, event.deltaY * lines)) * speed));
  }, { passive: false });
  svg.addEventListener("dblclick", (event) => zoomAt(event, 0.4));

  svg.addEventListener("pointerdown", (event) => {
    cancelAnimationFrame(flight);
    svg.setPointerCapture(event.pointerId);
  });
  svg.addEventListener("pointermove", (event) => {
    if (!svg.hasPointerCapture(event.pointerId)) return;
    const size = view.width / svg.clientWidth;
    look({ ...view, x: view.x - event.movementX * size, y: view.y - event.movementY * size });
  });

  new ResizeObserver(() => look(view)).observe(svg);

  // Glide to a box given as left, top, width and height.
  return function flyTo([left, top, width, height], { instantly = false } = {}) {
    cancelAnimationFrame(flight);
    const from = view;
    const to = { x: left + width / 2, y: top + height / 2, width: Math.max(width, height / shape()) };
    if (instantly || matchMedia("(prefers-reduced-motion: reduce)").matches) {
      look(to);
      return;
    }
    const start = performance.now();
    const step = (now) => {
      const time = Math.min(1, Math.max(0, now - start) / 900);
      const eased = time * time * (3 - 2 * time);
      const across = from.width * (to.width / from.width) ** eased;
      const same = Math.abs(from.width - to.width) < 0.01 * to.width;
      const remaining = same ? 1 - eased : (across - to.width) / (from.width - to.width);
      look({ x: to.x + (from.x - to.x) * remaining, y: to.y + (from.y - to.y) * remaining, width: across });
      if (time < 1) flight = requestAnimationFrame(step);
    };
    flight = requestAnimationFrame(step);
  };
}
