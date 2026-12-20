pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Connections"
    corner: 14
    width: Math.min(screen.width - 24, 420 * Kit.Theme.scale)
    height: Math.min(screen.height - 100, content.implicitHeight + 28)
    property var dataSet: ({wifi: [], devices: [], vpns: [], errors: []})
    property bool busy: false
    property string message: ""
    property string compare: ""
    property string open: ""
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
        message = compare = open = ""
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
        property string hint: ""
        default property alias items: stack.data
        Layout.fillWidth: true
        implicitHeight: stack.implicitHeight + 24
        radius: 10
        color: Kit.Theme.surfaceRaised
        ColumnLayout {
            id: stack
            width: group.width - 28
            x: 14
            y: 12
            spacing: 4
            RowLayout {
                Layout.fillWidth: true
                Layout.bottomMargin: 4
                Words {
                    text: group.heading
                    color: Kit.Theme.textTertiary
                    font.pixelSize: Kit.Theme.caption
                    Layout.fillWidth: true
                }
                Words { text: group.hint; color: Kit.Theme.textTertiary; font.pixelSize: Kit.Theme.caption }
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
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            Layout.minimumHeight: 42
            spacing: 12
            Kit.Icon {
                name: item.warning ? "warning" : item.modelData.spare || item.modelData.kind === "Phone" ? "device-mobile"
                    : item.wireless ? "wifi-high" : ({"Mouse": "mouse", "Keyboard": "keyboard", "Headset": "headphones",
                        "Headphones": "headphones"})[item.modelData.kind] || "bluetooth"
                tint: item.warning ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
            }
            C.AbstractButton {
                id: about
                Layout.fillWidth: true
                implicitHeight: words.implicitHeight
                enabled: item.wireless && !item.warning
                focusPolicy: enabled ? Qt.StrongFocus : Qt.NoFocus
                Accessible.name: item.modelData.name
                Accessible.description: item.modelData.spare ? "Remove as spare" : "Use as spare"
                Keys.onReturnPressed: click()
                onClicked: root.open = root.open === item.modelData.id ? "" : item.modelData.id
                contentItem: ColumnLayout {
                    id: words
                    spacing: 2
                    Words { Layout.fillWidth: true; text: item.modelData.name }
                    Words {
                        Layout.fillWidth: true
                        font.pixelSize: Kit.Theme.caption
                        color: item.warning || item.modelData.error ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                        text: {
                            const row = item.modelData
                            const last = row.last && row.last !== "No date yet" ? row.last : ""
                            if (row.error) return row.error
                            if (item.warning) return "Same name, different router. Asked you first."
                            if (item.wireless && row.spare) return "Backup when Wi-Fi drops"
                            if (row.active) return item.wireless ? "Connected now" : row.kind + ", connected"
                            if (!item.wireless) return row.kind + (last ? ", last used " + last : "")
                            if (!row.managed) return "Managed by Plasma"
                            return last ? "Last joined " + last : "Not in range"
                        }
                    }
                }
            }
            Kit.Button {
                visible: item.warning
                text: "Compare"
                surface: Kit.Theme.surfaceHover
                onClicked: root.compare = root.compare === item.prompt ? "" : item.prompt
            }
            Kit.Switch {
                visible: !item.warning
                checked: item.modelData.auto
                working: root.busy
                Accessible.name: item.modelData.name + ": " + (item.wireless ? "Join by itself" : "Connect by itself")
                onAsked: on => root.change(item.wireless ? "auto" : "bluetooth",
                                           {id: item.modelData.id, enabled: on})
            }
        }
        Kit.Button {
            visible: item.wireless && root.open === item.modelData.id && !item.warning
            Layout.leftMargin: 28
            Layout.bottomMargin: 6
            text: item.modelData.spare ? "Remove spare" : "Use as spare"
            surface: Kit.Theme.surfaceHover
            enabled: !root.busy
            onClicked: root.change("spare", {id: item.modelData.id, enabled: !item.modelData.spare})
        }
        Words {
            Layout.fillWidth: true
            visible: root.compare === item.prompt && item.warning
            text: "Router: " + (item.modelData.unknown || "") + ". Check this address with the network owner first."
            color: Kit.Theme.stateWarn
        }
        RowLayout {
            visible: root.compare === item.prompt && item.warning
            Layout.leftMargin: 28
            Kit.Button {
                text: "Connect"
                surface: Kit.Theme.surfaceHover
                enabled: !root.busy
                onClicked: root.change("connect", {id: item.modelData.id, router: item.modelData.unknown})
            }
            Kit.Button { text: "Not now"; surface: Kit.Theme.surfaceHover; onClicked: root.compare = "" }
        }
    }
    Flickable {
        id: scroll
        anchors.fill: parent
        anchors.margins: 14
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        contentWidth: width
        contentHeight: content.implicitHeight
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ColumnLayout {
            id: content
            width: scroll.width
            spacing: 10
            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 10
                Layout.rightMargin: 10
                Layout.topMargin: 2
                Layout.bottomMargin: 4
                Words {
                    text: "Connections"
                    font.pixelSize: Kit.Theme.section
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                Words {
                    text: root.dataSet.temporary ? "Nothing is saved this session" : "Saved on this stick"
                    font.pixelSize: Kit.Theme.caption
                    color: root.dataSet.temporary ? Kit.Theme.stateWarn : Kit.Theme.stateOk
                }
            }
            Words {
                Layout.fillWidth: true
                Layout.leftMargin: 10
                text: [root.message, ...root.dataSet.errors].filter(Boolean).join("\n")
                visible: !!text
                color: Kit.Theme.textSecondary
            }
            Group {
                heading: "Wi-Fi"
                hint: "Join by itself"
                Repeater { model: root.dataSet.wifi; delegate: Device { wireless: true } }
                Words {
                    Layout.fillWidth: true
                    visible: root.dataSet.wifi.length === 0
                    text: "Choose a network from the Wi-Fi icon in the bar."
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
                }
            }
            Group {
                heading: "Bluetooth"
                hint: "Connect by itself"
                Repeater { model: root.dataSet.devices; delegate: Device {} }
                Words {
                    Layout.fillWidth: true
                    Layout.bottomMargin: 4
                    text: root.dataSet.devices.length ? "Earbuds need one press the first time they meet a new computer."
                        : "No Bluetooth devices paired yet."
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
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
            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 10
                Layout.topMargin: 2
                spacing: 8
                Kit.Icon { name: "shield-check"; tint: Kit.Theme.stateOk }
                Words {
                    Layout.fillWidth: true
                    text: "Leave no trace uses none of these and saves nothing new."
                    color: Kit.Theme.textSecondary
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
