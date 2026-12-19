import QtQuick
import QtQuick.Controls.Basic as C

C.Switch {
    id: control
    padding: 0
    spacing: text ? 8 : 0
    focusPolicy: Qt.StrongFocus
    implicitHeight: Theme.rowHeight
    implicitWidth: Math.max(30, contentItem.implicitWidth)
    Keys.onReturnPressed: click()
    indicator: Rectangle {
        width: 30
        height: 18
        anchors.verticalCenter: parent.verticalCenter
        radius: 9
        color: control.checked ? Theme.accentBase : Theme.lineStrong
        Rectangle {
            x: control.checked ? 14 : 2
            y: 2
            width: 14
            height: 14
            radius: 7
            color: control.checked ? Theme.accentOn : Theme.textPrimary
        }
    }
    contentItem: Text {
        leftPadding: 30 + control.spacing
        verticalAlignment: Text.AlignVCenter
        font.family: Theme.family
        font.pixelSize: Theme.body
        color: Theme.textPrimary
        text: control.text
        textFormat: Text.PlainText
    }
    background: Rectangle { color: control.visualFocus ? Theme.accentSoft : "transparent"; radius: 6 }
}
