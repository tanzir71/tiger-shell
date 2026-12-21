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
    width: Math.min(screen.width - 24, 420 * Kit.Theme.scale, 502)
    height: Math.min(screen.height - 100, content.implicitHeight + 28)
    property var dataSet: ({wifi: [], devices: [], vpns: [], errors: []})
    property var phones: []
    property string listening: ""
    readonly property bool temporary: !!dataSet.temporary
    readonly property bool empty: !dataSet.wifi.length && !dataSet.devices.length && !dataSet.vpns.length && !dataSet.wired
    readonly property bool noWifi: dataSet.hasWifi === false && !listening
    readonly property int line: Math.round(44 * Kit.Theme.scale)
    property bool busy: false
    property string message: ""
    property string compare: ""
    property string open: ""
    property int revision: 0
    function refresh() {
        const n = ++revision
        Kit.Theme.call("State", ["networks"], result => {
            if (n !== root.revision) return
            if (result.ok === false) root.message = result.message
            else root.dataSet = result
        })
        Kit.Theme.call("State", ["phone"], result => {
            if (n === root.revision) root.phones = (result.devices || []).filter(
                d => d.paired && d.reachable && d.links?.includes("lan"))
        })
        Kit.Theme.act("panel", "indicators", {}, result => {
            if (n === root.revision) root.listening = result.onlyCard || ""
        })
    }
    function reveal(pair) {
        if (!visible) show()
        compare = pair
        refresh()
        requestActivate()
    }
    function change(action, args) {
        if (busy) return
        if (action === "menu") {
            handoff.menu = args.name
            hide()
            handoff.restart()
            return
        }
        message = action === "connect" ? "Connecting…" : ""
        busy = true
        Kit.Theme.act("networks", action, args, result => {
            root.busy = false
            root.message = result.ok ? "" : result.message
            if (result.ok) root.compare = ""
            root.refresh()
        })
    }
    // Let KWin finish restoring focus before Plasma takes its popup grab.
    Timer {
        id: handoff
        property string menu
        interval: 160
        onTriggered: Kit.Theme.act("networks", "menu", {name: menu}, result => {
            if (result.ok) return
            root.show()
            root.message = result.message
        })
    }
    function describe(row, wireless) {
        const at = row.since ? " at " + row.since : ""
        if (row.error) return row.error
        if (row.unknown) return "Same name, different router"
        if (wireless) {
            if (row.active) {
                const joined = row.automatic ? "Joined by itself" : "Joined"
                return joined + at + (temporary ? ". Forgotten at shut down." : "")
            }
            if (row.otherActive) return "Connected through another profile"
            if (row.spare) return "Takes over when Wi-Fi drops"
            if (!row.managed) return "Managed by Plasma"
            return row.inRange ? "In range" : "Not in range"
        }
        if (row.active) {
            if (row.kind === "Phone" && phones.some(d => d.name === row.name)) return "Near, on Wi-Fi too"
            return "Connected" + at + (typeof row.charge === "number" ? ", " + row.charge + "%" : "")
        }
        if (row.powered === false) return "Bluetooth is off"
        if (row.auto) return "Needs one press on a new computer"
        return row.last && row.last !== "No date yet" ? "Last used " + row.last : "Paired"
    }
    onVisibleChanged: {
        message = compare = open = ""
        scroll.contentY = 0
        if (visible) refresh()
        else ++revision
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && ["networks", "phone", "panel"].includes(area)) root.refresh()
        }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    component Caption: Words {
        color: Kit.Theme.textSecondary
        font.pixelSize: Kit.Theme.caption
    }
    component Group: Rectangle {
        id: group
        required property string heading
        property string hint: ""
        default property alias items: stack.data
        Layout.fillWidth: true
        implicitHeight: Math.round(stack.implicitHeight) + 18
        radius: 12
        color: Kit.Theme.surfaceRaised
        ColumnLayout {
            id: stack
            width: group.width - 24
            x: 12
            y: 10
            spacing: 0
            RowLayout {
                Layout.fillWidth: true
                Layout.minimumHeight: Kit.Theme.caption + 3
                Layout.bottomMargin: 4
                Caption { text: group.heading; Layout.fillWidth: true }
                Caption { text: group.hint }
            }
        }
    }
    component LinkRow: C.AbstractButton {
        id: link
        required property string glyph
        property string detail: ""
        property string menu: ""
        Layout.fillWidth: true
        implicitHeight: Math.max(root.line, labels.implicitHeight + 10)
        enabled: !!menu && !root.busy
        topPadding: 0
        bottomPadding: 2
        Keys.onReturnPressed: click()
        Accessible.description: detail
        onClicked: root.change("menu", {name: menu})
        background: Rectangle {
            radius: 6
            color: link.visualFocus || link.hovered ? Kit.Theme.surfaceHover : "transparent"
        }
        contentItem: RowLayout {
            spacing: 12
            Kit.Icon {
                name: link.glyph
                tint: link.glyph === "plus" ? Kit.Theme.textSecondary : Kit.Theme.accentBase
            }
            ColumnLayout {
                id: labels
                Layout.fillWidth: true
                spacing: 1
                Words { text: link.text; font.weight: Font.Medium; Layout.fillWidth: true }
                Caption { text: link.detail; visible: !!text; Layout.fillWidth: true }
            }
            Kit.Icon { name: "caret-right"; edge: 12; visible: !!link.menu; tint: Kit.Theme.textTertiary }
        }
    }
    component Device: ColumnLayout {
        id: item
        required property var modelData
        property bool wireless: false
        readonly property bool warning: wireless && !!modelData.unknown
        readonly property string prompt: modelData.id + "/" + (modelData.unknown || "")
        readonly property bool comparing: warning && root.compare === prompt
        Layout.fillWidth: true
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            Layout.minimumHeight: root.line
            spacing: 12
            Kit.Icon {
                name: item.warning ? "warning" : item.modelData.spare || item.modelData.kind === "Phone" ? "device-mobile"
                    : item.wireless ? "wifi-high" : ({"Mouse": "mouse", "Keyboard": "keyboard", "Headset": "headphones",
                        "Headphones": "headphones"})[item.modelData.kind] || "bluetooth"
                tint: item.warning ? Kit.Theme.stateWarn : item.modelData.active || item.modelData.spare
                    ? Kit.Theme.accentBase : item.wireless ? Kit.Theme.textTertiary : Kit.Theme.textSecondary
            }
            C.AbstractButton {
                id: about
                Layout.fillWidth: true
                implicitHeight: words.implicitHeight + 10
                enabled: item.wireless && !item.warning && !root.temporary
                focusPolicy: enabled ? Qt.StrongFocus : Qt.NoFocus
                Accessible.name: item.modelData.name
                Accessible.description: enabled ? item.modelData.spare ? "Remove as spare" : "Use as spare" : detail.text
                Keys.onReturnPressed: click()
                onClicked: root.open = root.open === item.modelData.id ? "" : item.modelData.id
                background: Rectangle {
                    radius: 6
                    color: about.visualFocus || about.hovered ? Kit.Theme.surfaceHover : "transparent"
                }
                contentItem: ColumnLayout {
                    id: words
                    spacing: 1
                    Item { Layout.fillHeight: true }
                    Words { Layout.fillWidth: true; font.weight: Font.Medium; text: item.modelData.name }
                    Caption {
                        id: detail
                        Layout.fillWidth: true
                        color: item.warning || item.modelData.error ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                        text: root.describe(item.modelData, item.wireless)
                    }
                    Item { Layout.fillHeight: true }
                }
            }
            Kit.Button {
                visible: item.warning
                text: item.comparing ? "Close" : "Compare"
                surface: Qt.alpha(Kit.Theme.textPrimary, .07)
                onClicked: root.compare = item.comparing ? "" : item.prompt
            }
            Kit.Switch {
                visible: !item.warning && !root.temporary
                checked: !!item.modelData.auto
                working: root.busy
                Accessible.name: item.modelData.name + ": " + (item.wireless ? "Join by itself" : "Connect by itself")
                onAsked: on => root.change(item.wireless ? "auto" : "bluetooth",
                                           {id: item.modelData.id, enabled: on})
            }
        }
        Kit.Button {
            visible: item.wireless && root.open === item.modelData.id && !item.warning && !root.temporary
            Layout.leftMargin: 28
            Layout.bottomMargin: 6
            text: item.modelData.spare ? "Remove spare" : "Use as spare"
            surface: Kit.Theme.surfaceHover
            enabled: !root.busy
            onClicked: root.change("spare", {id: item.modelData.id, enabled: !item.modelData.spare})
        }
        RouterComparison {
            id: comparison
            visible: item.comparing
            Layout.fillWidth: true
            row: item.modelData
            busy: root.busy
            onLeave: root.compare = ""
            onJoin: root.change("connect", {id: item.modelData.id, router: item.modelData.unknown,
                                             allowOpen: comparison.downgrade})
            onVisibleChanged: if (visible) Qt.callLater(() => root.expose(comparison))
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
                Layout.leftMargin: 4
                Layout.rightMargin: 4
                Layout.topMargin: 2
                Layout.bottomMargin: 2
                Layout.minimumHeight: Kit.Theme.section + 5
                Words {
                    text: "Connections"
                    font.pixelSize: Kit.Theme.section
                    font.weight: Font.DemiBold
                    Layout.fillWidth: true
                }
                Words {
                    text: root.temporary ? "Nothing is saved" : root.empty ? "Nothing saved yet"
                        : root.dataSet.live === false ? "Saved on this computer" : "Saved on this stick"
                    color: root.temporary ? Kit.Theme.textSecondary : root.empty ? Kit.Theme.textTertiary : Kit.Theme.stateOk
                }
            }
            Words {
                Layout.fillWidth: true
                Layout.leftMargin: 4
                text: [root.message, ...root.dataSet.errors].filter(Boolean).join("\n")
                visible: !!text
                color: Kit.Theme.textSecondary
            }
            Group {
                heading: "Wired"
                visible: !!root.dataSet.wired
                LinkRow {
                    glyph: "network"
                    text: "Connected"
                    detail: root.dataSet.wired?.since ? "Since " + root.dataSet.wired.since : ""
                }
            }
            Group {
                heading: "Wi-Fi"
                visible: !root.noWifi || root.dataSet.wifi.length > 0
                hint: root.temporary ? "Only for this session" : root.dataSet.wifi.length ? "Join by itself" : ""
                RowLayout {
                    visible: !!root.listening
                    Layout.fillWidth: true
                    Layout.minimumHeight: root.line
                    Words {
                        Layout.fillWidth: true
                        color: Kit.Theme.stateWarn
                        text: "Your only Wi-Fi card is listening. Stop listening to browse."
                    }
                    Kit.Button {
                        text: "Back to normal"
                        surface: Kit.Theme.surfaceHover
                        enabled: !root.busy
                        onClicked: {
                            root.busy = true
                            Kit.Theme.call("Set", ["wifi.normal", root.listening], result => {
                                root.busy = false
                                root.message = result.ok ? "" : result.message
                                root.refresh()
                            })
                        }
                    }
                }
                Repeater { model: root.dataSet.wifi; delegate: Device { wireless: true } }
                LinkRow {
                    visible: !root.dataSet.wifi.length && !root.listening && !root.noWifi
                    glyph: "wifi-high"
                    text: "Choose a network"
                    detail: typeof root.dataSet.wifiCount === "number" ? root.dataSet.wifiCount + " in range" : ""
                    menu: "wifi"
                }
            }
            Group {
                heading: "Bluetooth"
                visible: root.dataSet.devices.length > 0 || !!root.dataSet.hasBluetooth && !root.temporary
                hint: root.dataSet.devices.length && !root.temporary ? "Connect by itself" : ""
                Repeater { model: root.dataSet.devices; delegate: Device {} }
                LinkRow {
                    visible: root.empty
                    glyph: "device-mobile"
                    text: "Pair a phone"
                    detail: "For files, typing and notices"
                    menu: "phone"
                }
                LinkRow {
                    visible: !!root.dataSet.hasBluetooth && !root.temporary
                    glyph: "plus"
                    text: "Add headphones, a keyboard or a mouse"
                    menu: "bluetooth"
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
                Layout.leftMargin: 4
                Layout.rightMargin: 4
                Layout.bottomMargin: 2
                Layout.minimumHeight: Kit.Theme.label + 4
                spacing: 8
                Kit.Icon { name: "shield-check"; edge: 14; tint: Kit.Theme.stateOk }
                Words {
                    Layout.fillWidth: true
                    text: root.temporary ? "Saved networks are locked away until you start My desk."
                        : root.noWifi ? "No Wi-Fi card here. A USB one works as soon as you plug it in."
                        : "Leave no trace uses none of these and saves nothing new."
                    color: Kit.Theme.textSecondary
                }
            }
        }
    }
    function expose(item) {
        if (!item || !visible || item === contentItem) return
        const y = item.mapToItem(content, 0, 0).y
        if (y < scroll.contentY) scroll.contentY = Math.max(0, y - 8)
        else if (y + item.height > scroll.contentY + scroll.height)
            scroll.contentY = Math.max(0, Math.min(scroll.contentHeight - scroll.height, y + item.height - scroll.height + 8))
    }
    onActiveFocusItemChanged: expose(activeFocusItem)
}
