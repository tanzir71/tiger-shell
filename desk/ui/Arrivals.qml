import QtQuick
import "kit" as Kit

Kit.Window {
    id: root
    title: "Arrivals"
    width: Math.min(890 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(600 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(590, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(400, screen.desktopAvailableHeight - 48)
    escapeCloses: !list.confirming
    function reveal(key) {
        show()
        raise()
        requestActivate()
        list.reveal(key)
    }
    ArrivalList {
        id: list
        anchors.fill: parent
        visible: root.visible
    }
}
