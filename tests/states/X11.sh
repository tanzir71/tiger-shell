[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh
notice_capture X11.4
state PhoneView.active
sleep 2
grab X11.5
state PhoneView.off
sleep 1
notice_capture X11.6
