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
    Q.Shortcut {
        enabled: root.visible && root.escapeCloses
        sequence: "Escape"
        onActivated: root.hide()
    }
}
