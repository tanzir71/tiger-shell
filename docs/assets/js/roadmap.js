// Draws the roadmap page from docs/data/roadmap.json and docs/data/android.json.
import { getData, itemsOf, isBuilt, chip, day, dayTime } from "./state.js";

const el = (tag, cls, ...kids) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  n.append(...kids.filter((k) => k !== null && k !== undefined && k !== ""));
  return n;
};
const $ = (id) => document.getElementById(id);
const count = (items) => items.filter(isBuilt).length;

function now(tracks) {
  const doing = tracks.flatMap(itemsOf).find((i) => i.status === "doing");
  const last = tracks.flatMap((t) => t.log).map((l) => l.at).sort().at(-1);
  const row = (a, b) => el("div", "", el("dt", "", a), el("dd", "", b));
  $("now").replaceChildren(
    ...tracks.map((t) => row(t.title, `${count(itemsOf(t))} of ${itemsOf(t).length} built`)),
    row("Working on", doing ? doing.title : "Nothing right now"),
    row("Last push", last ? dayTime(last, true) : "Not yet"));
}

function progress(t) {
  const all = itemsOf(t);
  const bar = el("div", "segments");
  for (const m of t.milestones) {
    const i = el("i");
    i.style.setProperty("--built", `${(100 * count(m.items)) / m.items.length}%`);
    const label = el("span", "", m.id === "M7" ? "Phone link" : m.title);
    label.title = m.title;
    bar.append(el("div", "", i, label));
  }
  const s = el("section", "", el("header", "", el("h2", "", t.title), el("span", "mono", `${count(all)} of ${all.length}`)), bar);
  s.setAttribute("aria-label", `${t.title}, ${count(all)} of ${all.length} built`);
  return s;
}

function itemRow(i) {
  const words = el("div", "", el("strong", "", i.title), el("p", "", i.summary));
  words.firstChild.style.fontWeight = 400;
  if (i.status === "blocked" && i.note) words.append(el("p", "note", `Paused: ${i.note}`));
  const when = isBuilt(i) ? i.finished : i.status === "doing" ? i.started : "";
  const t = el("time", "", day(when));
  if (when) t.dateTime = when;
  return el("li", "row", words, el("span", "state", when ? t : null, chip(i.status)));
}

const expand = new Map();
// Open the milestone being worked on, or the next one. Direct links open their destination too.
function milestone(m, n, all) {
  const built = count(m.items);
  const next = all.findIndex((x) => count(x.items) < x.items.length) === n;
  const active = next || m.items.some((i) => i.status === "doing" || i.status === "blocked");
  const s = el("section", "mile", el("header", "", el("div", "", el("h3", "", m.title), el("p", "", m.summary)), el("span", "mono", `${built} of ${m.items.length} built`)));
  s.id = m.id.toLowerCase();
  const rows = el("ul", "rows", ...m.items.map(itemRow));
  const more = el("button", "more");
  more.type = "button";
  rows.id = `${s.id}-items`;
  more.setAttribute("aria-controls", rows.id);
  const set = (open) => {
    rows.hidden = !open;
    more.textContent = open ? "Show fewer" : `Show the ${m.items.length} items`;
    more.setAttribute("aria-label", `${more.textContent}: ${m.title}`);
    more.setAttribute("aria-expanded", open);
  };
  expand.set(s.id, () => set(true));
  more.addEventListener("click", () => set(rows.hidden));
  set(active || location.hash === `#${s.id}`);
  s.append(rows, more);
  return s;
}

function contents(tracks) {
  const link = (t, id) => { const a = el("a", "", t); a.href = `#${id}`; return a; };
  $("contents").replaceChildren(el("span", "kicker", "On this page"),
    ...tracks[0].milestones.map((m) => link(m.title, m.id.toLowerCase())),
    link(tracks[1].title, "phone-app"), link("Later", "later"), link("Latest pushes", "latest"));
  const entries = [...$("contents").querySelectorAll("a")].map((a) => {
    const id = a.hash.slice(1);
    // A second click on the same fragment doesn't fire hashchange.
    a.addEventListener("click", (event) => {
      if (!event.ctrlKey && !event.metaKey && !event.shiftKey) expand.get(id)?.();
    });
    return { a, target: $(id) };
  });
  let current;
  function mark() {
    const atEnd = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
    const nearTop = entries.filter(({ target }) => target.getBoundingClientRect().top <= 64);
    const next = (atEnd ? entries.at(-1) : nearTop.at(-1) || entries[0]).a;
    if (next === current) return;
    current?.removeAttribute("aria-current");
    current = next;
    current.setAttribute("aria-current", "location");
  }
  window.addEventListener("scroll", mark, { passive: true });
  new ResizeObserver(mark).observe(document.body);
  function follow() {
    const id = location.hash.slice(1);
    expand.get(id)?.();
    // The browser can resolve :target before the roadmap data arrives.
    for (const card of document.querySelectorAll("#later article")) {
      card.classList.toggle("linked", card.id === id);
    }
    if (id) $(id)?.scrollIntoView({ behavior: "instant" });
    mark();
  }
  window.addEventListener("hashchange", follow);
  follow();
}

try {
  const tracks = await Promise.all([getData("roadmap"), getData("android")]);
  now(tracks);
  $("progress").replaceChildren(...tracks.map(progress));
  $("miles").replaceChildren(...tracks[0].milestones.map(milestone));
  $("phone-miles").replaceChildren(...tracks[1].milestones.map(milestone));
  $("later-cards").replaceChildren(...tracks.flatMap((t) => t.later).map((l) => {
    const card = el("article", "card", el("h3", "", l.title), el("p", "", l.why));
    card.id = l.id;
    return card;
  }));
  const log = tracks.flatMap((t) => t.log.map((l) => ({ ...l, repo: t.repo }))).sort((a, b) => b.at.localeCompare(a.at)).slice(0, 12);
  // Progress notes are written for the next builder, so visitors see the item's name instead.
  const titles = new Map(tracks.flatMap(itemsOf).map((i) => [i.id, i.title]));
  const said = (l) => l.state === "doing" ? `Working on: ${titles.get(l.id)}` : l.state === "blocked" ? `Paused: ${titles.get(l.id)}` : l.text;
  $("log").replaceChildren(...log.map((l) => {
    const a = el("a", "", l.id);
    a.href = `https://github.com/${l.repo}/search?q=${encodeURIComponent(l.id)}&type=commits`;
    const t = el("time", "", dayTime(l.at)); t.dateTime = l.at;
    return el("li", "row", t, el("span", "", said(l)), a);
  }));
  $("no-log").hidden = log.length > 0;
  contents(tracks);
} catch (e) {
  $("failed").hidden = false;
}
