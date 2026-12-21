import QtQuick
import QtQuick.Controls.Basic as C

C.Button {
    id: button
    // quiet, primary, stop, link, icon (a glyph alone, unfilled at rest); "tab" and "segment" stay unfilled
    // until checked, as the pictures' tabs.
    property string kind: "quiet"
    // "hover" or "focus" shows that look without the pointer or the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool lit: hovered || preview === "hover"
    readonly property bool marked: visualFocus || preview === "focus"
    property string glyph: ""
    // While the window's request runs, after 0.2 s the button says its verb ("Saving…") instead (R19.8).
    property bool working: false
    property string verb: ""
    property bool late: false
    readonly property string words: late && verb.length > 0 ? verb : text
    onWorkingChanged: late = false
    property Timer clock: Timer { interval: 200; running: button.working; onTriggered: button.late = true }
    // The fill of a quiet button. Buttons on a raised card use surfaceHover so they still show.
    property color surface: Theme.surfaceRaised
    readonly property bool plain: kind === "tab" || kind === "segment"
    readonly property color ink: !enabled ? Theme.textTertiary :
        kind === "primary" ? Theme.accentOn : kind === "stop" ? Theme.stateStop :
        kind === "link" ? Theme.accentBase :
        (plain || kind === "icon") && !checked && !down && !marked && !(kind === "icon" && lit) ? Theme.textSecondary :
        Theme.textPrimary
    focusPolicy: Qt.StrongFocus
    implicitHeight: Theme.grow(20) + Theme.hold(8)
    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
    leftPadding: kind === "link" ? 6 : kind === "icon" || text.length === 0 ? 6 : 12
    rightPadding: leftPadding
    font.family: Theme.family
    font.pixelSize: Theme.label
    font.weight: kind === "segment" && checked ? Font.Medium : Font.Normal
    hoverEnabled: true
    Keys.onReturnPressed: click()
    background: Rectangle {
        radius: 6
        // R19.1: a filled button goes a little lighter under the pointer and darker while pressed.
        color: button.kind === "primary" && button.enabled ?
                   (button.down ? Qt.darker(Theme.accentBase, 1.1) :
                    button.lit ? Qt.tint(Theme.accentBase, Qt.alpha("white", .08)) : Theme.accentBase) :
               button.plain ? (button.checked || button.down ? Theme.surfaceHover :
                               button.lit ? Qt.alpha(Theme.textPrimary, .05) : "transparent") :
               button.down || button.marked || button.checked ? Theme.accentSoft :
               button.lit ? Theme.surfaceHover :
               button.kind === "link" || button.kind === "icon" ? "transparent" : button.surface
        // The one focus mark: a 2 px line inside the foot, in the colour of the words.
        Rectangle {
            width: Math.max(16, parent.width - 16)
            height: 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            color: button.ink
            // A chosen tab or segment already shows where focus is.
            visible: button.marked && !(button.plain && button.checked)
        }
    }
    contentItem: Item {
        readonly property int gap: mark.visible && button.text.length > 0 ? 6 : 0
        implicitWidth: label.implicitWidth + (mark.visible ? mark.width + gap : 0)
        implicitHeight: Math.max(mark.height, label.implicitHeight)
        Icon {
            id: mark
            visible: button.glyph.length > 0
            name: button.glyph
            tint: button.plain && !button.checked && button.enabled ? Theme.textTertiary : button.ink
            x: button.text.length > 0 ? 0 : (parent.width - width) / 2
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            id: label
            visible: button.words.length > 0
            x: mark.visible ? mark.width + parent.gap : 0
            width: parent.width - x
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignHCenter
            font: button.font
            color: button.ink
            text: button.words
            textFormat: Text.PlainText
            elide: Text.ElideRight
        }
    }
}
