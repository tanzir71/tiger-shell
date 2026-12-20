# Real native windows with local-only notices in the disposable Plasma session.
[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh

for i in 1 2; do notice_capture "R5.$i"; done
notice_open R5.3
grab R5.3
click 1008 129
away
sleep .6
grep -qx stopped /tmp/nclient.log
notice_close
for i in {4..8}; do notice_capture "R5.$i"; done
notice_open R5.9
click 1011 114
sleep .35
DISPLAY=:99 xdotool type --delay 32 'Yes, done at 17:40'
away
sleep .35
grab R5.9
notice_close
state Control.1
key super+a
sleep .75
notice_capture R5.10
key Escape
state Control.clear
sleep .5
konsole --separate --fullscreen -e sleep 8 >/tmp/notice-film.log 2>&1 </dev/null &
movie=$!
sleep 2
notice_capture R5.11
wait "$movie" || true
sleep .5
for job in padma:21 jonaki:22 neel:23; do
    desk theme "${job%:*}" >/dev/null
    sleep 5
    notice_capture "R5.${job#*:}"
done
desk theme monsoon >/dev/null
sleep 5
