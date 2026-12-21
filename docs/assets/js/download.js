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
  if (!release.available) {
    $("#image .file").textContent = "Planned";
    $("#checks .file").textContent = "Planned";
    return;
  }
  $("h1").textContent = `Tiger Shell ${release.version}`;
  $("#lead").textContent = `Released ${release.date}. ${release.size}.`;
  $("#files").textContent = "Downloads";
  const details = [link("Package list", release.packages), link("Release notes", release.notes)];
  if (release.signed === false) {
    const parts = `GitHub · ${release.parts} parts`;
    const hosted = release.url && new URL(release.url).hostname === "huggingface.co";
    $("#lead").textContent = `Unsigned preview · ${release.date} · ${release.size}. The checksum detects download errors. It cannot confirm who published the image.`;
    const buttons = [link(parts, release.backup, release.url ? "button quiet" : "button main")];
    if (release.url) {
      buttons.unshift(link("Download the ISO", release.url, "button main"));
      $("#download-help").textContent = `Get the full ISO${hosted ? " from Hugging Face" : ""} or use the split backup on GitHub. Both give you the same file.`;
    }
    $("#actions").replaceChildren(...buttons);
    $("#image .file").replaceChildren(link(release.url ? "Download the ISO" : "Get all parts", release.url || release.backup, "button"));
    $("#checks h3").textContent = "SHA-256 checksums";
    $("#checks p").textContent = "Use the checksums to check each part and the complete ISO.";
    $("#checks .file").replaceChildren(link("ISO", release.checksums), link("Parts", release.partChecksums));
    const heading = document.createElement("h3");
    heading.textContent = "Check the complete ISO";
    const join = document.createElement("p");
    join.textContent = `For the GitHub backup, put all ${release.parts} numbered parts in one folder. Allow ${Math.ceil(2 * release.bytes / 1e9)} GB of free space. Use 7-Zip to extract part .001 or run the join script for your system from the release.`;
    const check = document.createElement("p");
    check.append("Compare the SHA-256 of the complete ISO with the fingerprint above. Stop if they differ. Never write individual parts to the stick. ",
      link("How to check a download", "../manual/security/#check-a-download"));
    const boot = document.createElement("p");
    boot.textContent = "This preview has limited Secure Boot support. Some PCs may refuse to start it.";
    $("#check-image").replaceChildren(heading, join, check, boot);
  } else {
    $("#check-image pre").hidden = false;
    $("#actions").replaceChildren(link("Download the image", release.url, "button main"),
      link("Torrent", release.torrent, "button quiet"));
    $("#image .file").replaceChildren(link("Download the image", release.url));
    $("#checks .file").replaceChildren(link("Checksums", release.checksums), link("Signature", release.signature));
    details.unshift(link("Signing key and fingerprint", "../manual/security/#check-a-download"));
  }
  $("#release-details").replaceChildren(...details);
  $("#release-details").hidden = false;
  $("#write-image").textContent = release.file;
  const hash = $("#fingerprint code");
  hash.textContent = release.sha256;
  $("#fingerprint").append(copyButton(hash, "image fingerprint"));
  $("#fingerprint").hidden = false;
}

function phone(release) {
  $("#apk .mono").textContent = release.size;
  if (release.available !== true) {
    if (release.signed === true) $("#apk .chip").textContent = "Planned";
    return;
  }
  if (typeof release.signed !== "boolean") return;
  const label = release.signed ? "Download the APK" : "Unsigned APK";
  $("#files").textContent = "Downloads";
  $("#apk .file").replaceChildren(link(label, release.url, "button"));
}

// The two release schedules are independent.
const results = await Promise.allSettled([
  getData("release").then(desk), getData("android-release").then(phone)
]);
if (results.some((result) => result.status === "rejected")) {
  $("#unavailable").textContent = "Some release details could not load. Reload the page to try again.";
}
