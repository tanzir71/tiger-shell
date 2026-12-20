pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    Plasmoid.status: battery.available ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    toolTipMainText: "Battery " + battery.percent + "%"
    toolTipSubText: estimate
    Charge { id: battery }
    // A single alert on crossing the threshold, including during a film.
    readonly property bool low: battery.available && !battery.pluggedIn && battery.percent >= 0 && battery.percent <= 15
    Timer {
        running: root.low
        interval: 1500
        onTriggered: desk.act("power", "low", {percent: battery.percent,
            minutes: Math.max(0, Math.round(battery.remaining / 60000))}, () => {})
    }
    property var info: ({profiles: [], selected: "", awake: false})
    readonly property var bridge: desk
    property string error: ""
    property bool busy: false
    readonly property color secondary: desk.palette.textSecondary || desk.secondary
    readonly property color ink: desk.palette.textPrimary || desk.ink
    readonly property color raised: desk.palette.surfaceRaised || desk.raised
    readonly property string estimate: {
        if (battery.pluggedIn && !battery.charging) return "Plugged in"
        if (!battery.remaining || battery.remaining < 0) return battery.charging ? "Charging" : "On battery"
        const minutes = Math.max(1, Math.round(battery.remaining / 60000))
        const amount = minutes >= 90 ? Math.round(minutes / 60) + " hours" : minutes === 60 ? "1 hour" :
                       minutes + (minutes === 1 ? " minute" : " minutes")
        return "About " + amount + (battery.charging ? " to full" : " left")
    }
    Tiger.Desk {
        id: desk
        onChanged: area => { if (area === "power" && root.expanded && !root.busy) root.refresh() }
    }
    function refresh() {
        desk.state("power", data => {
            if (data.profiles) root.info = data
            else root.error = data.message || "Check the power settings."
        })
    }
    onExpandedChanged: if (root.expanded) { error = ""; refresh() }
    function change(action, args) {
        if (busy) return
        busy = true
        error = ""
        desk.act("power", action, args, data => {
            root.busy = false
            if (data.profiles) root.info = data
            else root.error = data.message || "Check the power settings."
        })
    }
    component Words: Tiger.PopupText { bridge: desk }
    compactRepresentation: Tiger.BarIcon {
        desk: root.bridge
        visible: battery.available
        Layout.maximumWidth: battery.available ? implicitWidth : 0
        glyph: battery.charging ? "battery-charging" : battery.percent <= 20 ? "battery-low" : "battery-high"
        text: !battery.pluggedIn && battery.percent >= 0 && battery.percent <= 20 ? battery.percent + "%" : ""
        ink: !battery.pluggedIn && battery.percent <= 20 ? desk.warning : root.ink
        hint: root.toolTipMainText + ". " + root.estimate
        onClicked: root.expanded = !root.expanded
    }
    fullRepresentation: Tiger.PopupFrame {
        bridge: desk
        RowLayout {
            Layout.leftMargin: 6
            Layout.bottomMargin: 4
            Layout.preferredHeight: Math.round(26 * desk.scale)
            spacing: 10
            Words { text: battery.percent + "%"; pixels: 20; font.weight: Font.DemiBold }
            Words { text: root.estimate; color: root.secondary; Layout.fillWidth: true }
        }
        Rectangle {
            visible: root.info.profiles.length > 0
            Layout.fillWidth: true
            radius: 12
            color: root.raised
            implicitHeight: Math.round(108 * desk.scale)
            ColumnLayout {
                x: 12; y: 12; width: parent.width - 24; height: parent.height - 24
                spacing: 0
                Words { text: "How hard it works"; font.weight: Font.Medium }
                Item { Layout.fillHeight: true }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: Math.round(34 * desk.scale)
                    radius: 8
                    color: Qt.alpha(root.ink, .08)
                    Row {
                        id: profiles
                        anchors.fill: parent
                        anchors.margins: 3
                        Repeater {
                            model: root.info.profiles
                            delegate: Tiger.PopupButton {
                                id: profile
                                required property string modelData
                                readonly property bool selected: root.info.selected === modelData
                                bridge: desk
                                width: profiles.width / root.info.profiles.length
                                height: profiles.height
                                text: ({"power-saver":"Quiet", "balanced":"Balanced", "performance":"Fast"})[modelData]
                                ink: selected ? root.ink : root.secondary
                                background: Rectangle {
                                    radius: 6
                                    color: Qt.alpha(root.ink, profile.selected ? .19 : profile.hovered ? .09 : 0)
                                    border.width: profile.visualFocus ? 1 : 0
                                    border.color: desk.accent
                                }
                                onClicked: root.change("profile", {id: modelData})
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                Words {
                    Layout.fillWidth: true
                    pixels: 11
                    color: root.secondary
                    text: root.info.selected === "performance" ? "Fast uses more battery." : "Quiet helps the battery last longer."
                }
            }
        }
        Tiger.PopupButton {
            bridge: desk
            Layout.fillWidth: true
            implicitHeight: Math.round(42 * desk.scale)
            horizontalPadding: 12
            Accessible.name: "Keep the screen on. " + (root.info.awake ? "On" : "Off")
            onClicked: root.change("awake", {enabled: !root.info.awake})
            background: Rectangle { color: root.raised; radius: 12; border.width: parent.visualFocus ? 1 : 0; border.color: desk.accent }
            contentItem: RowLayout {
                Words { Layout.fillWidth: true; text: "Keep the screen on" }
                Rectangle {
                    Layout.preferredWidth: Math.round(30 * desk.scale)
                    Layout.preferredHeight: Math.round(18 * desk.scale)
                    radius: height / 2
                    color: root.info.awake ? desk.palette.accentBase || desk.accent : Qt.alpha(root.ink, .20)
                    Rectangle {
                        width: parent.height - 4
                        height: width
                        x: root.info.awake ? parent.width - width - 2 : 2
                        y: 2
                        radius: width / 2
                        color: root.info.awake ? desk.palette.accentOn || desk.onAccent : root.ink
                    }
                }
            }
        }
        Words {
            Layout.fillWidth: true
            visible: !!text
            text: root.error
            color: desk.warning
            wrapMode: Text.Wrap
            elide: Text.ElideNone
        }
    }
}
