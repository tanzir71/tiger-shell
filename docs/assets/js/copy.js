// Keep the text selectable if the browser doesn't allow clipboard access.
export function copyButton(source, label) {
  const button = document.createElement("button");
  button.className = "button";
  button.type = "button";
  button.textContent = "Copy";
  const name = label === "command" ? `command: ${source.textContent.trim()}` : label;
  button.setAttribute("aria-label", `Copy ${name}`);
  const message = document.createElement("span");
  message.setAttribute("role", "status");
  button.append(message);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(source.textContent);
      button.firstChild.data = "";
      message.textContent = "Copied";
    } catch {
      const selection = window.getSelection();
      selection.selectAllChildren(source);
      button.firstChild.data = "";
      message.textContent = "Press Ctrl+C";
    }
  });
  return button;
}
