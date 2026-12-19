pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import org.kde.kirigami as K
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
    // A chip, as in 1.1 and 1.2: a light fill when off, the accent with dark words when on.
    fullRepresentation: PC.ToolButton {
        id: chip
        text: "X-ray"
        font.family: "Geist"
        font.pixelSize: Math.round(13 * desk.scale)
        font.weight: Font.Medium
        leftPadding: 10
        rightPadding: 10
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        Layout.preferredHeight: Math.round(24 * desk.scale)
        enabled: !root.waiting
        Accessible.name: root.toolTipSubText
        // 24 high in the 34 bar, as 1.2: the panel stretches the button to the bar's height.
        background: Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: Math.round(24 * desk.scale)
            radius: 6
            color: root.showing ? (chip.hovered ? Qt.lighter(desk.accent, 1.08) : desk.accent)
                                : Qt.alpha(desk.ink, chip.hovered || chip.visualFocus ? .12 : .07)
        }
        contentItem: RowLayout {
            spacing: 6
            K.Icon {
                source: desk.icon("scan")
                isMask: true
                color: root.showing ? desk.onAccent : desk.ink
                Layout.preferredWidth: Math.round(14 * desk.scale)
                Layout.preferredHeight: Math.round(14 * desk.scale)
            }
            PC.Label {
                text: chip.text
                font: chip.font
                color: root.showing ? desk.onAccent : desk.ink
            }
        }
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
