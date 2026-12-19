import QtQuick
import QtQuick.Controls.Basic as C

C.Button {
    id: button
    property string kind: "quiet"
    property string glyph: ""
    readonly property color ink: !enabled ? Theme.textTertiary :
        kind === "primary" ? Theme.accentOn : kind === "stop" ? Theme.stateStop :
        kind === "link" ? Theme.accentBase : Theme.textPrimary
    focusPolicy: Qt.StrongFocus
    implicitHeight: Math.max(28, Theme.label + 12)
    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
    leftPadding: kind === "link" ? 6 : 12
    rightPadding: leftPadding
    font.family: Theme.family
    font.pixelSize: Theme.label
    hoverEnabled: true
    Keys.onReturnPressed: click()
    background: Rectangle {
        radius: 6
        color: button.kind === "primary" && button.enabled ? Theme.accentBase :
               button.down || button.visualFocus || button.checked ? Theme.accentSoft :
               button.hovered ? Theme.surfaceHover : button.kind === "link" ? "transparent" : Theme.surfaceRaised
        Rectangle {
            width: parent.width - 16
            height: 2
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            color: button.ink
            visible: button.visualFocus
        }
    }
    contentItem: Item {
        implicitWidth: label.implicitWidth + (mark.visible ? mark.width + 6 : 0)
        implicitHeight: Math.max(mark.height, label.implicitHeight)
        Icon {
            id: mark
            visible: button.glyph.length > 0
            name: button.glyph
            tint: button.ink
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            id: label
            x: mark.visible ? mark.width + 6 : 0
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
