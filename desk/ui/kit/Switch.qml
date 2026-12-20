import QtQuick
import QtQuick.Controls.Basic as C

// Does not move when pressed. It asks the window, asked(on), and says Wait until the window's request ends;
// checked follows what the system says, so it moves once the change is true (R19.2).
C.Switch {
    id: control
    // Bind to the window's own "a request is running".
    property bool working: false
    property bool waiting: false
    readonly property bool asking: waiting && working
    // "hover" or "focus" shows that look without the pointer or the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool marked: visualFocus || preview === "focus"
    signal asked(bool on)
    checkable: false
    padding: 0
    spacing: text || asking ? 6 : 0
    focusPolicy: Qt.StrongFocus
    implicitHeight: Theme.rowHeight
    implicitWidth: Math.max(30, contentItem.implicitWidth)
    opacity: enabled ? 1 : .45
    Keys.onReturnPressed: click()
    onWorkingChanged: if (!working) waiting = false
    onClicked: {
        if (working) return
        waiting = true
        asked(!checked)
    }
    indicator: Rectangle {
        width: 30
        height: 18
        anchors.verticalCenter: parent.verticalCenter
        radius: 9
        // Waiting: the track shows where it is now, dimmed, until the change is true.
        opacity: control.asking ? .45 : 1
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
        font.pixelSize: control.asking ? Theme.caption : Theme.body
        color: control.asking ? Theme.textTertiary : Theme.textPrimary
        text: control.asking ? "Wait" : control.text
        textFormat: Text.PlainText
    }
    // Focus and pressing: accent.soft 4 px around the track. No ring.
    background: Item {
        Rectangle {
            x: -4
            y: (parent.height - 26) / 2
            width: 38
            height: 26
            radius: 6
            visible: control.marked || control.down
            color: Theme.accentSoft
        }
    }
}
