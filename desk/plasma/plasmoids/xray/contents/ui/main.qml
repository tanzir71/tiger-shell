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
    toolTipMainText: ""
    toolTipSubText: ""
    readonly property string hint: problem || missing || (showing ? "Hide commands" : "Show commands for the app in front")
    property string missing: ""
    property bool showing: false
    property bool waiting: false
    property string problem: ""
    property int revision: 0

    Tiger.Desk {
        id: desk
        onChanged: area => {
            if (area === "xray" || area === "front") root.refresh()
        }
    }
    Component.onCompleted: refresh()
    function refresh() {
        const ticket = ++revision
        desk.state("xray", function(result) {
            if (ticket !== root.revision) return
            root.problem = result.ok === false ? result.message : ""
            root.showing = result.enabled === true
            root.missing = result.why === "no-list" ? "No commands for " + result.name + " yet" : ""
        })
    }
    fullRepresentation: RowLayout {
        spacing: 4
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        PC.ToolButton {
            id: chip
            readonly property color ink: root.missing ? desk.muted : root.showing ? desk.accent : desk.ink
            text: "X-ray"
            font.family: "Geist"
            font.pixelSize: Math.round(12 * desk.scale)
            font.weight: Font.Normal
            leftPadding: 8
            rightPadding: 8
            implicitWidth: desk.showXray ? Math.round(64 * desk.scale) : 34
            Layout.minimumWidth: implicitWidth
            Layout.preferredWidth: implicitWidth
            Layout.preferredHeight: Math.min(30, Math.round(24 * desk.scale))
            enabled: !root.waiting
            Accessible.name: "X-ray. " + root.hint
            Tiger.BarHint { button: chip; bridge: desk; text: root.hint }
            // 24 high in the 34 bar, as 1.2: the panel stretches the button to the bar's height.
            background: Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: Math.min(30, Math.round(24 * desk.scale))
                radius: 6
                color: root.missing ? "transparent" : root.showing ? desk.palette.accentSoft || desk.chosen
                     : chip.hovered ? desk.palette.lineStrong || Qt.alpha(desk.ink, .15)
                     : desk.palette.surfaceHover || desk.raised
                Rectangle {
                    visible: chip.visualFocus
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: parent.width - 16
                    height: 2
                    color: desk.accent
                }
            }
            contentItem: RowLayout {
                spacing: 6
                K.Icon {
                    source: desk.icon("scan")
                    isMask: true
                    color: chip.ink
                    Layout.preferredWidth: Math.min(18, Math.round(13 * desk.scale))
                    Layout.preferredHeight: Layout.preferredWidth
                }
                PC.Label {
                    text: chip.text
                    visible: desk.showXray
                    font: chip.font
                    color: chip.ink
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
        Tiger.Indicators { bridge: desk }
    }
}
