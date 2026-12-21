pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as K
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    Plasmoid.status: radio.available ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    toolTipMainText: "Bluetooth"
    toolTipSubText: !radio.powered ? "Off" : radio.devices.find(d => d.connected)?.name || "Not connected"
    Tiger.Desk {
        id: desk
        onShowWindow: name => {
            if (name !== "connections.bluetooth" || !radio.available) return
            root.expanded = true
            if (!root.selected) root.adding = radio.powered
        }
    }
    readonly property var bridge: desk
    Radio {
        id: radio
        onPoweredChanged: if (!powered) root.back()
    }
    readonly property color secondary: desk.palette.textSecondary || desk.secondary
    readonly property color accent: desk.palette.accentBase || desk.accent
    property bool adding: false
    property string ticket: ""
    property string selected: ""
    property string mode: ""
    property string code: ""
    property string problem: ""
    property int serial: 0
    readonly property bool discovering: expanded && adding && !selected && radio.powered
    onDiscoveringChanged: radio.discover(discovering)
    readonly property var rows: radio.powered ? radio.devices.filter(d => d.paired !== adding) : []
    readonly property bool question: mode === "confirm" || mode === "approve"
    onExpandedChanged: if (!root.expanded) { back(); adding = false }
    function back() {
        ++serial
        if (ticket) desk.act("pairing", "cancel", {ticket: ticket}, () => {})
        if (!selected) adding = false
        selected = ticket = mode = code = problem = ""
    }
    function begin(row) {
        const request = ++serial
        problem = ""
        selected = row.name
        desk.act("pairing", "begin", {device: row.id}, data => {
            if (request !== root.serial) {
                if (data.ticket) desk.act("pairing", "cancel", {ticket: data.ticket}, () => {})
                return
            }
            if (data.ticket) root.ticket = data.ticket
            else { root.selected = ""; root.problem = data.message }
        })
    }
    function confirm(accept) {
        const request = ticket
        mode = "waiting"
        desk.act("pairing", "confirm", {ticket: request, accept: accept}, result => {
            if (!result.ok && request === root.ticket) root.problem = result.message
        })
    }
    Timer {
        id: poll
        property bool waiting: false
        interval: 400
        repeat: true
        running: !!root.ticket
        onTriggered: {
            if (waiting) return
            waiting = true
            const request = root.ticket
            desk.act("pairing", "check", {ticket: request}, data => {
                poll.waiting = false
                if (request !== root.ticket) return
                if (!data.ok || data.mode === "done") {
                    root.adding = false
                    root.ticket = root.code = root.selected = root.mode = ""
                    root.problem = data.message || ""
                    return
                }
                root.mode = data.mode
                root.code = data.code || ""
            })
        }
    }
    component Words: Tiger.PopupText { bridge: desk }
    component Button: Tiger.PopupButton { bridge: desk }
    compactRepresentation: Tiger.BarIcon {
        desk: root.bridge
        Layout.maximumWidth: radio.available ? implicitWidth : 0
        visible: radio.available
        glyph: !radio.powered ? "bluetooth-slash" : radio.devices.some(d => d.connected) ? "bluetooth-connected" : "bluetooth"
        hint: root.toolTipMainText + ". " + root.toolTipSubText
        onClicked: root.expanded = !root.expanded
    }
    fullRepresentation: Tiger.PopupFrame {
        id: view
        bridge: desk
        Keys.onEscapePressed: event => {
            if (root.adding || root.selected) root.back()
            else root.expanded = false
            event.accepted = true
        }
        RowLayout {
            Layout.leftMargin: 6
            Layout.rightMargin: 6
            Layout.preferredHeight: Math.round(24 * desk.scale)
            spacing: 10
            Button {
                visible: root.adding || !!root.selected
                Accessible.name: root.selected ? "Cancel pairing" : "Back to Bluetooth"
                implicitWidth: Math.round(14 * desk.scale)
                contentItem: K.Icon { source: desk.icon("arrow-left"); isMask: true; color: root.secondary }
                onClicked: root.back()
            }
            Words {
                Layout.fillWidth: true
                font.weight: Font.DemiBold
                pixels: 15
                text: root.selected || (root.adding ? "Add with Bluetooth" : "Bluetooth")
            }
            Button {
                visible: !root.adding && !root.selected
                text: radio.powered ? "Turn off" : "Turn on"
                ink: root.accent
                onClicked: radio.toggle()
            }
        }
        Rectangle {
            Layout.fillWidth: true
            color: desk.palette.surfaceRaised || desk.raised
            radius: 12
            implicitHeight: root.selected ? prompt.implicitHeight + 24 : Math.max(list.implicitHeight + 12, Math.round(50 * desk.scale))
            Column {
                id: list
                visible: !root.selected
                x: 6; y: 6; width: parent.width - 12
                Repeater {
                    model: root.rows.length
                    delegate: RowLayout {
                        id: line
                        required property int index
                        readonly property var item: root.rows[index] || {}
                        width: list.width - 16
                        x: 8
                        height: Math.round(42 * desk.scale)
                        spacing: 12
                        K.Icon {
                            source: desk.icon(({"Headphones": "headphones", "Mouse": "mouse", "Keyboard": "keyboard",
                                               "Phone": "device-mobile"})[line.item.type] || "bluetooth")
                            isMask: true
                            color: root.accent
                            Layout.preferredWidth: Math.round(16 * desk.scale)
                            Layout.preferredHeight: Layout.preferredWidth
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Words { Layout.fillWidth: true; text: line.item.name || ""; font.weight: Font.Medium }
                            Words {
                                Layout.fillWidth: true
                                text: line.item.connected ? "Connected" : line.item.type || ""
                                color: root.secondary
                                pixels: 11
                            }
                        }
                        Button {
                            text: root.adding ? "Add" : line.item.connected ? "Disconnect" : "Connect"
                            filled: true
                            Accessible.name: text + " " + line.item.name
                            onClicked: {
                                if (root.adding) root.begin(line.item)
                                else radio.connectDevice(line.item)
                            }
                        }
                    }
                }
            }
            Words {
                visible: !root.selected && !root.rows.length
                anchors.centerIn: parent
                color: root.secondary
                text: !radio.powered ? "Bluetooth is off." : root.adding ? "Looking for devices…" : "No devices paired."
            }
            ColumnLayout {
                id: prompt
                visible: !!root.selected
                x: 12; y: 12; width: parent.width - 24
                spacing: 10
                Words {
                    Layout.fillWidth: true
                    color: root.secondary
                    text: root.mode === "confirm" ? "Do the codes on both devices match?"
                          : root.mode === "approve" ? "Add this device?" : root.code ? "Type this on it, then press Enter there."
                          : "Waiting for the device…"
                }
                Words {
                    visible: !!root.code
                    font.family: "Geist Mono"
                    pixels: 20
                    font.weight: Font.Medium
                    text: root.code.length === 6 ? root.code.slice(0, 3) + " " + root.code.slice(3) : root.code
                }
                RowLayout {
                    visible: root.question
                    Button { filled: true; text: "Cancel"; onClicked: root.confirm(false) }
                    Button { filled: true; text: root.mode === "confirm" ? "They match" : "Add"; onClicked: root.confirm(true) }
                }
            }
        }
        Words {
            Layout.fillWidth: true
            Layout.leftMargin: 6
            Layout.preferredHeight: Math.round(18 * desk.scale)
            visible: !!text
            color: root.problem || radio.problem ? desk.warning : root.secondary
            text: root.problem || radio.problem || (root.code && !root.question ? "Waiting for the keyboard…"
                  : root.discovering ? "Hold its Bluetooth button until a light blinks." : "")
        }
        Button {
            Layout.leftMargin: 6
            visible: radio.powered && !root.adding && !root.selected
            ink: root.accent
            text: "Add with Bluetooth"
            onClicked: { root.problem = ""; root.adding = true }
        }
    }
}
