pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic as C

C.AbstractButton {
    id: button
    required property var bridge
    property bool filled: false
    property color ink: bridge.palette.textPrimary || bridge.ink
    horizontalPadding: filled ? 12 : 0
    verticalPadding: 0
    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: Math.round(28 * bridge.scale)
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    contentItem: PopupText {
        bridge: button.bridge
        text: button.text
        horizontalAlignment: Text.AlignHCenter
        color: button.ink
    }
    background: Rectangle {
        radius: 6
        color: button.filled || button.hovered ? Qt.alpha(button.ink, .08) : "transparent"
        border.width: button.visualFocus ? 1 : 0
        border.color: button.bridge.palette.accentBase || button.bridge.accent
    }
}
