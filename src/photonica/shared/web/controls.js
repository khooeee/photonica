// Buttons, sliders and requests shared by both pages.

export async function ask(action, request) {
  const response = await fetch(`/api/${action}`, { method: "POST", body: JSON.stringify(request) })
    .catch(() => { throw new Error("The simulator stopped. Start it again with: uv run photonica play"); });
  const answer = await response.json();
  if (!response.ok) throw new Error(answer.error);
  return answer;
}

export function button(parent, name, onClick) {
  const element = parent.appendChild(document.createElement("button"));
  element.type = "button";
  element.textContent = name;
  element.addEventListener("click", onClick);
  return element;
}

// Adds a labelled slider and returns a function that moves it.
export function slider(parent, { name, min, max, step, onInput, format = (value) => value.toFixed(2) }) {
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
