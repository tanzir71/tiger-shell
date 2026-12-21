import {getData} from "./state.js";

const target = document.getElementById("release-key");
try {
  const release = await getData("release");
  if (release.available && release.signed === false) {
    target.textContent = `Tiger Shell ${release.version} is an unsigned preview. If you downloaded the numbered parts, join them first. Compare the complete ISO with SHA256SUMS. A checksum alone cannot verify the publisher.`;
    document.getElementById("signed-checks").hidden = true;
  } else if (release.available && /^([0-9A-F]{40}|[0-9A-F]{64})$/.test(release.fingerprint)) {
    const key = document.createElement("a");
    key.className = "link";
    key.href = release.publicKey;
    key.textContent = `Download the Tiger Shell ${release.version} public signing key`;
    const fingerprint = document.createElement("code");
    fingerprint.textContent = release.fingerprint;
    target.replaceChildren(key, " (tiger-shell.asc). Full fingerprint: ", fingerprint);
  }
} catch {
  target.textContent = "The release key could not load. Wait to check the download until you can confirm the full fingerprint.";
}
