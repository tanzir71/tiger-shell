# STATE_SHOTS=Arrange in a fresh 1440x900 session. Repeat at 1280x720 for R18.27.
[[ -f /.dockerenv ]] || exit 1
sample_pids=()
arrange_frames=$(mktemp)
sample_window() {
    TIGER_DISPOSABLE_SESSION=1 python3 /src/tests/states/arrange-window.py "$1" "${2:-150}" \
        </dev/null >>/tmp/arrange-windows.log 2>&1 &
    sample_pids+=("$!")
    for _ in {1..40}; do
        if qdbus6 io.github.tanzir71.TigerShell /io/github/tanzir71/TigerShell \
                io.github.tanzir71.TigerShell.Desk.State front | grep -q "\"title\": \"Sample $1\""; then break; fi
        sleep .25
    done
    sleep .35
}
sample_script() {
    local sid
    printf '%s\n' 'const samples = workspace.stackingOrder.filter(w => w.caption.startsWith("Sample ")).reverse();' \
        "$1" >/tmp/arrange-test.js
    sid=$(qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.loadScript /tmp/arrange-test.js "sample$RANDOM")
    qdbus6 org.kde.KWin "/Scripting/Script$sid" org.kde.kwin.Script.run
    sleep .5
}
sample_frames() {
    sample_script 'print("ARRANGE '"$1"' " + JSON.stringify(samples.map(w => {
        const g = w.frameGeometry;
        return [w.caption, g.x, g.y, g.width, g.height, w.maximizeMode, !!w.tile, w.minSize.width, w.clientGeometry.width];
    })));'
    grep -a "ARRANGE $1 " /tmp/kwin.log | tail -1 | tee -a "$arrange_frames"
}
arrange_key() { key super+Return; sleep 1.25; }
arrange_shot() {
    arrange_key
    sample_frames "$1"
    grab "$1"
    arrange_key
}
clear_samples() {
    kill "${sample_pids[@]}" 2>/dev/null || true
    sample_pids=()
    sleep .8
}
desk theme padma
sleep 9
away
sample_window 1
if (( KWIN_WIDTH > 1280 )); then
    arrange_shot R18.20
    sample_window 2
    arrange_shot R18.21
    sample_window 3
    sample_script 'const before = [[288,460,672,358],[528,306,624,430],[96,144,576,460]];
        samples.forEach((w, i) => {
            const [x,y,width,height] = before[i];
            w.frameGeometry = {x,y,width,height};
        });'
    sample_frames original
    arrange_shot R18.22
    sample_frames R18.26
    grab R18.26
    sample_window 4
    arrange_shot R18.23
    sample_window 5
    arrange_shot R18.24
    clear_samples
    sample_window 1
    sample_window 2
    sample_window 3 864
    arrange_shot R18.25
    clear_samples
    sample_window 1
else
    sample_window 2
    sample_window 3
    arrange_shot R18.27
fi
key super+Left
sleep 1
sample_window 6
sample_script 'samples[0].setMaximize(true,true);'
sleep 1
sample_frames special-before
arrange_key
sample_frames special-arranged
arrange_key
sample_frames special-after
clear_samples
python3 -Es - "$arrange_frames" "$KWIN_WIDTH" <<'PY'
import json
from pathlib import Path
import sys

samples = {}
for line in Path(sys.argv[1]).read_text().splitlines():
    key, rows = line.split("ARRANGE ", 1)[1].split(" ", 1)
    samples[key] = json.loads(rows)
assert samples["special-before"] == samples["special-after"]
assert samples["special-before"][0][5] == 3 and samples["special-before"][1][6]
assert all(not r[5] and not r[6] for r in samples["special-arranged"])
if int(sys.argv[2]) > 1280:
    assert samples["original"] == samples["R18.26"]
    assert [len(samples[f"R18.{i}"]) for i in range(20, 26)] == [1, 2, 3, 4, 5, 3]
    wide, top, bottom = samples["R18.25"]
    assert wide[7] == wide[8] == 864
    assert top[1] == bottom[1] == wide[1] + wide[3] + 10
    assert top[2] + top[4] + 10 == bottom[2]
    front, back = samples["R18.24"][-2:]
else:
    first, front, back = samples["R18.27"]
    assert round(first[1] + first[3]) + 10 == front[1]
    assert first[2] == back[2] and first[2] + first[4] == front[2] + front[4]
assert front[1] + 12 == back[1] and front[2] == back[2] + 12
print("KWin positions and restore checked.")
PY
rm -f -- "$arrange_frames"
desk theme monsoon
