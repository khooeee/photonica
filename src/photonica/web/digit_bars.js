// One bar per digit, showing how sure the chip is. The result draws new values.

export function createDigitBars(parent) {
  const bars = Array.from({ length: 10 }, (_, digit) => {
    const row = parent.appendChild(document.createElement("div"));
    row.className = "bar";
    row.appendChild(document.createElement("b")).textContent = digit;
    const bar = row.appendChild(document.createElement("span")).appendChild(document.createElement("i"));
    return { row, bar, share: row.appendChild(document.createElement("output")) };
  });

  return function draw(confidence, guess) {
    bars.forEach(({ row, bar, share }, digit) => {
      const percent = confidence ? confidence[digit] * 100 : 0;
      bar.style.width = `${percent}%`;
      share.textContent = confidence ? `${Math.round(percent)}%` : "";
      row.classList.toggle("top", digit === guess);
    });
  };
}
