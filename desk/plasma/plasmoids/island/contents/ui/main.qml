pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import QtQml.Models
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import org.kde.kirigami as K
import org.kde.plasma.private.clipboard as Klipper
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Clipboard"
    toolTipSubText: message || "Find copied text on this workspace"
    property string workspace: ""
    property var entries: []
    property var rows: []
    property string message: ""
    property string query: ""
    property string selected: ""
    property int target: 0
    property int revision: 0
    property bool busy: false
    property int total: 0
    property var recipient: null
    signal focusList()
    // The island and its panel are near-black in every theme, Padma too, as in 1.1, 4.1 and 5.2 to 5.4.
    // Their words stay light to match. Measured from 4.1.
    readonly property color black: "#08080a"
    readonly property color ink: "#f4f7fa"
    readonly property color muted: "#8d8e92"
    readonly property color faint: "#6e6f73"
    readonly property color chosen: "#1c1d1f"
    readonly property color hover: "#141518"
    readonly property color pill: "#1a1b20"
    readonly property var apps: ({"org.kde.konsole": "Terminal", "konsole": "Terminal", "org.kde.dolphin": "Files",
                                  "firefox-esr": "Browser", "firefox": "Browser", "org.keepassxc.KeePassXC": "Vault",
                                  "org.kde.kate": "Kate", "code": "VS Code", "org.kde.kdeconnect.daemon": "Phone"})
    Tiger.Desk {
        id: desk
        onChanged: area => {
            if (area === "clips") root.refresh()
            if (area === "phone" && root.expanded) root.phone()
        }
        onShowWindow: name => { if (name === "clips") root.expanded = !root.expanded }
    }
    Klipper.HistoryModel { id: history }
    Instantiator {
        id: items
        model: history
        delegate: QtObject {
            required property string uuid
            required property int type
            required property int index
        }
        onObjectAdded: Qt.callLater(root.rebuild)
        onObjectRemoved: Qt.callLater(root.rebuild)
    }
    function appName(name) {
        if (!name) return "This workspace"
        if (apps[name]) return apps[name]
        const last = name.split(".").pop()
        return last.charAt(0).toUpperCase() + last.slice(1)
    }
    function kind(row) {
        if (/^https?:\/\//.test(row.text)) return "link-simple"
        if (/^[0-9a-f:\s-]{8,}$/i.test(row.text)) return "hash"
        if (appName(row.app) === "Terminal") return "terminal"
        return "file-text"
    }
    function when(seconds) {
        if (!seconds) return ""
        const date = new Date(seconds * 1000)
        return date.toDateString() === new Date().toDateString() ? Qt.formatTime(date, "hh:mm")
                                                                 : Qt.formatDate(date, "d MMM")
    }
    function phone() {
        desk.state("phone", data => {
            root.recipient = (data.devices || []).find(d => d.id === data.main && d.paired &&
                                                      d.reachable && d.permissions?.files) || null
        })
    }
    function refresh() {
        const ticket = ++revision
        desk.state("clips", function(data) {
            if (ticket !== root.revision) return
            root.entries = data.clips || []
            root.workspace = data.workspace || "Clipboard"
            if (root.expanded && !root.target) root.target = data.target || 0
            root.message = data.message || ""
            root.rebuild()
        })
    }
    function rebuild() {
        const list = []
        const filter = query.trim().toLocaleLowerCase()
        let count = 0
        for (const entry of entries) {
            if (entry.index >= items.count) continue
            const item = items.objectAt(entry.index)
            // Match the actual text UUID. Images, file lists and moved rows never become text clips.
            if (!item || item.type !== 2 || item.uuid !== entry.id) continue
            ++count
            if (!expanded) continue
            const text = history.data(history.index(item.index, 0), Qt.DisplayRole)
            if (!text || (filter && !text.toLocaleLowerCase().includes(filter))) continue
            list.push({id: entry.id, index: item.index, pinned: entry.pinned, time: entry.time || 0,
                       app: entry.app || "", line: text.length <= 4096 && !/[\r\n\t]/.test(text),
                       text: text.slice(0, 320).replace(/\s+/g, " ")})
        }
        total = count
        rows = list
        if (!list.some(row => row.id === selected)) selected = list[0]?.id || ""
    }
    function use(action, row) {
        if (busy || !row || !expanded) return
        const item = items.objectAt(row.index)
        if (!item || item.uuid !== row.id || item.type !== 2) {
            refresh()
            return
        }
        if (action === "remove") {
            history.remove(item.uuid)
            return
        }
        const args = {id: row.id}
        if (action === "send") {
            if (!recipient) return
            args.phone = recipient.id
        }
        if (action === "pin") args.pinned = !row.pinned
        if (action === "paste") {
            args.target = target
            expanded = false
        }
        busy = true
        desk.act("clips", action, args, function(result) {
            root.busy = false
            if (!result.ok) {
                root.expanded = true
                ++root.revision
                root.message = result.message
            } else if (action === "copy" || action === "put" || action === "send") root.expanded = false
        })
    }
    Component.onCompleted: refresh()
    onQueryChanged: rebuild()
    onExpandedChanged: {
        target = 0
        selected = ""
        query = ""
        rows = []
        if (root.expanded) {
            phone()
            refresh()
            Qt.callLater(root.focusList)
        }
    }
    component Glyph: K.Icon {
        property string name
        source: desk.icon(name)
        isMask: true
        color: root.muted
        implicitWidth: 14
        implicitHeight: 14
    }
    component Tool: C.AbstractButton {
        id: tool
        property string glyph
        property bool lit: false
        implicitWidth: 24
        implicitHeight: 24
        focusPolicy: Qt.NoFocus
        hoverEnabled: true
        Accessible.name: text
        C.ToolTip.text: text
        C.ToolTip.visible: hovered
        C.ToolTip.delay: 600
        background: Rectangle { radius: 6; color: tool.down || tool.hovered ? root.pill : "transparent" }
        contentItem: Item {
            Glyph {
                anchors.centerIn: parent
                name: tool.glyph
                color: tool.lit ? desk.accent : tool.hovered ? root.ink : root.muted
            }
        }
    }
    compactRepresentation: PC.ToolButton {
        id: island
        // 13 before the name, 12 between the parts and 11 after the dot, as in 4.1.
        leftPadding: 13
        rightPadding: 11
        topPadding: 0
        bottomPadding: 0
        implicitWidth: line.implicitWidth + leftPadding + rightPadding
        Layout.preferredWidth: implicitWidth
        Layout.preferredHeight: Math.min(30, Math.round(24 * desk.scale))
        Accessible.name: root.workspace + ", " + countLabel.text
        onClicked: root.expanded = !root.expanded
        background: Rectangle {
            height: Math.min(30, Math.round(24 * desk.scale))
            anchors.verticalCenter: parent.verticalCenter
            radius: height / 2
            color: island.visualFocus || island.hovered || root.expanded ? "#1d2126" : "#060708"
        }
        contentItem: RowLayout {
            id: line
            spacing: 12
            PC.Label {
                Layout.maximumWidth: 140
                text: root.workspace
                textFormat: Text.PlainText
                color: root.ink
                font.family: "Geist"
                font.pixelSize: Math.round(12 * desk.scale)
                font.weight: Font.Medium
                elide: Text.ElideRight
            }
            PC.Label {
                id: countLabel
                visible: root.total > 0
                text: !desk.showXray ? String(root.total) : root.total === 1 ? "1 clip" : root.total + " clips"
                color: "#9aa3ad"
                font.family: "Geist Mono"
                font.pixelSize: Math.round(11 * desk.scale)
            }
            Rectangle { implicitHeight: 6; implicitWidth: 6; radius: 3; color: desk.accent }
        }
    }
    // The panel of 4.1 without its shelf, which this version does not have: near-black, round at 14,
    // the workspace and search on top, then the clips. Enter pastes, Delete removes, typing searches.
    fullRepresentation: Item {
        id: panel
        readonly property real scale: desk.scale
        readonly property int shown: Math.max(1, Math.min(root.rows.length, 6))
        Layout.preferredWidth: Math.round(460 * scale)
        // The six-row context menu lives inside this Wayland popup, including for a single clip.
        Layout.preferredHeight: Math.round(Math.max(218, 81 + shown * 46 + 14) * scale)
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        readonly property int position: root.rows.findIndex(row => row.id === root.selected)
        readonly property var current: root.rows[position]
        property bool searching: false
        // Plasma's popup frame cannot be switched off, so the black reaches over its padding and
        // keeps its corners: round where Plasma draws an edge, square where it drops one at the bar.
        readonly property var popup: Window.window
        // 6 under the bar with every corner round, as 4.1. Plasma 6.7's layout scripts cannot ask
        // for floating popups, so the popup is asked directly.
        onPopupChanged: if (popup && popup.margin !== undefined) popup.margin = 6
        readonly property real padTop: popup?.topPadding ?? 0
        readonly property real padBottom: popup?.bottomPadding ?? 0
        readonly property real padLeft: popup?.leftPadding ?? 0
        readonly property real padRight: popup?.rightPadding ?? 0
        function move(delta) {
            const size = root.rows.length
            if (!size) return
            root.selected = root.rows[(position + size + delta) % size].id
            list.positionViewAtIndex(position, ListView.Contain)
        }
        Connections {
            target: root
            function onFocusList() {
                panel.searching = false
                list.forceActiveFocus()
            }
        }
        Rectangle {
            anchors.fill: parent
            anchors.topMargin: -panel.padTop
            anchors.bottomMargin: -panel.padBottom
            anchors.leftMargin: -panel.padLeft
            anchors.rightMargin: -panel.padRight
            topLeftRadius: panel.padTop > 0 && panel.padLeft > 0 ? 14 : 0
            topRightRadius: panel.padTop > 0 && panel.padRight > 0 ? 14 : 0
            bottomLeftRadius: panel.padBottom > 0 && panel.padLeft > 0 ? 14 : 0
            bottomRightRadius: panel.padBottom > 0 && panel.padRight > 0 ? 14 : 0
            color: root.black
        }
        RowLayout {
            id: header
            x: 8
            y: 12
            width: parent.width - 20
            height: 24
            spacing: 4
            Rectangle {
                visible: !panel.searching
                radius: 12
                color: root.pill
                implicitHeight: 24
                implicitWidth: place.implicitWidth + 24
                Text {
                    id: place
                    anchors.centerIn: parent
                    text: root.workspace
                    textFormat: Text.PlainText
                    color: root.ink
                    font.family: "Geist"
                    font.pixelSize: Math.round(13 * panel.scale)
                    font.weight: Font.Medium
                }
            }
            Rectangle {
                visible: panel.searching
                Layout.fillWidth: true
                implicitHeight: 24
                radius: 12
                color: root.pill
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 10
                    anchors.rightMargin: 10
                    spacing: 8
                    Glyph { name: "magnifying-glass" }
                    TextInput {
                        id: search
                        Layout.fillWidth: true
                        text: root.query
                        color: root.ink
                        selectionColor: desk.accent
                        font.family: "Geist"
                        font.pixelSize: Math.round(13 * panel.scale)
                        clip: true
                        onTextEdited: root.query = text
                        onAccepted: root.use("paste", panel.current)
                        Keys.onUpPressed: panel.move(-1)
                        Keys.onDownPressed: panel.move(1)
                        Keys.onEscapePressed: {
                            root.query = ""
                            panel.searching = false
                            list.forceActiveFocus()
                        }
                        Text {
                            visible: !search.text
                            text: "Search copied text"
                            color: root.faint
                            font: search.font
                        }
                    }
                }
            }
            Item { Layout.fillWidth: true; visible: !panel.searching }
            Tool {
                text: "Search"
                glyph: "magnifying-glass"
                visible: !panel.searching
                onClicked: {
                    panel.searching = true
                    search.forceActiveFocus()
                }
            }
            Tool {
                text: panel.current?.pinned ? "Unpin" : "Pin"
                glyph: "push-pin"
                lit: !!panel.current?.pinned
                enabled: !!panel.current && !root.busy
                onClicked: root.use("pin", panel.current)
            }
        }
        RowLayout {
            x: 12
            y: 57
            width: parent.width - 24
            Text {
                Layout.fillWidth: true
                text: "Copied"
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.muted
                font.family: "Geist"
                font.pixelSize: Math.round(12 * panel.scale)
            }
            Text {
                text: "Super V"
                color: root.muted
                font.family: "Geist Mono"
                font.pixelSize: Math.round(11 * panel.scale)
            }
        }
        Tiger.ActionMenu {
            id: actionsMenu
            edge: 236
            textScale: panel.scale
            K.Theme.inherit: false
            K.Theme.colorSet: K.Theme.Tooltip
            paper: K.Theme.backgroundColor
            ink: desk.ink
            muted: desk.muted
            accent: desk.accent
            onAccent: desk.onAccent
            property var clipRow: null
            actions: [
                {id: "paste", label: "Paste", key: "Enter", disabled: !root.target},
                {id: "copy", label: "Copy", key: "Ctrl C"},
                ...(clipRow?.line ? [{id: "put", label: "Put in Terminal"}] : []),
                {id: "pin", label: clipRow?.pinned ? "Unpin" : "Pin", key: "Ctrl P", divider: true},
                ...(root.recipient ? [{id: "send", label: "Send to " + root.recipient.name}] : []),
                {id: "remove", label: "Remove", key: "Del", divider: true}
            ]
            onChosen: action => root.use(action, clipRow)
            function showFor(row, point) {
                clipRow = row
                root.selected = row.id
                popup(panel, point.x, point.y)
            }
        }
        ListView {
            id: list
            x: 10
            y: 81
            width: parent.width - 20
            height: parent.height - y - 14
            clip: true
            spacing: 2
            model: root.rows
            boundsBehavior: Flickable.StopAtBounds
            currentIndex: panel.position
            keyNavigationEnabled: false
            Accessible.name: "Copied on " + root.workspace
            Accessible.description: "Enter pastes. Delete removes. Type to search."
            Keys.onUpPressed: panel.move(-1)
            Keys.onDownPressed: panel.move(1)
            Keys.onDeletePressed: root.use("remove", panel.current)
            Keys.onReturnPressed: root.use("paste", panel.current)
            Keys.onEscapePressed: root.expanded = false
            Keys.onPressed: event => {
                if (event.key === Qt.Key_Menu && panel.current) {
                    actionsMenu.showFor(panel.current, list.currentItem.mapToItem(panel, 40, 22))
                    event.accepted = true
                } else if (event.modifiers & Qt.ControlModifier && [Qt.Key_C, Qt.Key_P].includes(event.key)) {
                    root.use(event.key === Qt.Key_C ? "copy" : "pin", panel.current)
                    event.accepted = true
                } else if (event.text.length === 1 && event.text >= " " && !(event.modifiers & (Qt.ControlModifier | Qt.AltModifier))) {
                    panel.searching = true
                    root.query += event.text
                    search.forceActiveFocus()
                    event.accepted = true
                }
            }
            C.ScrollBar.vertical: C.ScrollBar {}
            delegate: C.AbstractButton {
                id: clip
                required property var modelData
                readonly property bool chosen: root.selected === modelData.id
                readonly property string glyph: root.kind(modelData)
                width: list.width
                height: 44
                focusPolicy: Qt.NoFocus
                hoverEnabled: true
                Accessible.name: modelData.text
                Accessible.description: root.appName(modelData.app) + (modelData.pinned ? ", pinned" : "")
                onClicked: {
                    root.selected = modelData.id
                    list.forceActiveFocus()
                }
                onDoubleClicked: root.use("paste", modelData)
                TapHandler {
                    acceptedButtons: Qt.RightButton
                    onTapped: point => actionsMenu.showFor(clip.modelData, clip.mapToItem(panel, point.position))
                }
                background: Rectangle {
                    radius: 8
                    color: clip.chosen ? root.chosen : clip.hovered ? root.hover : "transparent"
                }
                contentItem: Item {
                    Glyph {
                        x: 12
                        anchors.verticalCenter: parent.verticalCenter
                        name: clip.glyph
                    }
                    Column {
                        x: 39
                        width: parent.width - x - (actions.visible ? actions.width : stamp.implicitWidth) - 24
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Text {
                            width: parent.width
                            text: clip.modelData.text
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: root.ink
                            font.family: clip.glyph === "terminal" || clip.glyph === "hash" ? "Geist Mono" : "Geist"
                            font.pixelSize: Math.round(13 * panel.scale)
                        }
                        Text {
                            width: parent.width
                            text: root.appName(clip.modelData.app)
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: root.muted
                            font.family: "Geist"
                            font.pixelSize: Math.round(11 * panel.scale)
                        }
                    }
                    Text {
                        id: stamp
                        visible: !actions.visible
                        anchors.right: parent.right
                        anchors.rightMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        text: root.when(clip.modelData.time)
                        color: root.faint
                        font.family: "Geist Mono"
                        font.pixelSize: Math.round(11 * panel.scale)
                    }
                    Glyph {
                        visible: clip.modelData.pinned && !actions.visible
                        anchors.right: stamp.left
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        name: "push-pin"
                        color: desk.accent
                    }
                    Row {
                        id: actions
                        visible: clip.hovered
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Tool {
                            text: clip.modelData.pinned ? "Unpin" : "Pin"
                            glyph: "push-pin"
                            lit: clip.modelData.pinned
                            onClicked: root.use("pin", clip.modelData)
                        }
                        Tool { text: "Copy"; glyph: "copy"; onClicked: root.use("copy", clip.modelData) }
                        Tool { text: "Remove"; glyph: "trash"; onClicked: root.use("remove", clip.modelData) }
                    }
                }
            }
            Text {
                anchors.centerIn: parent
                width: parent.width - 40
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                visible: !list.count
                text: root.query ? "No clips match" : root.message || "Nothing copied on this workspace yet"
                color: root.muted
                font.family: "Geist"
                font.pixelSize: Math.round(12 * panel.scale)
            }
        }
    }
}
