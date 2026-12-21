# Welcome, framed in a fresh nested Plasma session with the stock bar and dock.
[[ -f /.dockerenv ]] || exit 1
wx=$((${KWIN_WIDTH:-1280} / 2 - 300))
wy=$((${KWIN_HEIGHT:-720} / 2 - 204))
function welcome_press { click "$((wx + $1))" "$((wy + $2))"; away; sleep .45; }
function welcome_storage {
    state "Welcome.$1"
    welcome_press 540 417
    grab "R15.$1"
}
state Bar.clear
away
desk ui toggle welcome
sleep 1
grab R15.1
state Welcome.9
welcome_press 137 187
welcome_press 163 289
grab R15.9
state Bar.clear
welcome_press 476 408
grab R15.2
welcome_press 415 195
sleep 4
grab R15.10
welcome_press 138 195
sleep 4
for form in 3 4 7 8; do
    welcome_storage "$form"
    welcome_press 50 408
done
state Welcome.3
welcome_press 540 417
welcome_press 438 408
grab R15.5
welcome_press 438 408
grab R15.6
key Escape
state Bar.clear
