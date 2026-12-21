import { getData } from "./state.js";
import { copyButton } from "./copy.js";

const $ = (selector) => document.querySelector(selector);
function link(text, href, style = "link") {
  const a = document.createElement("a");
  a.textContent = text;
  a.href = href;
  a.className = style;
  return a;
}

function desk(release) {
  $("#image .mono").textContent = release.size;
  if (!release.available) return;
  $("h1").textContent = `Tiger Shell ${release.version}`;
  $("#lead").textContent = `Released ${release.date}. ${release.size}.`;
  $("#files").textContent = "Downloads";
  $("#actions").replaceChildren(link("Download the image", release.url, "button main"),
    link("Torrent", release.torrent, "button quiet"));
  $("#image .file").replaceChildren(link("Download the image", release.url));
  $("#checks .file").replaceChildren(link("Checksums", release.checksums), link("Signature", release.signature));
  $("#release-details").replaceChildren(link("Signing key and fingerprint", "../manual/security/#check-a-download"),
    link("Package list", release.packages), link("Release notes", release.notes));
  $("#release-details").hidden = false;
  $("#write-image").textContent = release.file;
  const hash = $("#fingerprint code");
  hash.textContent = release.sha256;
  $("#fingerprint").append(copyButton(hash, "image fingerprint"));
  $("#fingerprint").hidden = false;
}

function phone(release) {
  $("#apk .mono").textContent = release.size;
  if (release.signed !== true) return;
  if (!release.available) {
    $("#apk .chip").textContent = "Planned";
    return;
  }
  $("#files").textContent = "Downloads";
  $("#apk .file").replaceChildren(link("Download the APK", release.url));
}

// The two release schedules are independent.
const results = await Promise.allSettled([
  getData("release").then(desk), getData("android-release").then(phone)
]);
if (results.some((result) => result.status === "rejected")) {
  $("#unavailable").textContent = "Some release details could not load. Reload the page to try again.";
}
