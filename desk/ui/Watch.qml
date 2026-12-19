pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Watch"
    width: Math.min(800 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(570 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(580, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(420, screen.desktopAvailableHeight - 48)
    property var dataSet: ({devices: [], network: "", token: "", mine: false, checks: false})
    property string selected: ""
    property string requested: ""
    property string token: ""
    property string note: ""
    property int revision: 0
    property bool busy: false
    property bool failed: false
    readonly property var device: dataSet.devices.find(d => d.mac === selected)

    function pick(key) {
        selected = key
        deviceName.text = device ? device.label : ""
        note = ""
    }
    function rename(scope, key) {
        token = scope
        requested = key
        show()
        raise()
        requestActivate()
        refresh()
    }
    function refresh() {
        const version = ++revision
        Kit.Theme.call("State", ["devices"], function(data) {
            if (version !== root.revision) return
            if (data.ok === false) {
                root.dataSet = {devices: [], network: "", token: "", mine: false, checks: false}
                root.failed = true
                root.note = data.message
                return
            }
            const changed = data.token !== root.dataSet.token
            root.dataSet = data
            if (root.requested && data.token === root.token && data.devices.some(d => d.mac === root.requested)) {
                root.pick(root.requested)
                deviceName.forceActiveFocus()
                deviceName.selectAll()
            } else if (changed || !root.device) {
                root.pick(data.devices.length ? data.devices[0].mac : "")
            }
            root.requested = ""
        })
    }
    function act(action, args) {
        if (busy) return
        busy = true
        note = ""
        args.token = dataSet.token
        Kit.Theme.act("devices", action, args, function(data) {
            root.busy = false
            root.failed = !data.ok
            root.note = data.message
            root.refresh()
        })
    }
    // One sentence about a device, as the pictures write details.
    function about(d) {
        if (!d) return ""
        const when = t => Qt.formatDateTime(new Date(t), "d MMM, hh:mm")
        return [d.maker && d.maker !== "Unknown" ? d.maker : "", d.name ? "Calls itself " + d.name : "",
                "First seen " + when(d.first), "Last seen " + when(d.last)].filter(x => x).join(". ") + "."
    }
    onVisibleChanged: if (visible) refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "devices" || area === "recipes")) root.refresh()
        }
    }
    component Label: Text {
        Layout.fillWidth: true
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    component Detail: Label {
        color: Kit.Theme.textSecondary
        font.pixelSize: Kit.Theme.label
    }
    component Heading: Label {
        font.weight: Font.DemiBold
        font.pixelSize: Kit.Theme.section
    }
    RowLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            color: Kit.Theme.surfaceSidebar
            Layout.fillHeight: true
            Layout.preferredWidth: Math.round(240 * Kit.Theme.scale)
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 10
                spacing: 4
                Text {
                    text: "New on this network"
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
                    leftPadding: 10
                    topPadding: 6
                    bottomPadding: 4
                }
                ListView {
                    id: devices
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: root.dataSet.devices
                    spacing: 2
                    boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: C.ScrollBar {}
                    delegate: Kit.Row {
                        required property var modelData
                        width: devices.width
                        text: modelData.title
                        detail: modelData.address + (modelData.private ? " · Private address" : "")
                        hint: Qt.formatDateTime(new Date(modelData.first), "hh:mm")
                        glyph: modelData.private ? "device-mobile" : "network"
                        selected: root.selected === modelData.mac
                        onClicked: root.pick(modelData.mac)
                    }
                    Text {
                        visible: !root.dataSet.devices.length
                        width: devices.width
                        leftPadding: 10
                        text: "None yet"
                        font.family: Kit.Theme.family
                        font.pixelSize: Kit.Theme.label
                        color: Kit.Theme.textTertiary
                    }
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 24
            spacing: 12
            RowLayout {
                spacing: 12
                ColumnLayout {
                    spacing: 4
                    Heading {
                        text: root.dataSet.network || "No single connection"
                        font.pixelSize: Kit.Theme.title
                    }
                    Detail {
                        id: permission
                        text: root.dataSet.token ? "I own this network, or have written permission to test it."
                            : "Connect to one Wi-Fi or wired network to start."
                    }
                }
                Kit.Switch {
                    visible: !!root.dataSet.token
                    checked: root.dataSet.mine
                    enabled: !root.busy
                    Accessible.name: permission.text
                    onToggled: root.act("mark", {mine: checked})
                }
            }
            Rectangle {
                Layout.fillWidth: true
                visible: !!root.dataSet.mine
                color: Kit.Theme.surfaceSidebar
                radius: 10
                implicitHeight: check.implicitHeight + 20
                RowLayout {
                    id: check
                    anchors.centerIn: parent
                    width: parent.width - 28
                    spacing: 12
                    Kit.Icon { name: "shield-check"; tint: Kit.Theme.textSecondary }
                    ColumnLayout {
                        spacing: 3
                        Label { id: extra; text: "Check my home network every 10 minutes" }
                        Detail {
                            text: root.dataSet.checking ? "Waiting for approval or replies…" :
                                "Optional. Asks nearby devices to reply. Needs administrator approval."
                        }
                    }
                    Kit.Switch {
                        checked: !!root.dataSet.checks
                        enabled: !root.busy
                        Accessible.name: extra.text
                        onToggled: root.act("checks", {enabled: checked})
                    }
                }
            }
            Detail {
                text: root.dataSet.note || root.note
                visible: !!text
                color: root.failed || root.dataSet.note ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
            }
            Detail {
                visible: !root.device && !!root.dataSet.token
                Layout.fillHeight: true
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: root.dataSet.mine ? "No devices seen yet. Watch will tell you when a new one appears." :
                    "Watch is off. Mark a network you own to see the devices this desk knows about."
            }
            Item {
                visible: !root.device && !root.dataSet.token
                Layout.fillHeight: true
            }
            Flickable {
                visible: !!root.device
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.topMargin: 8
                contentHeight: details.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar {}
                ColumnLayout {
                    id: details
                    width: parent.width - 6
                    spacing: 8
                    Heading { text: root.device?.title || "" }
                    Label {
                        text: (root.device?.address || "") + "   " + root.selected
                        font.family: Kit.Theme.mono
                        font.pixelSize: Kit.Theme.label
                        color: Kit.Theme.textSecondary
                    }
                    Detail { text: root.about(root.device) }
                    Detail { text: root.device?.hint || ""; visible: !!text }
                    Kit.Field {
                        id: deviceName
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        Layout.topMargin: 8
                        maximumLength: 60
                        placeholderText: "Give this device a name"
                        onAccepted: if (save.enabled) save.click()
                    }
                }
            }
            RowLayout {
                visible: !!root.device
                Layout.alignment: Qt.AlignRight
                spacing: 8
                Kit.Button {
                    text: "Look closer"
                    enabled: !root.busy && !!root.device
                    onClicked: root.act("look", {mac: root.selected})
                }
                Kit.Button {
                    id: save
                    text: "Save"
                    kind: "primary"
                    enabled: !root.busy && !!deviceName.text.trim() && !!root.device
                    onClicked: root.act("save", {mac: root.selected, label: deviceName.text.trim()})
                }
            }
        }
    }
}
