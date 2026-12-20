# Use R5's helpers for the same notification server, without running the other sheet.
[[ -f /.dockerenv ]] || exit 1
source /src/tests/states/notice-helpers.sh
for i in {15..20}; do notice_capture "R27.$i"; done
