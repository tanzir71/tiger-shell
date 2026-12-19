// Reads the build state. The files it reads are the ones the builders update on every push.
const base = new URL("../../data/", import.meta.url);
const stamp = Math.floor(Date.now() / 60000); // at most one minute old

export async function getData(name) {
  const r = await fetch(new URL(`${name}.json?v=${stamp}`, base));
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return r.json();
}

export const words = { todo: "Planned", doing: "Building now", done: "Built", tested: "Tested", blocked: "Paused", later: "Later" };
export const isBuilt = (i) => i.status === "done" || i.status === "tested";
export const itemsOf = (d) => d.milestones.flatMap((m) => m.items);

// One word for a group of items, for example everything that belongs to "xray".
export function groupState(items) {
  if (!items.length) return "later";
  if (items.every((i) => i.status === "tested")) return "tested";
  if (items.every(isBuilt)) return "done";
  if (items.some((i) => i.status === "doing") || items.some(isBuilt)) return "doing";
  if (items.every((i) => i.status === "blocked")) return "blocked";
  return "todo";
}

export function chip(state, text = words[state]) {
  const s = document.createElement("span");
  s.className = "chip";
  s.dataset.state = state;
  s.textContent = text;
  return s;
}

const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function day(iso) {
  const d = new Date(iso);
  return isNaN(d) ? "" : `${d.getDate()} ${months[d.getMonth()]}`;
}
export function dayTime(iso, year = false) {
  const d = new Date(iso);
  if (isNaN(d)) return "";
  const p = (n) => String(n).padStart(2, "0");
  return `${day(iso)}${year ? " " + d.getFullYear() : ""}, ${p(d.getHours())}:${p(d.getMinutes())}`;
}
