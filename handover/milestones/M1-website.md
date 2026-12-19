# M1 The website

Plain HTML in `docs/`. Ready already: `assets/tokens.css`, `assets/site.css`, `assets/js/` (nav, chips, roadmap), fonts, pictures, the roadmap page, and a small front page. Make pages with `python handover/site.py page PATH "Title" "Summary"`, look with `python handover/site.py serve`, and run `python handover/site.py stamp` after touching the nav or footer.

Page-only styles go in `docs/assets/<page>.css`. Nothing is loaded from another website. No framework. Use relative links, because the site lives under `/tiger-shell/`.

### M1-01 Landing page, first half
Files: `docs/index.html`, `docs/assets/landing.css`. Words and layout: `handover/site-copy.md`, from Opening to 04 Shortcut. Picture: `handover/design/site/landing.jpg`, top 8,600 px. Replace the small front page that is there, and keep its `<head>`. The numbers row comes straight after the dark opening, on the page colour.

Done when the first five parts match the picture at 1440, and each chip says Planned.

### M1-02 Landing page, second half
Same files. 05 to 11 in `site-copy.md`. The phone row scrolls sideways inside its own box on narrow screens, with `scroll-snap`. The page itself never scrolls sideways.

### M1-03 Landing page, the rest
How it's built, Side by side, Due diligence, Closing. Make the closing picture: `desk/wallpapers/kalo.jpg` to a 2000 wide WebP in `docs/assets/img/` (Pillow, or any tool on this computer). Put a flat dark layer at 45% over it so the words read clearly. Check that every `data-feature` word is one from the contracts.

### M1-04 Roadmap page
Already works. Compare it with `design/site/roadmap.jpg` and `roadmap-phone.jpg`, and finish what is missing: the contents list marks where you are, links to `#m4` open that milestone, and the words under the bars fit at 1100 wide. Add a line under the title: `The phone app is built at the same time, by a second agent.` Don't change the shape of the data.

### M1-05 Download page
`docs/download/`. Picture: `design/site/download.jpg`. It reads `docs/data/release.json` (the desk) and `docs/data/android-release.json` (the phone app):

- Nothing available: exactly as in the picture. Every row has a chip. No row pretends to be a link
- The phone's `available` is true: that row gets its size and the link **Download the APK**
- The desk's `available` is true: the title becomes `Tiger Shell {version}`, the lead becomes `Released {date}. {size}.`, the first button becomes **Download the image**, with **Torrent** beside it, and the fingerprint is shown with a Copy button

The steps are for Windows, Mac and Linux. Step 2 names Rufus and balenaEtcher, and gives `sudo dd if=tiger-shell.iso of=/dev/sdX bs=4M status=progress conv=fsync` for Linux, with a warning that the wrong letter erases the wrong disk. Say Secure Boot may need to be off, and link to the manual page.

### M1-06 Toolbox page
`docs/toolbox/`, with `docs/assets/js/toolbox.js`. Picture: `design/site/toolbox.jpg`. Data: `docs/data/tools.json`, 396 tools, 62 of them in plain words already.

- Search box looks in name, `does`, job titles and questions. Every word must match somewhere. Best matches first: name starts with it, then name contains it, then the rest. `/` puts the cursor in it. The address keeps the search: `?q=` and `?job=`
- Jobs on the left with counts, as links, so each is a page you can send
- A row: name, level word, **Start here** when `start` is this job, the sentence, the first command on the right with placeholders filled from `fill`
- Press a row to open it in place: what else does the job and how it differs, a Copy button for the command, a link to the tool's own site
- Order: the starting tool, then level 1, 2, 3, then tools without plain words, by name. Show 8, then **Show the other N**
- Works with the keyboard alone: arrows move, Enter opens

### M1-07 Manual and the first pages
`docs/manual/`, data in `docs/data/manual.json`. Pictures: `design/site/manual.jpg` and `article.jpg`. The index lists every page. Pages not written yet show the state of the item they come with, read from the roadmap data, and are not links. Search looks in titles and summaries.

The article layout: chapters on the left, 680 wide text in the middle, contents on the right made from the `<h2>`s by `docs/assets/js/article.js`. Parts: numbered steps, `.command` with Copy, a note box in `--built-soft`, before and next links from `manual.json`.

Write these five now, each 250 to 500 words, and set `written: true`:

- **Make the stick** (`make-the-stick`): what you need, the three steps from the download page, the start-up key by maker (Dell F12, HP F9, Lenovo F12, Acer F12, Asus F8 or Esc, MSI F11), what to do if it doesn't start
- **Only test what you may test** (`permission`): you may test what you own, or what you have written permission for. What written permission should say: who, what, when, how, who to call. Practice sites need nobody's permission. The law differs by country, and this page is not legal advice
- **Security** (`security`): how to check a download, how to report a problem privately (GitHub's private vulnerability reporting, turn it on with `gh api -X PUT repos/tanzir71/tiger-shell/private-vulnerability-reporting`), what the desk stores and where, what it never sends
- **Trademark notes** (`trademarks`): Kali Linux belongs to OffSec. KDE, Plasma, Wireshark, Burp Suite and the rest belong to their owners. This project is not affiliated with any of them. The tiger and the name Tiger Shell are used for this project only. No logo of another project appears on this site
- **How this is built** (`how-it-is-built`): AI coding agents build it from a public plan, one item at a time, straight onto the main branch. The owner designs and decides. Nothing is called tested until it has been. Link to the roadmap, `AGENTS.md` and the log

### M1-08 Every page on a phone
Pictures: `design/site/landing-phone.jpg`, `roadmap-phone.jpg`. Widths to look at: 360, 390, 768, 1024. On the landing page below 760, desk pictures become a 346 by 330 crop of the part being described: use `<picture>` with a crop made once from the full picture, saved as `<name>@crop.webp`. The manual's left list becomes a `<details>` at the top. Tables become stacked rows. Tap targets at least 40 high.

### M1-09 Finishing touches
- `docs/assets/brand/share.png`, 1200 by 630: the dark colour, the tiger at 96, the title in Geist, the `1.1-desk` picture rising from the bottom edge. Make it by opening a small HTML file in a headless browser, or with Pillow
- `docs/404.html`, with absolute paths, one sentence, and links home, to the roadmap and the manual
- `docs/sitemap.xml` and `docs/robots.txt`
- `README.md`: one picture, what it is in three sentences, its state, how to follow along, how to build, the licence. Keep the line that says which agent rules apply
- Every page has its own title, summary and one `<h1>`
