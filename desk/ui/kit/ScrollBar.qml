import QtQuick
import QtQuick.Controls.Basic as C

// 6 wide, corner 3, 3 from the edge, no track. It shows while the list moves or the pointer is near (R19.11).
C.ScrollBar {
    id: bar
    // Shown all the time: tests/states/Parts.qml.
    property bool shown: false
    leftPadding: 3
    rightPadding: 3
    topPadding: 6
    bottomPadding: 6
    hoverEnabled: true
    minimumSize: .1
    contentItem: Rectangle {
        implicitWidth: 6
        implicitHeight: 6
        radius: 3
        color: bar.pressed ? Theme.textTertiary : Theme.lineStrong
        visible: bar.size < 1
        opacity: bar.shown || bar.active || bar.hovered || bar.pressed ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 120 } }
    }
    background: null
}
