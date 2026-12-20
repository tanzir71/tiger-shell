import QtQuick
import QtQuick.Controls.Basic as C

C.Slider {
    id: control
    // "hover", "pressed" or "focus" shows that look without the pointer or the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool lit: hovered || preview === "hover"
    readonly property bool held: pressed || preview === "pressed"
    readonly property bool marked: visualFocus || preview === "focus"
    implicitWidth: 180
    implicitHeight: Theme.rowHeight
    // The track runs to both edges, as in R19.1; the knob stays inside it.
    leftPadding: 0
    rightPadding: 0
    from: 0
    to: 100
    stepSize: 5
    snapMode: C.Slider.SnapAlways
    focusPolicy: Qt.StrongFocus
    background: Rectangle {
        x: control.leftPadding
        width: control.availableWidth
        height: 6
        anchors.verticalCenter: parent.verticalCenter
        // Off: a dimmer track, so the part already set still shows.
        color: control.enabled ? Theme.lineStrong : Qt.alpha(Theme.lineStrong, .11)
        radius: 3
        Rectangle {
            width: parent.width * control.visualPosition
            height: parent.height
            radius: 3
            color: !control.enabled ? Qt.alpha(Theme.textPrimary, .3) :
                   control.marked || control.held ? Theme.accentBase : Theme.textPrimary
        }
    }
    handle: Item {
        width: 12
        height: 12
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        anchors.verticalCenter: parent.verticalCenter
        visible: control.enabled && (control.marked || control.held || control.lit)
        // Focus: a soft accent glow around the knob, not a ring.
        Rectangle {
            anchors.centerIn: parent
            width: 20
            height: 20
            radius: 10
            visible: control.marked
            color: Theme.accentSoft
        }
        Rectangle {
            anchors.fill: parent
            radius: 6
            color: Theme.accentBase
        }
    }
}
