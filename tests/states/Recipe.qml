import QtQuick
import "../../desk/ui" as Desk
import "../../desk/ui/kit" as Kit

// R8 close-ups use the same page and service bridge as Toolbox, without its frame or navigation.
Window {
    id: root
    title: "Recipe"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    function open(id) { page.openCard(id) }
    Item { id: side; visible: false; width: 216; height: root.height }
    Rectangle {
        anchors.fill: parent
        radius: 12
        color: Kit.Theme.surfaceWindow
        Desk.Recipes {
            id: page
            anchors.fill: parent
            active: root.visible
            compact: false
            navHost: side
        }
    }
}
