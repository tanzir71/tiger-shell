pragma ComponentBehavior: Bound
import QtQuick
import "../../desk/ui" as DeskUI
import "../../desk/ui/kit" as Kit

Window {
    id: root
    property string page: "weaving"
    width: 428
    height: 72
    color: "transparent"
    flags: Qt.FramelessWindowHint
    Rectangle { anchors.fill: parent; color: Kit.Theme.surfaceWindow; radius: 12 }
    DeskUI.WeaveCard {
        visible: root.page !== "error"
        width: 408
        anchors.centerIn: parent
        progress: root.page === "weaving" ? 40 : -1
        pattern: root.page === "woven" ? "7F3A-22C1" : ""
    }
    DeskUI.LookAction {
        visible: root.page === "error"
        width: 408
        anchors.centerIn: parent
        glyph: "warning"
        heading: "Padma did not go on"
        detail: "Monsoon is still on. Nothing else changed."
        action: "Try again"
    }
}
