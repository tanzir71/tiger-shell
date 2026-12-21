# In the offline Plasma harness. Real Capture controls, simulated recorder and notice details.
[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh
state Bar.clear
away
desk ui toggle capture
sleep .9
grab R13.1
key Right
sleep .4
grab R13.2
key Left
sleep .25
middle=$((${KWIN_WIDTH:-1280} / 2))
bottom=$((${KWIN_HEIGHT:-720} - 115))
click "$((middle+104))" "$bottom"
away
sleep .55
grab R13.4
click "$((middle+35))" "$bottom"
sleep .3
DISPLAY=:99 xdotool keydown Shift
click "$((middle+35))" "$bottom"
DISPLAY=:99 xdotool keyup Shift
away
sleep .2
grab R13.6
key Escape
sleep .7
grab R13.10
sleep 6
state Bar.recording
sleep .4
desk ui toggle capture
sleep .65
grab R13.5
key Escape
state Bar.clear
for n in 8 9 11; do notice_capture "R13.$n"; done
desk theme padma >/dev/null
sleep 6
notice_capture R13.12
desk ui toggle capture
sleep .6
grab R13.padma
key Escape
desk theme monsoon >/dev/null
sleep 6

# SayDraft is a real layer surface, with synthetic levels and a completed transcript.
for n in 13 14 15 16 17 18 19 20 21 22 23; do
    state Speak.$n
    sleep .55
    if [[ $n == 16 ]]; then
        click "$((middle+60))" "$((bottom+6))"
        away
        sleep .4
    fi
    grab R13.$n
done
state Bar.clear
desk theme padma >/dev/null
sleep 6
state Speak.24
sleep .7
grab R13.24
state Bar.clear
desk theme monsoon >/dev/null
sleep 6
