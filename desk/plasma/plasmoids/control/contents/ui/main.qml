pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kirigami as K
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Control centre"
    toolTipSubText: "Connections, microphone, storage and power"
    property var panel: ({controls: {}, cards: [], stick: {}})
    property bool writing: false
    property bool reading: false
    property bool again: false
    property string confirmOff: ""
    property string message: ""

    Tiger.Desk {
        id: desk
        onShowWindow: name => { if (name === "control") root.expanded = !root.expanded }
        onChanged: area => {
            if (["panel", "controls", "stick", "xray", "networks"].includes(area)) root.refresh()
        }
    }
    onExpandedChanged: {
        message = ""
        confirmOff = ""
        if (root.expanded) refresh()
    }
    function refresh() {
        if (!expanded) return
        if (reading || writing) {
            again = true
            return
        }
        reading = true
        again = false
        desk.state("panel", function(data) {
            root.reading = false
            if (data.ok === false) root.message = data.message
            else root.panel = data
            if (root.again) root.refresh()
        })
    }
    function showCommand(key, value) {
        const info = panel.controls[key]
        if (!info) return
        confirmOff = ""
        const parameter = info.values ? info.values[value] : value
        message = info.command.replace("{value}", parameter).replace("{card}", value)
            .replace("{vpn}", "VPN") + "\n" + info.explain
    }
    function choose(key, value) {
        const info = panel.controls[key]
        if (writing || !info) return
        if ((key === "power.off" || key === "power.logout") && confirmOff !== key) {
            message = info.explain + " Press " + (key === "power.off" ? "Shut down" : "Log out") + " to continue."
            confirmOff = key
            return
        }
        confirmOff = ""
        if (info.error) {
            message = info.error
            return
        }
        if (key === "stick.backup" && !panel.canBackup) {
            message = "Start this stick in Leave no trace to copy encrypted storage."
            return
        }
        writing = true
        message = ""
        const leaving = ({"power.sleep": "sleep", "power.off": "eject", "power.logout": "logout"})[key]
        desk.call(leaving ? "Act" : "Set", leaving ? ["leave", leaving, "{}"] : [key, value], function(data) {
            root.writing = false
            root.message = data.message
            if (data.ok && (key.startsWith("power.") || key === "stick.backup" || key === "networks.panel")) root.expanded = false
            else root.refresh()
        })
    }
    component Label: PC.Label {
        textFormat: Text.PlainText
        font.family: "Geist"
        font.pixelSize: Math.round(12 * desk.scale)
        elide: Text.ElideRight
        color: desk.ink
    }
    component Control: PC.Button {
        id: button
        required property string key
        readonly property var info: root.panel.controls[key] || {}
        property string argument: ""
        property bool held: false
        property bool tile: false
        // "link" for words in the accent, "button" for a filled button, as in 4.3.
        property string kind: "plain"
        readonly property bool active: info.value === "on"
        text: key === "power.off" && root.confirmOff === key ? "Shut down" : info.title || ""
        enabled: !root.writing && !!info.title
        flat: true
        focusPolicy: Qt.StrongFocus
        font.family: "Geist"
        font.pixelSize: Math.round(12 * desk.scale)
        Accessible.description: info.error || info.explain || ""
        onPressed: held = false
        onPressAndHold: {
            held = root.panel.xray === true
            if (held) root.showCommand(key, argument)
        }
        onClicked: if (!held) root.choose(key, argument)
        Keys.onPressed: event => {
            if (event.key === Qt.Key_F1 && root.panel.xray) {
                event.accepted = true
                root.showCommand(key, argument)
            }
        }
        readonly property bool power: key.startsWith("power.")
        leftPadding: kind === "link" ? 0 : power ? 6 : 10
        rightPadding: kind === "link" ? 0 : power ? 6 : 10
        contentItem: Label {
            text: button.text
            font: button.font
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: button.kind === "link" ? desk.link : button.key === "power.off" || !button.power ? desk.ink
                : desk.secondary
        }
        background: Rectangle {
            implicitHeight: Math.round((button.kind === "link" ? 18 : button.power ? 22 : 28) * desk.scale)
            radius: button.tile ? 12 : 6
            color: button.down || button.visualFocus || button.hovered || button.active
                ? desk.chosen : button.tile ? desk.raised : button.kind === "button" ? Qt.alpha(desk.ink, .1)
                : "transparent"
            Rectangle {
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - 16
                height: 2
                color: desk.accent
                visible: button.visualFocus
            }
        }
    }
    component Group: Rectangle {
        default property alias items: stack.data
        Layout.fillWidth: true
        implicitHeight: stack.implicitHeight + 20
        color: desk.raised
        radius: 10
        ColumnLayout {
            id: stack
            x: 12
            y: 10
            width: parent.width - 24
            spacing: 10
        }
    }
    compactRepresentation: PC.ToolButton {
        text: root.toolTipMainText
        display: C.AbstractButton.IconOnly
        Layout.preferredWidth: 32
        onClicked: root.expanded = !root.expanded
        contentItem: K.Icon {
            source: desk.icon("sidebar-simple")
            isMask: true
            color: desk.ink
            implicitWidth: 16
            implicitHeight: 16
        }
    }
    fullRepresentation: Flickable {
        id: view
        // 8 under the bar with every corner round, as 4.3. Plasma 6.7's layout scripts cannot ask
        // for floating popups, so the popup is asked directly.
        readonly property var popup: Window.window
        onPopupChanged: if (popup && popup.margin !== undefined) popup.margin = 8
        Layout.preferredWidth: Math.round(356 * desk.scale)
        Layout.preferredHeight: Math.min(contentHeight, Screen.height - 110)
        contentWidth: width
        contentHeight: column.implicitHeight + 4
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        ColumnLayout {
            id: column
            // With Plasma's 10 px frame, 12 from the popup's edge to the cards, as in 4.3.
            x: 6
            y: 6
            width: view.width - 12
            spacing: 10
            GridLayout {
                columns: 2
                Layout.fillWidth: true
                rowSpacing: 10
                columnSpacing: 10
                Repeater {
                    model: [{key: "wifi", icon: "wifi-high"}, {key: "bluetooth", icon: "bluetooth"},
                            {key: "vpn", icon: "shield-check"}, {key: "sound.mic", icon: "microphone"}]
                    delegate: Control {
                        id: tileButton
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.preferredWidth: 167
                        Layout.preferredHeight: Math.round(52 * desk.scale)
                        key: modelData.key
                        tile: true
                        argument: active ? "off" : "on"
                        leftPadding: 12
                        Accessible.name: text + ", " + status.text
                        contentItem: RowLayout {
                            spacing: 10
                            Rectangle {
                                Layout.preferredWidth: 28
                                Layout.preferredHeight: 28
                                radius: 14
                                color: tileButton.active ? desk.accent : Qt.alpha(desk.ink, .08)
                                K.Icon {
                                    anchors.centerIn: parent
                                    width: 16
                                    height: 16
                                    source: desk.icon(tileButton.modelData.icon)
                                    isMask: true
                                    color: tileButton.active ? desk.onAccent : desk.secondary
                                }
                            }
                            ColumnLayout {
                                spacing: 1
                                Label { Layout.fillWidth: true; text: tileButton.text }
                                Label {
                                    id: status
                                    Layout.fillWidth: true
                                    text: tileButton.info.error ? "Unavailable" : !tileButton.info.value ? "Checking…"
                                        : tileButton.active ? "On" : "Off"
                                    font.pixelSize: Math.round(11 * desk.scale)
                                    color: desk.secondary
                                }
                            }
                        }
                    }
                }
            }
            Group {
                RowLayout {
                    Label {
                        Layout.fillWidth: true
                        text: root.panel.controls["wifi.cards"]?.title || "Wi-Fi cards"
                        TapHandler { onLongPressed: if (root.panel.xray) root.showCommand("wifi.cards", "") }
                    }
                    Control { key: "networks.panel"; kind: "link"; text: "Change" }
                }
                Label {
                    Layout.fillWidth: true
                    visible: !root.panel.cards.length
                    text: root.panel.controls["wifi.cards"]?.error || (root.reading ? "Checking…" : "No Wi-Fi cards found")
                    wrapMode: Text.Wrap
                    color: desk.muted
                }
                Repeater {
                    model: root.panel.cards
                    delegate: RowLayout {
                        id: adapter
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 10
                        K.Icon {
                            source: desk.icon(adapter.modelData.listening ? "broadcast" : "wifi-high")
                            Layout.preferredWidth: 16
                            Layout.preferredHeight: 16
                            isMask: true
                            color: adapter.modelData.listening ? desk.warning : desk.ok
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Label { text: adapter.modelData.name; Layout.fillWidth: true }
                            Label {
                                Layout.fillWidth: true
                                text: adapter.modelData.text
                                color: adapter.modelData.listening ? desk.warning : desk.secondary
                                font.pixelSize: Math.round(11 * desk.scale)
                            }
                            TapHandler { onLongPressed: if (root.panel.xray) root.showCommand("wifi.cards", "") }
                        }
                        Control {
                            key: "wifi.normal"
                            argument: adapter.modelData.name
                            text: "Back to normal"
                            kind: "button"
                            visible: adapter.modelData.listening
                        }
                    }
                }
            }
            Group {
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    K.Icon {
                        source: desk.icon("usb")
                        isMask: true
                        color: root.panel.stick.saved ? desk.ok : desk.warning
                        Layout.preferredWidth: 16
                        Layout.preferredHeight: 16
                    }
                    Label { text: root.panel.stick.live ? "This stick" : "Storage"; Layout.fillWidth: true }
                    Label { text: root.panel.stick.label || ""; color: root.panel.stick.saved ? desk.ok : desk.warning }
                    TapHandler { onLongPressed: if (root.panel.xray) root.showCommand("stick.space", "") }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 6
                    radius: 3
                    color: Qt.alpha(desk.ink, .20)
                    Rectangle {
                        height: 6
                        radius: 3
                        color: desk.accent
                        width: root.panel.stick.total ? parent.width * root.panel.stick.used / root.panel.stick.total : 0
                    }
                }
                RowLayout {
                    Label {
                        Layout.fillWidth: true
                        text: root.panel.stick.usage || ""
                        color: desk.secondary
                        font.pixelSize: Math.round(11 * desk.scale)
                        TapHandler { onLongPressed: if (root.panel.xray) root.showCommand("stick.space", "") }
                    }
                    Control { key: "stick.backup"; kind: "link"; visible: !!root.panel.stick.live }
                }
            }
            Group {
                Repeater {
                    model: ["screen.brightness", "sound.volume"]
                    delegate: RowLayout {
                        id: line
                        required property string modelData
                        readonly property var info: root.panel.controls[modelData] || {}
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.round(19 * desk.scale)
                        spacing: 12
                        K.Icon {
                            Layout.preferredWidth: 16
                            Layout.preferredHeight: 16
                            source: desk.icon(line.modelData === "sound.volume" ? "speaker-high" : "sun")
                            isMask: true
                            color: desk.muted
                        }
                        Label {
                            Layout.fillWidth: true
                            visible: !!line.info.error
                            text: line.info.title + ": unavailable"
                            color: desk.secondary
                            C.ToolTip.visible: hover.hovered
                            C.ToolTip.text: line.info.error || ""
                            HoverHandler { id: hover }
                        }
                        PC.Slider {
                            id: slider
                            Layout.fillWidth: true
                            visible: !line.info.error
                            enabled: !!line.info.title && !root.writing
                            property bool held: false
                            property bool movedByUser: false
                            readonly property string amount: String(Math.round(valueAt(position)))
                            from: line.info.min || 0
                            to: line.info.max || 100
                            stepSize: line.info.step || 5
                            value: Number(line.info.value || 0)
                            snapMode: C.Slider.SnapAlways
                            Accessible.name: line.info.title || ""
                            // A 6 px bar filled in ink, as 4.3. The handle shows only while it is used.
                            background: Rectangle {
                                x: slider.leftPadding
                                y: slider.topPadding + (slider.availableHeight - height) / 2
                                width: slider.availableWidth
                                height: 6
                                radius: 3
                                color: Qt.alpha(desk.ink, .2)
                                Rectangle {
                                    width: slider.visualPosition * parent.width
                                    height: 6
                                    radius: 3
                                    color: desk.ink
                                }
                            }
                            handle: Rectangle {
                                x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
                                y: slider.topPadding + (slider.availableHeight - height) / 2
                                width: 12
                                height: 12
                                radius: 6
                                color: desk.ink
                                visible: slider.visualFocus || slider.pressed
                            }
                            C.ToolTip.visible: pressed || hovered || visualFocus
                            C.ToolTip.text: Accessible.name + " " + amount + "%"
                            Keys.onPressed: event => {
                                if (event.key === Qt.Key_F1 && root.panel.xray) {
                                    event.accepted = true
                                    root.showCommand(line.modelData, amount)
                                }
                            }
                            onMoved: {
                                if (pressed) movedByUser = true
                                else root.choose(line.modelData, amount)
                            }
                            onPressedChanged: {
                                if (pressed) {
                                    held = movedByUser = false
                                } else if (held) root.refresh()
                                else if (movedByUser) root.choose(line.modelData, amount)
                            }
                            TapHandler {
                                onLongPressed: {
                                    if (!root.panel.xray) return
                                    slider.held = true
                                    root.showCommand(line.modelData, slider.amount)
                                }
                            }
                        }
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                text: root.message
                visible: !!text
                wrapMode: Text.Wrap
                elide: Text.ElideNone
            }
            RowLayout {
                Layout.fillWidth: true
                Control { key: "power.lock" }
                Control { key: "power.sleep" }
                Control { key: "power.logout" }
                Item { Layout.fillWidth: true }
                Control { key: "power.off" }
            }
        }
    }
}
