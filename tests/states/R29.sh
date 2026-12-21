# Control centre, native dock and Dolphin menus, a capture and the microphone list.
[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh
for n in 4 5; do
    state "Link.$n"
    desk ui toggle control
    away
    sleep 1.5
    grab "R29.$n"
    key Escape
    sleep .5
done
for n in 7 6; do
    away
    python3 -Es -c "from tigershell.areas.phone import _dock_actions; _dock_actions(True, $n == 7)"
    kbuildsycoca6 --noincremental >/tmp/paired.log 2>&1
    sleep 5
    DISPLAY=:99 xdotool mousemove 1007 "$((KWIN_HEIGHT-33))"
    sleep 1
    DISPLAY=:99 xdotool click 3
    sleep 1
    grab "R29.$n"
    click 460 420
    away
    sleep 2
done
away
state Bar.clear
notice_capture R29.9
state Link.10
sleep 1
click "$((KWIN_WIDTH / 2 + 60))" "$((KWIN_HEIGHT - 109))"
away
sleep .7
grab R29.10
state Bar.clear
mkdir -p /tmp/files
printf 'Sample report\n' >/tmp/files/report.txt
dolphin --new-window /tmp/files >/tmp/files.log 2>&1 &
sleep 5
place org.kde.dolphin 100 100 950 630
click 379 180 3
sleep 1
grab R29.8
key Escape
key alt+F4
away
