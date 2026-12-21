import QtQuick

LookAction {
    required property string pattern
    heading: progress >= 0 ? "Weaving…" : pattern ? "Yours is on" : "Weave one for this stick"
    detail: progress >= 0 ? "About 20 seconds. You can close this." : pattern
        ? "Pattern " + pattern + ". No other stick has it." : "A picture no other stick has, in this theme’s colours."
    glyph: pattern && progress < 0 ? "check" : "usb"
    action: pattern ? "Weave again" : "Weave"
}
