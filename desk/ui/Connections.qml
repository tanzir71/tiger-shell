pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Connections"
    width: Math.min(screen.width - 24, 420 * Kit.Theme.scale)
    height: Math.min(screen.height - 100, Math.max(290, content.implicitHeight + 32))
    property var dataSet: ({wifi: [], devices: [], vpns: [], errors: []})
    property bool busy: false
    property string message: ""
    property string compare: ""
    property int revision: 0
    function refresh() {
        const n = ++revision
        Kit.Theme.call("State", ["networks"], function(result) {
            if (n !== root.revision) return
            if (result.ok === false) root.message = result.message
            else root.dataSet = result
        })
    }
    function change(action, args) {
        if (busy) return
        message = action === "connect" ? "Connecting…" : "Saving…"
        busy = true
        Kit.Theme.act("networks", action, args, function(result) {
            root.busy = false
            root.message = result.message
            if (result.ok) root.compare = ""
            root.refresh()
        })
    }
    onVisibleChanged: {
        message = compare = ""
        if (visible) refresh()
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && area === "networks") root.refresh()
        }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    component Group: Rectangle {
        id: group
        property string heading
        property string hint: "Come back by itself"
        default property alias items: stack.data
        Layout.fillWidth: true
        implicitHeight: stack.implicitHeight + 24
        radius: 10
        color: Kit.Theme.surfaceRaised
        ColumnLayout {
            id: stack
            width: group.width - 24
            x: 12
            y: 12
            spacing: 12
            RowLayout {
                Layout.fillWidth: true
                Words { text: group.heading; color: Kit.Theme.textSecondary; Layout.fillWidth: true }
                Words { text: group.hint; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
            }
        }
    }
    component Device: ColumnLayout {
        id: item
        required property var modelData
        property bool wireless: false
        readonly property bool warning: wireless && !!modelData.unknown
        readonly property string prompt: modelData.id + "/" + (modelData.unknown || "")
        Layout.fillWidth: true
        spacing: 5
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            Kit.Icon {
                name: item.warning ? "warning" : item.modelData.spare || item.modelData.kind === "Phone" ? "device-mobile"
                    : item.wireless ? "wifi-high" : ({"Mouse": "mouse", "Keyboard": "keyboard", "Headset": "headphones",
                        "Headphones": "headphones"})[item.modelData.kind] || "bluetooth"
                tint: item.warning ? Kit.Theme.stateWarn : Kit.Theme.accentBase
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Words { Layout.fillWidth: true; text: item.modelData.name }
                Words {
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.caption
                    color: item.warning || item.modelData.error ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                    text: {
                        const row = item.modelData
                        if (row.error) return row.error
                        if (item.warning) return "Same name, different router"
                        const kind = item.wireless ? row.spare ? "Spare hotspot" : row.managed ? "Wi-Fi" : "Managed by Plasma" : row.kind
                        return kind + " · " + (row.active ? "Connected" : row.last)
                    }
                }
            }
            Kit.Switch {
                checked: item.modelData.auto
                enabled: !root.busy
                Accessible.name: item.modelData.name + ": Come back by itself"
                onToggled: root.change(item.wireless ? "auto" : "bluetooth",
                                       {id: item.modelData.id, enabled: checked})
            }
        }
        Flow {
            visible: item.wireless
            Layout.fillWidth: true
            Layout.preferredHeight: implicitHeight
            spacing: 6
            Kit.Button {
                visible: item.warning
                text: "Compare"
                onClicked: root.compare = root.compare === item.prompt ? "" : item.prompt
            }
            Kit.Button {
                text: item.modelData.spare ? "Remove spare" : "Use as spare"
                enabled: !root.busy
                onClicked: root.change("spare", {id: item.modelData.id, enabled: !item.modelData.spare})
            }
        }
        Words {
            Layout.fillWidth: true
            visible: root.compare === item.prompt && item.warning
            text: "Router: " + (item.modelData.unknown || "") + ". Check this address with the network owner first."
            color: Kit.Theme.stateWarn
        }
        RowLayout {
            visible: root.compare === item.prompt && item.warning
            Kit.Button {
                text: "Connect"
                enabled: !root.busy
                onClicked: root.change("connect", {id: item.modelData.id, router: item.modelData.unknown})
            }
            Kit.Button { text: "Not now"; onClicked: root.compare = "" }
        }
    }
    Flickable {
        id: scroll
        anchors.fill: parent
        anchors.margins: 16
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        contentWidth: width
        contentHeight: content.implicitHeight
        C.ScrollBar.vertical: C.ScrollBar {}
        ColumnLayout {
            id: content
            width: scroll.width
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Words {
                    text: "Connections"
                    font.pixelSize: Kit.Theme.section
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                Kit.Button { glyph: "x"; Accessible.name: "Close"; onClicked: root.hide() }
            }
            Words {
                visible: !!root.dataSet.temporary
                Layout.fillWidth: true
                text: "Nothing is being saved for your next session."
                color: Kit.Theme.stateWarn
            }
            Words {
                Layout.fillWidth: true
                text: [root.message, ...root.dataSet.errors].filter(Boolean).join("\n")
                visible: !!text
                color: Kit.Theme.textSecondary
            }
            Group {
                heading: "Wi-Fi"
                Repeater { model: root.dataSet.wifi; delegate: Device { wireless: true } }
                Words {
                    Layout.fillWidth: true
                    visible: root.dataSet.wifi.length === 0
                    text: "Choose a network from the Wi-Fi icon in the bar."
                }
            }
            Group {
                heading: "Bluetooth"
                Repeater { model: root.dataSet.devices; delegate: Device {} }
                Words {
                    Layout.fillWidth: true
                    text: "Earbuds need one press the first time they meet a new computer."
                    color: Kit.Theme.textSecondary
                }
            }
            Group {
                heading: "VPN"
                hint: "Use in Control centre"
                visible: root.dataSet.vpns.length > 0
                Repeater {
                    model: root.dataSet.vpns
                    delegate: Kit.Row {
                        required property var modelData
                        Layout.fillWidth: true
                        text: modelData.name
                        glyph: "shield-check"
                        detail: modelData.active ? "Connected" : modelData.selected ? "Selected" : "Choose this VPN"
                        selected: modelData.selected
                        enabled: !root.busy
                        onClicked: root.change("selectVpn", {id: modelData.id})
                    }
                }
            }
        }
    }
    onActiveFocusItemChanged: {
        const item = activeFocusItem
        if (!item || !visible || item === contentItem) return
        const y = item.mapToItem(content, 0, 0).y
        if (y < scroll.contentY) scroll.contentY = Math.max(0, y - 8)
        else if (y + item.height > scroll.contentY + scroll.height)
            scroll.contentY = Math.min(scroll.contentHeight - scroll.height, y + item.height - scroll.height + 8)
    }
}
