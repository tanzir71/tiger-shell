# Memory and battery (M9-06)

The brief: the service under 60 MB, the window host under 150 MB, nothing busy while the desk is idle; then
a day on a 4 GB laptop and the start-up time from the start menu to the desk on a USB 2 and a USB 3 stick.
The first three are measured here in a disposable session. The last two need the hardware.

## How to run

From `tiger-shell`, with Docker:

```
docker run --rm --network none --shm-size=1g -v "${PWD}/desk:/src/desk:ro" -v "${PWD}/docs:/src/docs:ro" \
  -v "${PWD}/tests:/src/tests:ro" -v "${PWD}/tests/session-qa.sh:/session.sh:ro" \
  -v "${PWD}/tests/desk-shots.sh:/panel.sh:ro" -v "${PWD}/tests/memory-qa.sh:/integration.sh:ro" \
  tiger-qa:apps bash /panel.sh
```

`tests/memory-qa.sh` waits 20 seconds after the desk starts, measures, opens and closes every desk window and
runs a launcher search, measures again, then counts the CPU time of every process over two quiet minutes.

PSS shares each library's pages among the processes that use it, so it is the fair cost of one process. RSS
counts every shared page in full, Qt included, so it overstates what closing the process would give back.

## Results, 20 December 2026

| When | Service PSS | Service RSS | Window host PSS | Window host RSS |
|---|---|---|---|---|
| 20 s after start | 42.4 MB | 58.6 MB | 77.6 MB | 132.5 MB |
| After every window and a search | 42.7 MB | 59.2 MB | 110.5 MB | 176.8 MB |
| After two idle minutes | 42.7 MB | 59.2 MB | 110.9 MB | 177.0 MB |
| Brief's limit | under 60 MB | | under 150 MB | |

CPU over 120 idle seconds, as a share of one core: Plasma's shell 0.45%, the service 0.17%, the portal
0.05%; the window host used too little to be listed. The service runs 19 threads, the window host 6.

So the service and the window host are within the brief by PSS, and nothing stays busy. By RSS the window host
passes 150 MB once every window has been opened: `desk/ui/main.qml` creates every window at start, and each
keeps what it drew after it closes. If the 4 GB laptop runs short, creating windows when first opened (a
`Loader` per window) is where to look first.

This session draws with software rendering. On a laptop the graphics driver adds its own memory to the window
host, so measure it again there.

## Needs the hardware

| What | How |
|---|---|
| A day on a 4 GB laptop | Start from the stick, work a normal day, and note `free -m`, the two processes' PSS from `tests/memory-qa.sh`'s `pss` function and the battery's drain per hour from `upower -i` at morning, noon and evening |
| Start-up time | From choosing My desk in the start menu to the desk answering `desk get sound`, with `systemd-analyze` and a stopwatch, on a USB 2 stick and a USB 3 stick |
