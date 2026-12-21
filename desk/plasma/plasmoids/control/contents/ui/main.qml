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
    property var panel: ({controls: {}, tiles: [], cards: [], sliders: [], stick: {}})
    property bool writing: false
    property bool reading: false
    property bool again: false
    property bool confirming: false
    property var phone: ({})
    readonly property var paired: (phone.devices || []).find(d => d.main && d.paired)
    property bool soundPage: false
    Outputs {
        id: outputs
        onRowsChanged: if (!rows.length) root.soundPage = false
    }
    property string message: ""
    property var waiting: ({})
    property var failed: ({})
    property int generation: 0
    readonly property var storage: panel.stick
    readonly property bool eject: storage.live === true && storage.saved === true
    readonly property string leaveTitle: eject ? "Save and eject" : "Shut down"
    readonly property bool large: desk.scale >= 1.3
    readonly property int inset: large ? 14 : 12
    readonly property int glyph: large ? 20 : 16
    readonly property color ink: desk.palette.textPrimary || desk.ink
    readonly property color secondary: desk.palette.textSecondary || desk.secondary
    readonly property color accent: desk.palette.accentBase || desk.accent
    readonly property color raised: desk.palette.surfaceRaised || desk.raised
    // The solid theme swatches are mixed on the window. Here they sit on a raised card.
    readonly property color hover: Qt.tint(raised, Qt.alpha(ink, .08))
    readonly property color track: Qt.tint(raised, Qt.alpha(ink, .20))
    readonly property color warn: desk.palette.stateWarn || desk.warning
    readonly property color ok: desk.palette.stateOk || desk.ok

    Tiger.Desk {
        id: desk
        onShowWindow: name => { if (name === "control") root.expanded = !root.expanded }
        onChanged: area => {
            if (["panel", "controls", "stick", "xray", "networks", "phone"].includes(area)) root.refresh()
        }
    }
    onExpandedChanged: {
        ++generation
        message = ""
        confirming = false
        soundPage = false
        waiting = ({})
        failed = ({})
        if (root.expanded) refresh()
    }
    // A successful Set reports that the request was accepted. Wait for the radio itself.
    Timer {
        interval: 500
        repeat: true
        running: root.expanded && Object.keys(root.waiting).length > 0
        onTriggered: {
            root.checkRadios()
            root.refresh()
        }
    }
    function checkRadios() {
        const pending = Object.assign({}, waiting)
        const errors = Object.assign({}, failed)
        for (const key of Object.keys(pending).concat(Object.keys(errors))) {
            const tile = panel.tiles.find(t => t.key === key)
            if (!tile || tile.active) {
                delete pending[key]
                delete errors[key]
            } else if (pending[key] && Date.now() >= pending[key].until) {
                errors[key] = {title: tile.title, reason: panel.blocked?.[key] || "",
                               detail: pending[key].error || "Check the adapter in Connections and try again."}
                delete pending[key]
            }
        }
        waiting = pending
        failed = errors
    }
    function refresh() {
        if (!expanded) return
        if (reading) {
            again = true
            return
        }
        reading = true
        again = false
        desk.state("phone", data => { root.phone = data.ok === false ? {} : data })
        desk.state("panel", function(data) {
            root.reading = false
            if (data.ok === false) root.message = data.message
            else {
                if (root.confirming && root.eject !== (data.stick.live && data.stick.saved)) root.confirming = false
                root.panel = data
                root.checkRadios()
            }
            if (root.again) root.refresh()
        })
    }
    function showCommand(key, value) {
        const info = panel.controls[key]
        if (!info?.command) return
        confirming = false
        const parameter = info.values ? info.values[value] : value
        message = info.command.replace("{value}", parameter).replace("{card}", value)
            .replace("{vpn}", "VPN") + "\n" + info.explain
    }
    function choose(key, value) {
        if (key === "cancel") { confirming = false; return }
        if (key === "why" || writing || waiting[key]) return
        if (key === "power.off" && !confirming) {
            confirming = true
            return
        }
        confirming = false
        message = ""
        const ticket = generation
        if ((key === "wifi" || key === "bluetooth") && value === "on") {
            const request = {until: Date.now() + 10000}
            const pending = Object.assign({}, waiting)
            const errors = Object.assign({}, failed)
            pending[key] = request
            delete errors[key]
            waiting = pending
            failed = errors
            desk.call("Set", [key, value], data => {
                if (ticket !== root.generation || root.waiting[key] !== request) return
                if (!data.ok) request.error = data.message
                root.refresh()
            })
            return
        }
        writing = true
        const leaving = ({"power.lock": "lock", "power.sleep": "sleep", "power.off": eject ? "eject" : "off"})[key]
        desk.call(leaving ? "Act" : "Set", leaving ? ["leave", leaving, "{}"] : [key, value], function(data) {
            root.writing = false
            if (ticket !== root.generation) return
            if (!data.ok) root.message = data.message || "Try again."
            if (data.ok && (leaving || key === "stick.backup" || key === "networks.panel")) root.expanded = false
            else root.refresh()
        })
    }
    component Label: PC.Label {
        property int pixels: 12
        textFormat: Text.PlainText
        font.family: "Geist"
        font.pixelSize: desk.grow(pixels)
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        color: root.ink
    }
    component Symbol: K.Icon {
        required property string glyphName
        source: desk.icon(glyphName)
        isMask: true
        color: root.secondary
        Layout.preferredWidth: root.glyph
        Layout.preferredHeight: root.glyph
    }
    component Control: C.AbstractButton {
        id: button
        required property string key
        readonly property var info: root.panel.controls[key] || {}
        property string argument: ""
        property bool held: false
        property string kind: "plain"
        property bool active: false
        text: info.title || ""
        enabled: !root.writing
        focusPolicy: Qt.StrongFocus
        Accessible.description: info.explain || ""
        onPressed: held = false
        onPressAndHold: {
            held = root.panel.xray === true && !!info.command
            if (held) root.showCommand(key, argument)
        }
        onClicked: if (!held) root.choose(key, argument)
        Keys.onPressed: event => {
            if (event.key === Qt.Key_F1 && root.panel.xray && info.command) {
                event.accepted = true
                root.showCommand(key, argument)
            }
        }
        implicitWidth: implicitContentWidth + leftPadding + rightPadding
        horizontalPadding: kind === "link" ? 0 : kind === "plain" ? 4 : 12
        verticalPadding: 0
        implicitHeight: Math.round((kind === "link" ? 16 : 28) * desk.scale)
        contentItem: Label {
            text: button.text
            font.weight: button.key === "power.off" && button.kind === "plain" ? Font.Medium : Font.Normal
            horizontalAlignment: Text.AlignHCenter
            color: button.kind === "link" ? root.accent : button.kind === "confirm" ? desk.palette.accentOn || desk.onAccent
                : button.kind === "plain" && button.key !== "power.off" ? root.secondary : root.ink
        }
        background: Rectangle {
            radius: button.kind === "tile" ? 12 : 6
            border.width: button.visualFocus ? 2 : 0
            border.color: root.accent
            color: button.kind === "confirm" ? root.accent : button.down || button.hovered || button.kind === "button"
                ? root.hover : button.active ? desk.palette.accentSoft || desk.chosen
                : ["tile", "cancel"].includes(button.kind) ? root.raised : "transparent"
        }
    }
    component Group: Rectangle {
        Layout.fillWidth: true
        color: root.raised
        radius: 12
    }
    compactRepresentation: PC.ToolButton {
        text: root.toolTipMainText
        display: C.AbstractButton.IconOnly
        Layout.preferredWidth: 32
        onClicked: root.expanded = !root.expanded
        contentItem: Symbol { glyphName: "sidebar-simple"; color: root.ink; implicitWidth: 16; implicitHeight: 16 }
    }
    fullRepresentation: Item {
        id: view
        readonly property var popup: Window.window
        onPopupChanged: {
            if (!popup || popup.margin === undefined) return
            popup.margin = 8
            // KWin uses this title to keep Plasma's notices clear of this popup alone.
            popup.title = "Tiger Shell Control Centre"
        }
        readonly property real padTop: popup?.topPadding ?? 0
        readonly property real padBottom: popup?.bottomPadding ?? 0
        readonly property real padLeft: popup?.leftPadding ?? 0
        readonly property real padRight: popup?.rightPadding ?? 0
        readonly property int popupWidth: desk.popupWidth
        readonly property int popupHeight: root.soundPage ? Math.min(Screen.height - 92, 40 + desk.grow(34) + outputs.rows.length * desk.grow(42))
            : root.confirming ? Math.max(desk.grow(134), question.implicitHeight + 40)
            : Math.min(Screen.height - (root.large ? 92 : 80),
                       Math.max(110, 14 + groups.implicitHeight + foot.height + (root.large ? 68 : 0)))
        Layout.preferredWidth: popupWidth - padLeft - padRight
        // The first asynchronous snapshot may arrive during Plasma's initial
        // size negotiation. Apply the new hints after that layout pass.
        property int measuredHeight: 110
        onPopupHeightChanged: settle.restart()
        Timer {
            id: settle
            interval: 16
            onTriggered: {
                view.measuredHeight = view.popupHeight
                verifySize.restart()
            }
        }
        // Plasma may restore its saved size after accepting the hints for the
        // first frame. Only resize our own popup, never the containing panel.
        Timer {
            id: verifySize
            interval: 100
            onTriggered: {
                const win = view.popup
                if (root.expanded && win?.visible && win.title === "Tiger Shell Control Centre"
                        && Math.abs(win.height - view.popupHeight) > 2)
                    win.height = view.popupHeight
            }
        }
        Layout.preferredHeight: measuredHeight - padTop - padBottom
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumWidth: Layout.preferredWidth
        Layout.maximumHeight: Layout.preferredHeight
        Keys.onEscapePressed: event => {
            if (root.soundPage) root.soundPage = false
            else if (root.confirming) root.confirming = false
            else if (root.message) root.message = ""
            else root.expanded = false
            event.accepted = true
        }
        Connections {
            target: root
            function onConfirmingChanged() {
                if (root.confirming) cancel.forceActiveFocus()
                else if (root.expanded) power.forceActiveFocus()
            }
            function onExpandedChanged() {
                if (root.expanded) { scroller.contentY = 0; view.forceActiveFocus(); settle.restart() }
            }
        }
        Rectangle {
            x: -view.padLeft
            y: -view.padTop
            width: view.popupWidth
            height: view.popupHeight
            // Plasma can keep the previous frame until the next opening after a theme change.
            color: desk.palette.surfaceMenu || K.Theme.backgroundColor
            radius: 14
            Item {
                anchors.fill: parent
                anchors.margins: 14
                visible: root.soundPage
                Tiger.PopupButton {
                    id: soundBack
                    bridge: desk
                    x: 6
                    width: parent.width - 12
                    height: desk.grow(24)
                    Accessible.name: "Back to Control Centre"
                    onClicked: root.soundPage = false
                    contentItem: RowLayout {
                        spacing: 10
                        Symbol { glyphName: "arrow-left"; Layout.preferredWidth: desk.grow(14) }
                        Label { text: "Sound"; pixels: 15; font.weight: Font.DemiBold; Layout.fillWidth: true }
                    }
                }
                Group {
                    y: desk.grow(34)
                    width: parent.width
                    height: parent.height - y
                    ListView {
                        anchors.fill: parent
                        anchors.margins: 6
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        model: outputs.rows.length
                        C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
                        delegate: Tiger.PopupButton {
                            id: output
                            required property int index
                            readonly property var item: outputs.rows[index] || {}
                            width: ListView.view.width
                            height: desk.grow(42)
                            horizontalPadding: 8
                            bridge: desk
                            filled: !!item.active
                            Accessible.name: (item.name || "") + (item.active ? ", selected" : "")
                            onClicked: outputs.select(item)
                            contentItem: RowLayout {
                                spacing: 12
                                Symbol {
                                    glyphName: output.item.glyph || "speaker-high"
                                    color: output.item.active ? root.accent : root.secondary
                                }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Label { Layout.fillWidth: true; text: output.item.name || ""; font.weight: Font.Medium }
                                    Label { Layout.fillWidth: true; text: output.item.hint || ""; visible: !!text; pixels: 11; color: root.secondary }
                                }
                                Symbol { visible: !!output.item.active; glyphName: "check"; color: root.accent }
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                id: question
                visible: root.confirming
                x: 20
                y: 20
                width: parent.width - 40
                spacing: 4
                Label { text: root.leaveTitle; font.weight: Font.DemiBold; pixels: 15 }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    elide: Text.ElideNone
                    color: root.secondary
                    text: "Open windows close first. An app with unsaved work asks you before it does."
                }
                RowLayout {
                    Layout.topMargin: 8
                    spacing: 6
                    Control { key: "power.off"; kind: "confirm"; text: root.leaveTitle }
                    Control { id: cancel; key: "cancel"; kind: "cancel"; text: "Not now" }
                }
            }
            Flickable {
                id: scroller
                visible: !root.confirming && !root.soundPage
                width: parent.width
                height: parent.height - foot.height
                contentWidth: width
                contentHeight: groups.implicitHeight + 14
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
                ColumnLayout {
                    id: groups
                    x: 14
                    y: 14
                    width: parent.width - 28
                    spacing: 10
                    Label {
                        visible: !!text
                        text: root.message
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        elide: Text.ElideNone
                        onTextChanged: if (text) scroller.contentY = 0
                    }
                    GridLayout {
                        visible: root.panel.tiles.length > 0
                        Layout.fillWidth: true
                        columns: 2
                        columnSpacing: 10
                        rowSpacing: 10
                        Repeater {
                            model: root.panel.tiles.length
                            delegate: Control {
                                id: tile
                                required property int index
                                readonly property var entry: root.panel.tiles[index] || {}
                                readonly property var failure: root.failed[key]
                                readonly property bool pending: !!root.waiting[key]
                                Layout.preferredWidth: (groups.width - 10) / 2
                                Layout.preferredHeight: Math.round(52 + (desk.scale - 1) * 32)
                                key: entry.key || ""
                                text: entry.title || ""
                                active: entry.active === true && key !== "sound.mic"
                                kind: "tile"
                                argument: key === "networks.panel" ? "" : entry.active ? "off" : "on"
                                Accessible.name: text + ", " + status.text
                                contentItem: RowLayout {
                                    spacing: 10
                                    Rectangle {
                                        Layout.preferredWidth: root.large ? 36 : 28
                                        Layout.preferredHeight: Layout.preferredWidth
                                        radius: width / 2
                                        color: tile.active ? root.accent : root.hover
                                        Symbol {
                                            anchors.centerIn: parent
                                            width: root.large ? 18 : 14
                                            height: width
                                            glyphName: tile.key === "bluetooth" && tile.pending ? "bluetooth" : tile.entry.icon || ""
                                            color: tile.active ? desk.palette.accentOn || desk.onAccent : root.secondary
                                        }
                                    }
                                    ColumnLayout {
                                        spacing: 1
                                        Label { Layout.fillWidth: true; text: tile.text; font.weight: Font.Medium }
                                        Label {
                                            id: status
                                            Layout.fillWidth: true
                                            pixels: 11
                                            text: tile.pending ? "Turning on…" :
                                                tile.key === "bluetooth" && tile.active && !root.phone.link &&
                                                tile.entry.subtitle === root.phone.savedName ? "On" : !tile.failure ? tile.entry.subtitle || ""
                                                : tile.failure.reason === "hard" ? "Blocked by a switch" : "Could not turn on"
                                            color: tile.failure ? root.warn : root.secondary
                                            C.ToolTip.visible: truncated && (tile.hovered || tile.visualFocus)
                                            C.ToolTip.text: text
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Group {
                        visible: root.phone.pairedOnce === true
                        implicitHeight: desk.grow(55)
                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 12
                            spacing: 10
                            Symbol { glyphName: "device-mobile"; color: root.secondary }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Label { text: "Phone link"; font.weight: Font.Medium }
                                Label {
                                    Layout.fillWidth: true
                                    pixels: 11
                                    color: root.secondary
                                    text: !root.phone.link ? "Off" : root.paired ?
                                        root.paired.name + (root.paired.battery != null ? ", " + root.paired.battery + "%" : "") : "On"
                                }
                            }
                            C.Switch {
                                checked: root.phone.link === true
                                checkable: false
                                padding: 0
                                enabled: !root.writing
                                Accessible.name: "Phone link"
                                onClicked: root.choose("phone.link", checked ? "off" : "on")
                                indicator: Rectangle {
                                    implicitWidth: 30; implicitHeight: 18; radius: 9
                                    color: root.phone.link ? root.accent : root.track
                                    Rectangle {
                                        x: root.phone.link ? 14 : 2; y: 2
                                        width: 14; height: 14; radius: 7
                                        color: root.phone.link ? desk.palette.accentOn || desk.onAccent : root.ink
                                    }
                                }
                            }
                        }
                    }
                    Repeater {
                        model: Object.keys(root.failed)
                        delegate: Group {
                            id: warning
                            required property string modelData
                            readonly property var error: root.failed[modelData] || {}
                            implicitHeight: issue.implicitHeight + 24
                            ColumnLayout {
                                id: issue
                                x: 12; y: 12; width: parent.width - 24
                                spacing: 10
                                Label {
                                    Layout.fillWidth: true
                                    text: warning.error.reason === "hard" ? "A switch or key on this computer turns "
                                          + warning.error.title + " off. Press it, then try again."
                                          : warning.error.reason === "soft" ? warning.error.title + " is switched off in software. Check airplane mode, then try again."
                                          : warning.error.detail || ""
                                    color: root.secondary
                                    wrapMode: Text.Wrap
                                    elide: Text.ElideNone
                                }
                                RowLayout {
                                    spacing: 14
                                    Control { key: warning.modelData; argument: "on"; text: "Try again"; kind: "button" }
                                    Control {
                                        key: "why"
                                        kind: "link"
                                        text: "What is blocking it?"
                                        onClicked: root.message = warning.error.reason === "hard"
                                            ? "rfkill reports a hardware block. Software cannot override a physical switch."
                                            : warning.error.reason === "soft" ? "rfkill reports a software block. A desktop or airplane mode setting can turn the radio off."
                                            : "rfkill reports no block. Check the adapter in Connections."
                                    }
                                }
                            }
                        }
                    }
                    Group {
                        visible: root.panel.cards.length > 0
                        implicitHeight: adapters.implicitHeight + root.inset * 2
                        ColumnLayout {
                            id: adapters
                            x: root.inset; y: x; width: parent.width - x * 2
                            spacing: 10
                            RowLayout {
                                Layout.preferredHeight: root.large ? 24 : 16
                                Label { text: "Wi-Fi cards"; font.weight: Font.Medium; Layout.fillWidth: true }
                                Control { key: "networks.panel"; text: "Change"; kind: "link" }
                            }
                            Repeater {
                                model: root.panel.cards.length
                                delegate: RowLayout {
                                    id: adapter
                                    required property int index
                                    readonly property var item: root.panel.cards[index] || {}
                                    readonly property bool inlineStatus: root.large && !item.listening
                                    Layout.preferredHeight: inlineStatus ? 24 : desk.grow(31)
                                    spacing: 10
                                    Symbol {
                                        glyphName: adapter.item.label === "USB adapter" ? "broadcast" : "wifi-high"
                                        color: adapter.item.listening ? root.warn : adapter.item.text === "Online" ? root.ok : root.secondary
                                    }
                                    GridLayout {
                                        Layout.fillWidth: true
                                        columns: adapter.inlineStatus ? 2 : 1
                                        rowSpacing: 1
                                        Label { Layout.fillWidth: true; text: adapter.item.label || "" }
                                        Label {
                                            text: adapter.item.text || ""
                                            pixels: 11
                                            color: adapter.item.listening ? root.warn : root.secondary
                                        }
                                    }
                                    Control {
                                        visible: adapter.item.listening === true
                                        key: "wifi.normal"
                                        argument: adapter.item.name || ""
                                        text: "Back to normal"
                                        kind: "button"
                                    }
                                }
                            }
                        }
                    }
                    Group {
                        visible: !root.storage.saved && !!root.storage.label
                        implicitHeight: Math.max(55, notice.implicitHeight + 24)
                        RowLayout {
                            id: notice
                            x: root.inset; y: 12; width: parent.width - x * 2
                            spacing: 10
                            Symbol { glyphName: root.storage.mode === "Touch nothing" ? "fingerprint" : "eye-slash" }
                            ColumnLayout {
                                spacing: 1
                                Label { text: root.storage.label || ""; font.weight: Font.Medium }
                                Label {
                                    Layout.fillWidth: true
                                    text: root.storage.note || (!root.storage.live || root.storage.missing
                                        ? root.storage.usage : "Nothing here is kept after you shut down.") || ""
                                    pixels: 11
                                    color: root.secondary
                                    wrapMode: Text.Wrap
                                    elide: Text.ElideNone
                                }
                            }
                        }
                    }
                    Group {
                        id: space
                        visible: root.storage.saved === true
                        readonly property bool low: !!root.storage.low
                        implicitHeight: Math.round((root.storage.live ? 80 : 78) + 40 * (desk.scale - 1))
                        ColumnLayout {
                            x: root.inset; y: x; width: parent.width - x * 2; height: parent.height - y * 2
                            spacing: 0
                            RowLayout {
                                spacing: 8
                                Symbol {
                                    glyphName: root.storage.live ? "usb" : "hard-drives"
                                    color: space.low ? root.warn : root.storage.live ? root.ok : root.secondary
                                }
                                Label {
                                    Layout.fillWidth: true
                                    text: root.storage.live ? "This stick" : "This computer"
                                    font.weight: Font.Medium
                                }
                                Label {
                                    text: space.low ? root.storage.freeLabel : !root.storage.live ? ""
                                        : root.storage.encrypted && !root.large ? "Saved and locked" : "Saved"
                                    color: space.low ? root.warn : root.ok
                                }
                            }
                            Item { Layout.fillHeight: true }
                            Rectangle {
                                Layout.fillWidth: true
                                implicitHeight: 4
                                radius: 2
                                color: root.track
                                Rectangle {
                                    width: root.storage.total ? parent.width * root.storage.used / root.storage.total : 0
                                    height: 4
                                    radius: 2
                                    color: space.low ? root.warn : root.accent
                                }
                            }
                            Item { Layout.fillHeight: true }
                            RowLayout {
                                Label {
                                    Layout.fillWidth: true
                                    pixels: 11
                                    color: root.secondary
                                    text: root.storage.usage || ""
                                }
                                Control {
                                    visible: root.panel.canBackup === true || space.low
                                    key: "stick.backup"
                                    text: space.low ? "Make room" : "Make a copy"
                                    kind: "link"
                                }
                            }
                        }
                    }
                    Playback { Layout.fillWidth: true; bridge: desk }
                    Group {
                        visible: root.panel.sliders.length > 0
                        implicitHeight: ranges.implicitHeight + 24
                        ColumnLayout {
                            id: ranges
                            x: root.inset; y: 12; width: parent.width - x * 2
                            spacing: root.large ? 6 : 10
                            Repeater {
                                model: root.panel.sliders.length
                                delegate: RowLayout {
                                    id: line
                                    required property int index
                                    readonly property string modelData: root.panel.sliders[index] || ""
                                    readonly property var info: root.panel.controls[modelData] || {}
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: root.large ? 32 : 20
                                    spacing: root.large ? 14 : 12
                                    Symbol { glyphName: line.modelData === "screen.brightness" ? "sun" : "speaker-high" }
                                    PC.Slider {
                                        id: slider
                                        Layout.fillWidth: true
                                        horizontalPadding: 0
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
                                            height: root.large ? 8 : 6
                                            radius: 3
                                            color: root.track
                                            Rectangle {
                                                width: slider.visualPosition * parent.width
                                                height: root.large ? 8 : 6
                                                radius: 3
                                                color: root.ink
                                            }
                                        }
                                        handle: Rectangle {
                                            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
                                            y: slider.topPadding + (slider.availableHeight - height) / 2
                                            width: 12
                                            height: 12
                                            radius: 6
                                            color: root.ink
                                            visible: slider.visualFocus || slider.pressed || slider.hovered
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
                                    Tiger.PopupButton {
                                        visible: line.modelData === "sound.volume" && outputs.rows.length > 0
                                        bridge: desk
                                        implicitWidth: desk.grow(16, 20)
                                        implicitHeight: implicitWidth
                                        Accessible.name: "Sound output"
                                        contentItem: Symbol { glyphName: "caret-right" }
                                        onClicked: { root.soundPage = true; soundBack.forceActiveFocus() }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Item {
                id: foot
                anchors.bottom: parent.bottom
                width: parent.width
                height: root.large ? 55 : 42
                visible: !root.confirming && !root.soundPage
                Rectangle {
                    visible: root.large || scroller.contentHeight > scroller.height
                    width: parent.width
                    height: 1
                    color: desk.palette.lineHairline || root.track
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: root.large ? 16 : 14
                    anchors.rightMargin: anchors.leftMargin
                    spacing: root.large ? 10 : 8
                    Control { key: "power.lock"; text: "Lock" }
                    Control { key: "power.sleep"; text: "Sleep" }
                    Item { Layout.fillWidth: true }
                    Control { id: power; key: "power.off"; text: root.leaveTitle }
                }
            }
        }
    }
}
