# Real Konsole and KWin shortcut in the disposable session.
source /src/tests/states/notice-helpers.sh
center=$(("${KWIN_WIDTH:-1280}" / 2))
mkdir -p "$HOME/Notes"
printf '192.0.2.1     router\n192.0.2.44    pi-lab\n192.0.2.60    studio-pc\n' > "$HOME/devices.txt"
konsole --separate --workdir "$HOME" -e zsh -i </dev/null >/tmp/keep-terminal.log 2>&1 &
sleep 2
place org.kde.konsole "$((center - 300))" 48 600 206
key super+n
sleep 1.6
grab X3.2
DISPLAY=:99 xdotool type --delay 45 'cat devices.txt'
key Return
sleep 1
key super+n
sleep 1
grab X3.1
find "$HOME/Notes" -maxdepth 1 -name '*.md' -print
cat "$HOME"/Notes/*.md
click "$center" 17 3
sleep .6
click "$center" 179 1
sleep .65
DISPLAY=:99 xdotool mousemove 150 400
sleep .25
grab X3.5
key Escape
sleep .35
click "$((center + 80))" 17 1
sleep 1
if ! compgen -G "$HOME/Notes/*.md" >/dev/null; then echo "Undo removed the kept result"; fi
notice_capture X3.6
notice_capture X3.7
