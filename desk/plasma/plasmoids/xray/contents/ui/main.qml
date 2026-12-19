pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    // A button with no popup. Without a full representation Plasma would build neither.
    preferredRepresentation: fullRepresentation
    toolTipMainText: "X-ray"
    toolTipSubText: problem || (showing ? "Hide commands" : "Show commands for the app in front")
    property bool showing: false
    property bool waiting: false
    property string problem: ""
    property int revision: 0

    Tiger.Desk {
        id: desk
        onChanged: area => { if (area === "xray") root.refresh() }
    }
    Component.onCompleted: refresh()
    function refresh() {
        const ticket = ++revision
        desk.state("xray", function(result) {
            if (ticket !== root.revision) return
            root.problem = result.ok === false ? result.message : ""
            root.showing = result.enabled === true
        })
    }
    fullRepresentation: PC.ToolButton {
        text: "X-ray"
        icon.name: "help-contextual"
        icon.width: 14
        icon.height: 14
        font.family: "Geist"
        font.pixelSize: Math.round(12 * desk.scale)
        Layout.minimumWidth: implicitWidth + 8
        Layout.preferredWidth: implicitWidth + 8
        enabled: !root.waiting
        checked: root.showing
        Accessible.name: root.toolTipSubText
        onClicked: {
            root.waiting = true
            desk.call("Set", ["xray", root.showing ? "off" : "on"], function(result) {
                root.waiting = false
                if (!result.ok) root.problem = result.message
                else root.refresh()
            })
        }
    }
}
