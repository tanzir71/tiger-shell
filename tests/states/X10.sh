# In the disposable Plasma session use the real service menu with both actions enabled.
[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh
notice_capture X10.6
python3 -Es -c 'from tigershell.areas.phone import _file_actions; _file_actions(True, True)'
mkdir -p /tmp/shared
printf 'Sample report\n' >/tmp/shared/report.txt
dolphin --new-window /tmp/shared >/tmp/shared.log 2>&1 &
sleep 5
place org.kde.dolphin 100 100 950 630
click 379 180 3
sleep 1
grab X10.4
key Escape
key alt+F4
away
