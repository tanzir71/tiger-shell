import QtQuick as Q

Q.Window {
    id: root
    property bool escapeCloses: true
    color: Theme.surfaceWindow
    visible: false
    width: Math.min(880, screen.desktopAvailableWidth)
    height: Math.min(520, screen.desktopAvailableHeight)
    function toggle() {
        if (visible) hide()
        else {
            show()
            raise()
            requestActivate()
        }
    }
    onClosing: function(event) {
        event.accepted = false
        hide()
    }
    // The service stopped: one card over the whole window, until it is back and the window has asked again.
    Q.Rectangle {
        anchors.fill: parent
        z: 1000
        visible: Theme.serviceDown
        color: root.color
        Q.MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
        Down {
            x: 14
            y: 14
            width: parent.width - 28
        }
    }
    Q.Connections {
        target: desk
        function onBack() {
            if (root.visible && typeof root.refresh === "function") root.refresh()
        }
    }
    Q.Shortcut {
        enabled: root.visible && root.escapeCloses
        sequence: "Escape"
        onActivated: root.hide()
    }
}
