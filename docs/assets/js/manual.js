import { getData, itemsOf, chip } from "./state.js";

const query = document.getElementById("query");
const message = document.getElementById("message");
const cards = document.getElementById("chapters");
const node = (tag, text) => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};

try {
  const [manual, roadmap] = await Promise.all([getData("manual"), getData("roadmap")]);
  const states = new Map(itemsOf(roadmap).map((item) => [item.id, item.status]));
  const chapters = manual.chapters.map((chapter) => {
    const section = document.createElement("section");
    section.className = "card";
    section.id = chapter.id;
    const list = document.createElement("ul");
    section.append(node("h2", chapter.title), node("p", chapter.summary), list);
    const pages = chapter.pages.map((page) => {
      const li = document.createElement("li");
      const title = node(page.written ? "a" : "span", page.title);
      title.title = page.summary;
      li.append(title);
      if (page.written) {
        title.className = "link";
        title.href = `${page.slug}/`;
      } else {
        li.append(chip(states.get(page.item) || "todo"));
      }
      list.append(li);
      return { li, text: `${chapter.title} ${chapter.summary} ${page.title} ${page.summary}`.toLowerCase() };
    });
    return { section, pages };
  });
  cards.replaceChildren(...chapters.map(({ section }) => section));
  query.closest("label").hidden = false;

  function filter() {
    const words = query.value.trim().toLowerCase().split(/\s+/);
    let found = 0;
    for (const { section, pages } of chapters) {
      for (const { li, text } of pages) {
        li.hidden = !words.every((word) => text.includes(word));
        if (!li.hidden) found++;
      }
      section.hidden = pages.every(({ li }) => li.hidden);
    }
    message.textContent = !found ? "No pages found. Try fewer words." :
      query.value.trim() ? `${found} ${found === 1 ? "page" : "pages"} found.` : "";
  }
  filter();
  query.addEventListener("input", filter);
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && e.target !== query && !e.altKey && !e.ctrlKey && !e.metaKey) {
      e.preventDefault();
      query.focus();
    }
  });
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
} catch {
  message.textContent = "Search could not load. Choose a chapter below.";
}
