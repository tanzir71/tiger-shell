import QtQuick
import QtQuick.Controls.Basic as C

// A tick box: 16, corner 4. Partly ticked shows a bar. Focus is a soft accent glow, not a ring (R19.1).
C.CheckBox {
    id: control
    // "hover" or "focus" shows that look without the pointer or the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool marked: visualFocus || preview === "focus"
    padding: 0
    spacing: text ? 8 : 0
    focusPolicy: Qt.StrongFocus
    implicitHeight: Math.max(16, contentItem.implicitHeight)
    opacity: enabled ? 1 : .45
    Keys.onReturnPressed: click()
    indicator: Rectangle {
        width: 16
        height: 16
        anchors.verticalCenter: parent.verticalCenter
        radius: 4
        color: control.checkState === Qt.Unchecked ? Theme.lineStrong : Theme.accentBase
        Rectangle {
            z: -1
            anchors.centerIn: parent
            width: 22
            height: 22
            radius: 6
            visible: control.marked
            color: Theme.accentSoft
        }
        Icon {
            anchors.centerIn: parent
            visible: control.checkState === Qt.Checked
            name: "check"
            edge: 11
            tint: Theme.accentOn
        }
        Rectangle {
            anchors.centerIn: parent
            visible: control.checkState === Qt.PartiallyChecked
            width: 8
            height: 2
            radius: 1
            color: Theme.accentOn
        }
    }
    contentItem: Text {
        leftPadding: control.text ? 16 + control.spacing : 0
        verticalAlignment: Text.AlignVCenter
        font.family: Theme.family
        font.pixelSize: Theme.body
        color: Theme.textPrimary
        text: control.text
        textFormat: Text.PlainText
    }
}
