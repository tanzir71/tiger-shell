// Classic script for file:// readers. Everything needed for navigation is already in the HTML.
const query = document.getElementById("query");
if (query) {
  const sections = Array.from(document.querySelectorAll(".card"), section => {
    const chapter = section.querySelector("h2").textContent + " " + section.querySelector("p").textContent;
    const rows = Array.from(section.querySelectorAll("li"), item => ({
      item, text: `${chapter} ${item.textContent} ${item.dataset.search}`.toLowerCase()
    }));
    return {section, rows};
  });
  const filter = () => {
    const words = query.value.toLowerCase().trim().split(/\s+/);
    for (const {section, rows} of sections) {
      for (const {item, text} of rows) item.hidden = !words.every(word => text.includes(word));
      section.hidden = rows.every(row => row.item.hidden);
    }
    document.getElementById("message").textContent = sections.every(s => s.section.hidden)
      ? "No pages found. Try fewer words." : "";
  };
  query.addEventListener("input", filter);
  window.addEventListener("pageshow", filter);
  document.addEventListener("keydown", event => {
    if (event.key === "/" && event.target !== query && !event.altKey && !event.ctrlKey && !event.metaKey) {
      event.preventDefault();
      query.focus();
    }
  });
} else {
  const side = document.querySelector(".chapters-nav");
  const narrow = matchMedia("(max-width: 960px)");
  const arrange = () => { side.open = !narrow.matches; };
  arrange();
  narrow.addEventListener("change", arrange);
  for (const command of document.querySelectorAll(".command")) {
    const box = document.createElement("div");
    box.className = "snippet";
    command.replaceWith(box);
    box.append(command, copyButton(command, "command"));
  }
}
