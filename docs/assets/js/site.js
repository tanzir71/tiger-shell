// Small things every page needs: the phone menu, build-state chips, and the main button.
import { getData, itemsOf, groupState, chip } from "./state.js";

const nav = document.querySelector(".nav");
const menu = nav?.querySelector(".menu");
menu?.addEventListener("click", () => {
  const open = nav.toggleAttribute("data-open");
  menu.setAttribute("aria-expanded", open);
});
nav?.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && nav.hasAttribute("data-open")) {
    nav.removeAttribute("data-open");
    menu.setAttribute("aria-expanded", "false");
    menu.focus();
  }
});
// On small screens the Download button moves into the menu.
const small = matchMedia("(max-width: 860px)");
const place = () => { const li = nav?.querySelector(".only-small"); if (li) li.hidden = !small.matches; };
small.addEventListener("change", place);
place();

// The offline Toolbox indexes one row per catalogue entry, across all jobs.
const count = document.querySelector("[data-tool-count]");
if (count) {
  getData("tools").then(({ tools }) => {
    count.textContent = tools.length;
  }).catch(() => {}); // Keep the checked HTML count when offline.
}

// <span data-feature="xray"></span> becomes a chip, plus "part later" when some of it waits.
const spots = [...document.querySelectorAll("[data-feature]")];
const release = [...document.querySelectorAll("[data-release]")];
if (spots.length) {
  Promise.all([getData("roadmap"), getData("android")]).then((tracks) => {
    for (const spot of spots) {
      const has = (i) => i.feature.includes(spot.dataset.feature);
      const now = tracks.flatMap(itemsOf).filter(has).filter((i) => !/^(M9|A6)-/.test(i.id));
      const later = tracks.flatMap((t) => t.later).some(has);
      spot.classList.add("state");
      spot.replaceChildren(chip(groupState(now)));
      if (later && now.length) {
        const s = document.createElement("small");
        s.textContent = "part later";
        spot.append(s);
      }
    }
  }).catch(() => spots.forEach((s) => s.remove()));
}
// <a data-release href="roadmap/">See the roadmap</a> points at the download once there is one.
if (release.length) {
  getData("release").then((r) => {
    if (!r.available) return;
    for (const a of release) { a.textContent = `Get Tiger Shell ${r.version}`; a.href = new URL("../../download/", import.meta.url); }
  }).catch(() => {});
}
