import { getData } from "./state.js";
import { copyButton } from "./copy.js";

const $ = (id) => document.getElementById(id);
const query = $("query");
const list = $("tools");
const more = $("more");
const firstPage = 8;
const node = (tag, text, cls = "") => {
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = text;
  return el;
};

function catalogue({ tools, jobs, fill, levels, stopWords = [], asks = [] }, examples) {
  const terms = (s) => [...new Set(s.toLowerCase().replaceAll("’", "'").split(/[\s,.!?]+/)
    .filter((w) => w && !stopWords.includes(w)))];
  const byId = new Map(tools.map((tool) => [tool.id, tool]));
  const all = { id: "", title: "Everything" };
  const groups = [all, ...jobs];
  const params = new URLSearchParams(location.search);
  const current = groups.find((j) => j.id === params.get("job")) || all;
  const inGroup = (t, j) => !j.id || t.jobs.includes(j.id);
  const entries = tools.filter((t) => inGroup(t, current)).map((tool) => {
    const name = tool.name.toLowerCase();
    const topics = jobs.filter((j) => inGroup(tool, j)).map((j) => `${j.title} ${j.question}`);
    const text = [name, tool.does, ...topics].join(" ").toLowerCase();
    const start = !!current.id && tool.start === current.id;
    return { tool, name, text, start, level: start ? 0 : tool.plain && tool.level ? tool.level : 4 };
  });
  const links = groups.map((job) => {
    const a = node("a", job.title);
    a.append(" ", node("span", tools.filter((t) => inGroup(t, job)).length, "mono"));
    if (current === job) a.setAttribute("aria-current", "page");
    const li = document.createElement("li");
    li.append(a);
    $("jobs").append(li);
    return { job, a };
  });
  query.value = params.get("q") || "";

  function address(job) {
    const url = new URL(location.pathname, location.origin);
    if (job.id) url.searchParams.set("job", job.id);
    if (query.value.trim()) url.searchParams.set("q", query.value.trim());
    return url;
  }

  function details(tool, code) {
    const panel = node("div", "", "detail");
    if (code && tool.review) {
      const [, purpose, limit, words] = examples[tool.id];
      panel.append(node("h3", "Local review in Tiger Shell"), node("p", purpose));
      const parts = document.createElement("dl");
      for (const [token, explanation] of Object.entries(words)) {
        const pair = document.createElement("div");
        pair.append(node("dt", token), node("dd", explanation));
        parts.append(pair);
      }
      panel.append(parts, node("p", limit));
    }
    const choices = tool.instead.filter((other) => byId.has(other.id));
    if (choices.length) {
      panel.append(node("h3", "Other tools for this job"));
      const dl = document.createElement("dl");
      for (const { id, why } of choices) {
        const pair = document.createElement("div");
        pair.append(node("dt", byId.get(id).name), node("dd", why));
        dl.append(pair);
      }
      panel.append(dl);
    } else {
      const p = node("p", "Browse the same jobs: ");
      for (const j of jobs.filter((j) => inGroup(tool, j))) {
        const link = node("a", j.title, "link");
        const url = address(j);
        url.searchParams.delete("q");
        link.href = url;
        if (p.childElementCount) p.append(" · ");
        p.append(link);
      }
      panel.append(p);
    }
    if (code) panel.append(copyButton(code, `${tool.name} command`));
    const home = tool.home?.startsWith("https://") && URL.canParse(tool.home) ? new URL(tool.home) : null;
    const website = home && !/\.(?:gz|xz|bz2|zip|tar|exe|deb|rpm)$/i.test(home.pathname);
    const site = node("a", website ? `${tool.name} website` : "Kali package page", "link");
    site.href = website ? home.href : `https://pkg.kali.org/pkg/${encodeURIComponent(tool.id)}`;
    panel.append(site);
    return panel;
  }

  function row({ tool, start }) {
    const li = node("li", "", "tool");
    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-expanded", "false");
    const label = document.createElement("span");
    label.append(node("strong", tool.name));
    if (levels[tool.level]) label.append(" ", node("small", levels[tool.level]));
    if (start) label.append(" ", node("small", "Start here", "start"));
    const review = tool.review && examples[tool.id]?.[3]?.[tool.review.topic];
    label.append(node("span", review || tool.does, "description"));
    button.append(label);
    let code, panel;
    if (tool.first && examples[tool.id]?.[0] === tool.first) {
      code = node("code", tool.first.replace(/\{(\w+)\}/g, (_, key) => fill[key]), "mono");
      button.append(code);
    }
    button.addEventListener("click", () => {
      if (!panel) {
        panel = details(tool, code);
        panel.id = `info-${tool.id}`;
        panel.hidden = true;
        button.setAttribute("aria-controls", panel.id);
        li.append(panel);
      }
      panel.hidden = !panel.hidden;
      button.setAttribute("aria-expanded", !panel.hidden);
    });
    li.append(button);
    return li;
  }

  let matches;
  function render() {
    const words = terms(query.value);
    let best = 1;
    let picks = [];
    let task = "";
    for (const question of asks) {
      const count = terms(question.say).filter((w) => words.includes(w)).length;
      if (count > best) {
        best = count;
        picks = question.tools;
        task = question.say;
      }
    }
    const rank = (name) => words.reduce((score, word) =>
      score + (name.startsWith(word) ? 2 : name.includes(word) ? 1 : 0), 0);
    matches = entries.filter((entry) => picks.length ? picks.includes(entry.tool.id)
      : words.every((word) => entry.text.includes(word)));
    // Use the same character order as the offline catalogue, including punctuation.
    matches.sort((a, b) => picks.indexOf(a.tool.id) - picks.indexOf(b.tool.id) ||
      rank(b.name) - rank(a.name) || a.level - b.level ||
      (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    $("title").textContent = task && matches.length ?
      `${matches.length} ${matches.length === 1 ? "tool" : "tools"} to ${task}` : `${current.title}, ${matches.length} ${matches.length === 1 ? "tool" : "tools"}`;
    $("order").textContent = words.length ? "Best matches first" : "Easiest first";
    $("notice").hidden = matches.length > 0;
    $("notice").textContent = "No tools found. Try fewer words or another job.";
    list.replaceChildren(...matches.slice(0, firstPage).map(row));
    more.hidden = matches.length <= firstPage;
    more.textContent = more.hidden ? "" : `Show the other ${matches.length - firstPage}`;
    for (const { job, a } of links) a.href = address(job);
  }

  more.addEventListener("click", () => {
    list.append(...matches.slice(firstPage).map(row));
    more.hidden = true;
    list.children[firstPage].firstElementChild.focus();
  });
  query.addEventListener("input", () => {
    history.replaceState(null, "", address(current));
    render();
  });
  document.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
    if (event.key === "/" && event.target !== query) {
      event.preventDefault();
      query.focus();
    }
    if (event.target === query && event.key === "Enter") {
      const first = list.querySelector(".tool > button");
      first?.focus();
      first?.click();
      return;
    }
    if (!["ArrowDown", "ArrowUp"].includes(event.key)) return;
    if (event.target !== query && event.target !== more && !event.target.matches(".tool > button")) return;
    const buttons = [query, ...list.querySelectorAll(".tool > button")];
    if (!more.hidden) buttons.push(more);
    const next = buttons[buttons.indexOf(event.target) + (event.key === "ArrowDown" ? 1 : -1)];
    if (next) {
      event.preventDefault();
      next.focus();
    }
  });
  render();
  $("basic").hidden = true;
  $("jobs").closest("nav").hidden = false;
  query.closest("label").hidden = false;
}

try {
  catalogue(...await Promise.all([getData("tools"), getData("tool-examples")]));
} catch (error) {
  $("notice").hidden = false;
  $("notice").textContent = "The catalogue could not load. Reload the page to try again.";
  console.error(error);
}
