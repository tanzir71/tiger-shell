import QtQuick
import QtQuick.Controls.Basic as C

C.Slider {
    id: control
    implicitWidth: 180
    implicitHeight: Theme.rowHeight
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
        color: Theme.lineStrong
        radius: 3
        Rectangle {
            width: parent.width * control.visualPosition
            height: parent.height
            radius: 3
            color: control.visualFocus ? Theme.accentBase : Theme.textPrimary
        }
    }
    handle: Rectangle {
        width: 12
        height: 12
        radius: 6
        x: control.leftPadding + control.visualPosition * (control.availableWidth - width)
        anchors.verticalCenter: parent.verticalCenter
        visible: control.visualFocus || control.pressed || control.hovered
        color: Theme.accentBase
    }
}
