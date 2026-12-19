import { getData, itemsOf, chip } from "./state.js";
import { copyButton } from "./copy.js";

const article = document.querySelector("article");
const slug = article.id;
const link = (text, href) => {
  const a = document.createElement("a");
  a.textContent = text;
  a.href = href;
  return a;
};
const label = (text) => {
  const p = document.createElement("p");
  p.className = "kicker";
  p.textContent = text;
  return p;
};
const navigation = (title) => {
  const nav = document.createElement("nav");
  nav.setAttribute("aria-label", title);
  return nav;
};

const contents = navigation("On this page");
contents.className = "outline";
contents.append(label("On this page"));
for (const heading of article.querySelectorAll("h2")) {
  heading.id ||= heading.textContent.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/-$/, "");
  contents.append(link(heading.textContent, `#${heading.id}`));
}
contents.append(link("Edit this page", `https://github.com/tanzir71/tiger-shell/edit/main/docs/manual/${slug}/index.html`));
article.after(contents);

for (const command of article.querySelectorAll(".command")) {
  const box = document.createElement("div");
  box.className = "snippet";
  command.replaceWith(box);
  box.append(command, copyButton(command, "command"));
}

try {
  const { chapters } = await getData("manual");
  const side = document.createElement("details");
  side.className = "chapters-nav";
  const summary = document.createElement("summary");
  summary.textContent = "Manual chapters";
  const nav = navigation("Manual chapters");
  side.append(summary, nav);
  const narrow = matchMedia("(max-width: 960px)");
  const arrange = () => { side.open = !narrow.matches; };
  arrange();
  narrow.addEventListener("change", arrange);
  const pages = [];
  for (const chapter of chapters) {
    const written = chapter.pages.filter((page) => page.written);
    const title = link(chapter.title, `../#${chapter.id}`);
    title.className = "kicker";
    nav.append(title);
    for (const page of written) {
      const a = link(page.title, `../${page.slug}/`);
      if (page.slug === slug) {
        a.setAttribute("aria-current", "page");
        article.prepend(label(chapter.title));
      }
      nav.append(a);
      pages.push(page);
    }
  }
  article.before(side);
  const index = pages.findIndex((page) => page.slug === slug);
  const adjacent = navigation("More pages");
  adjacent.className = "adjacent";
  for (const [direction, page] of [["Before", pages[index - 1]], ["Next", pages[index + 1]]]) {
    if (!page) continue;
    const a = link(page.title, `../${page.slug}/`);
    a.prepend(label(direction));
    adjacent.append(a);
  }
  article.append(adjacent);
  const item = itemsOf(await getData("roadmap")).find((i) => i.id === pages[index]?.item);
  if (item) {
    const info = document.createElement("p");
    info.className = "article-state";
    info.append(chip(item.status), item.status === "tested" ? "Checked on hardware." : "In development. Hardware checks come later.");
    article.querySelector(".lead").after(info);
  }
} catch {
  // The article and its own contents remain readable without the index.
  article.before(link("All chapters", "../"));
}
if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
