import QtQuick
import "../../desk/ui" as Desk
import "../../desk/ui/kit" as Kit
Window {
    id: win
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    property var info: ({})
    property bool linked: true
    property bool busy: false
    property string note: ""
    property bool failed: false
    function load() { Kit.Theme.call("State", ["phone"], d => win.info = d) }
    Rectangle {
        anchors.fill: parent
        radius: 12
        color: Kit.Theme.surfaceWindow
        Desk.PhoneSettings { anchors.fill: parent; host: win }
    }
}
