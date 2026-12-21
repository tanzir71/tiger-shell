import QtQuick
import "../../desk/ui" as Desk
import "../../desk/ui/kit" as Kit
Window {
    id: win
    title: "Phone settings"
    width: 808
    height: 470
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    property var info: ({})
    property var current: ({})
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
