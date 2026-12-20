# STATE_SHOTS=Arrange in a fresh 1440x900 session. Repeat at 1280x720 for R18.27.
[[ -f /.dockerenv ]] || exit 1
sample_pids=()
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
    grep -a "ARRANGE $1 " /tmp/kwin.log | tail -1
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
desk theme monsoon
