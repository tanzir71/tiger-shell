[[ -f /.dockerenv ]] || exit 1
notice_open() {
    rm -f /tmp/end-notices
    TIGER_DISPOSABLE_SESSION=1 python3 -Es /src/tests/states/notices.py "$1" >/tmp/nclient.log 2>&1 </dev/null &
    notice_pid=$!
    for ((try=0;try<80;try++)); do
        grep -qx ready /tmp/nclient.log && break
        sleep .1
    done
    grep -qx ready /tmp/nclient.log || { tail -8 /tmp/nclient.log; exit 1; }
    away
    sleep .45
}
notice_close() {
    touch /tmp/end-notices
    wait "$notice_pid" || { tail -8 /tmp/nclient.log; exit 1; }
    sleep .25
}
notice_capture() {
    notice_open "$1"
    grab "$1"
    notice_close
}
