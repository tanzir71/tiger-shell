# Tiger Shell

Tiger Shell is a Kali Linux desktop you carry on a USB stick. Menus explain their commands, and Toolbox sorts tools by the job you want to do. A paired Android phone can serve as a trackpad, keyboard and microphone.

**In development.** Nothing to download yet. [See what is built so far](https://tanzir71.github.io/tiger-shell/roadmap/), or read [ROADMAP.md](ROADMAP.md).

![The desk, in the Monsoon theme](docs/assets/img/desk/1.1-desk@1000.webp)

## Follow the work

The owner designs the desk. AI coding agents work from a public plan and push one item at a time to `main`. Follow [Latest pushes](https://tanzir71.github.io/tiger-shell/roadmap/#latest) or browse the [manual](https://tanzir71.github.io/tiger-shell/manual/). Treat everything here as untested until the roadmap says Tested.

- Agents start at [AGENTS.md](AGENTS.md). The phone app has its own start: [handover/android/START.md](handover/android/START.md)
- Decisions, contracts, design and briefs are in [handover/](handover/)
- The state of every item is one file, [docs/data/roadmap.json](docs/data/roadmap.json), which the website reads too

## Build and preview

The website is plain HTML. With Git and Python 3.13 or newer, run:

```sh
git clone https://github.com/tanzir71/tiger-shell.git
cd tiger-shell
python handover/site.py serve
```

Open [localhost:4173](http://localhost:4173/). Pages are served directly from `docs/`.

The bootable image is still in development. The [image brief](handover/milestones/M8-stick.md) describes how the packages and Kali live image fit together. Building the image will need Linux, a container engine and about 120 GB free. Check [the roadmap](https://tanzir71.github.io/tiger-shell/roadmap/#m8) for the build scripts and release status.

## Licence

GPL-3.0-or-later. The phone app starts from KDE Connect's code. Icons in `desk/icons/ui` are from Phosphor (MIT). Geist and Noto Sans Bengali are under the SIL Open Font License.

Based on Kali Linux. Not affiliated with or endorsed by OffSec. Kali Linux is a trademark of OffSec. Other names belong to their owners.
