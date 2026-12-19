import QtQuick
import QtQuick.Controls.Basic as C

C.Button {
    id: button
    // quiet, primary, stop, link; "tab" and "segment" stay unfilled until checked, as the pictures' tabs.
    property string kind: "quiet"
    property string glyph: ""
    // The fill of a quiet button. Buttons on a raised card use surfaceHover so they still show.
    property color surface: Theme.surfaceRaised
    readonly property bool plain: kind === "tab" || kind === "segment"
    readonly property color ink: !enabled ? Theme.textTertiary :
        kind === "primary" ? Theme.accentOn : kind === "stop" ? Theme.stateStop :
        kind === "link" ? Theme.accentBase : plain && !checked ? Theme.textSecondary : Theme.textPrimary
    focusPolicy: Qt.StrongFocus
    implicitHeight: Math.max(28, Theme.label + 12)
    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
    leftPadding: kind === "link" ? 6 : 12
    rightPadding: leftPadding
    font.family: Theme.family
    font.pixelSize: Theme.label
    font.weight: kind === "segment" && checked ? Font.Medium : Font.Normal
    hoverEnabled: true
    Keys.onReturnPressed: click()
    background: Rectangle {
        radius: 6
        color: button.kind === "primary" && button.enabled ? Theme.accentBase :
               button.plain ? (button.checked || button.down ? Theme.surfaceHover :
                               button.hovered ? Qt.alpha(Theme.textPrimary, .05) : "transparent") :
               button.down || button.visualFocus || button.checked ? Theme.accentSoft :
               button.hovered ? Theme.surfaceHover : button.kind === "link" ? "transparent" : button.surface
        Rectangle {
            width: parent.width - 16
            height: 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            color: button.ink
            // A chosen tab or segment already shows where focus is.
            visible: button.visualFocus && !(button.plain && button.checked)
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
            visible: button.text.length > 0
            x: mark.visible ? mark.width + parent.gap : 0
            width: parent.width - x
            anchors.verticalCenter: parent.verticalCenter
            horizontalAlignment: Text.AlignHCenter
            font: button.font
            color: button.ink
            text: button.text
            textFormat: Text.PlainText
            elide: Text.ElideRight
        }
    }
}
