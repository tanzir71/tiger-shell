pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window
import QtQml.Models
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PC
import org.kde.kirigami as K
import org.kde.plasma.private.clipboard as Klipper
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    property bool linked: false
    property bool offline: false
    property bool every: false
    property string feedback: ""
    property string copied: ""
    property string latest: ""
    property string editing: ""
    property string editingId: ""
    property var kept: ({})
    Timer { id: clearKeep; onTriggered: root.kept = ({}) }
    function showKeep(data) {
        root.kept = data || {}
        clearKeep.interval = data?.undo ? 6000 : 4000
        clearKeep.restart()
    }
    function noteAction(action, key, name) {
        const args = {workspace: key, name: name, create: action === "newSheet"}
        if (action === "undo") args.id = root.kept.undo
        desk.act("notes", action === "newSheet" ? "choose" : action, args, data => {
            if (!data.ok) root.showKeep({message: data.message, error: true})
        })
    }
    signal nameWorkspace(string action, string key, string name)
    Timer { id: resetCopy; interval: 1500; onTriggered: root.copied = "" }
    property string workspace: ""
    property var entries: []
    property var shelf: []
    property bool otherShelves: false
    property bool preferShelf: false
    readonly property bool hasShelf: shelf.length > 0 || otherShelves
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
    readonly property color black: desk.palette.islandSurface || "#08080a"
    readonly property color ink: desk.palette.islandInk || "#f4f7fa"
    readonly property color muted: desk.palette.islandMuted || "#8d8e92"
    readonly property color chosen: desk.palette.islandChosen || "#1c1d1f"
    readonly property color hover: Qt.tint(black, Qt.alpha(ink, .055))
    readonly property color pill: Qt.tint(black, Qt.alpha(ink, .085))
    readonly property var apps: ({"org.kde.konsole": "Terminal", "konsole": "Terminal", "org.kde.dolphin": "Files",
                                  "firefox-esr": "Browser", "firefox": "Browser", "org.keepassxc.KeePassXC": "Vault",
                                  "org.kde.kate": "Kate", "code": "VS Code", "org.kde.kdeconnect.daemon": "Phone"})
    Tiger.Desk {
        id: desk
        onChanged: area => {
            if (area === "clips") root.refresh()
            if (area === "notes") desk.state("notes", data => root.showKeep(data))
            if (area === "phone") root.phone()
            if (area === "front") checkFit.restart()
        }
        onShowWindow: name => { if (name === "clips") root.expanded = !root.expanded }
    }
    Klipper.HistoryModel { id: history }
    // A large exported menu can still exhaust the left spacer on a wide screen.
    // Wait for Plasma to lay it out before asking for its compact form.
    Timer {
        id: checkFit
        interval: 350
        onTriggered: {
            const chip = root.compactRepresentationItem
            if (!chip || !chip.Window.window || chip.Window.window.width < 400) return
            const centre = chip.mapToItem(null, chip.width / 2, 0).x
            if (centre <= chip.Window.window.width / 2 + 2) return
            const items = Plasmoid.containment?.applets || []
            for (const item of items) {
                if (item.pluginName === "org.kde.plasma.appmenu" && !item.configuration.compactView)
                    item.configuration.compactView = true
            }
        }
    }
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
            root.linked = (data.devices || []).some(d => d.paired && d.reachable)
            root.recipient = (data.devices || []).find(d => d.id === data.main && d.paired &&
                                                      d.reachable && d.permissions?.files) || null
        })
    }
    function refresh() {
        const ticket = ++revision
        function receive(data) {
            if (ticket !== root.revision) return
            root.offline = data.ok === false || !!data.offline
            root.entries = data.clips || []
            root.shelf = data.shelf || []
            root.otherShelves = !!data.otherShelves
            if (!root.hasShelf) root.preferShelf = false
            const workspace = data.workspace || root.workspace || "Clipboard"
            const top = root.entries.find(c => c.index === 0 && c.here !== false)
            if (root.workspace !== workspace || data.message) root.copied = ""
            if (top && root.workspace === workspace && !root.expanded && root.latest !== top.id
                    && Math.abs(Date.now() / 1000 - top.time) < 2) {
                const item = items.objectAt(0)
                if (item && item.uuid === top.id && item.type === 2) {
                    const text = history.data(history.index(0, 0), Qt.DisplayRole)
                    if (text) root.flashCopy(text)
                }
            }
            root.latest = top?.id || ""
            root.workspace = workspace
            if (root.expanded && !root.target) root.target = data.target || 0
            root.message = data.message || ""
            root.rebuild()
        }
        if (every && expanded) desk.act("clips", "search", {}, receive)
        else desk.state("clips", receive)
    }
    function flashCopy(text) {
        copied = text.slice(0, 64).replace(/\s+/g, " ")
        resetCopy.restart()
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
            if (entry.here !== false) ++count
            if (!expanded) continue
            const text = history.data(history.index(item.index, 0), Qt.DisplayRole)
            if (!text || (filter && !text.toLocaleLowerCase().includes(filter))) continue
            list.push({id: entry.id, index: item.index, pinned: entry.pinned, time: entry.time || 0,
                       other: entry.here === false ? entry.workspace : "", app: entry.app || "",
                       line: text.length <= 4096 && !/[\r\n\t]/.test(text),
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
            feedback = "That clip moved. Choose it again."
            refresh()
            return
        }
        feedback = ""
        if (action === "remove") {
            history.remove(item.uuid)
            return
        }
        const args = {id: row.id, every: every}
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
                root.feedback = result.message
                root.refresh()
            } else if (action === "copy" || action === "put" || action === "send") {
                root.expanded = false
                if (action === "copy") root.flashCopy(row.text)
            }
        })
    }
    Component.onCompleted: { refresh(); phone() }
    onQueryChanged: {
        if (!query.trim() && every) {
            every = false
            entries = []
            refresh()
        }
        rebuild()
    }
    onExpandedChanged: {
        ++revision
        copied = ""
        feedback = ""
        if (every) entries = []
        every = false
        target = 0
        selected = ""
        query = ""
        rows = []
        if (root.expanded) {
            editing = ""
            phone()
            refresh()
            Qt.callLater(root.focusList)
        } else {
            preferShelf = false
            refresh()
        }
    }
    function changeWorkspace(action, key, name) {
        if (busy) return
        busy = true
        desk.act("workspaces", action, {id: key, name: name || ""}, result => {
            root.busy = false
            root.editing = ""
            if (!result.ok) {
                root.expanded = true
                root.feedback = result.message
            }
            root.refresh()
        })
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
        activeFocusOnTab: true
        readonly property bool naming: root.editing !== ""
        readonly property bool keeping: !naming && !!root.kept.message
        readonly property bool flashing: !naming && !keeping && !!root.copied
        leftPadding: 13
        rightPadding: naming ? 6 : 11
        topPadding: 0
        bottomPadding: 0
        implicitWidth: line.implicitWidth + leftPadding + rightPadding
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        onImplicitWidthChanged: checkFit.restart()
        Layout.preferredHeight: desk.grow(24, 30)
        Accessible.name: keeping ? root.kept.message : root.workspace + (countLabel.visible ? ", " + countLabel.text : "")
        onClicked: if (!naming) root.expanded = !root.expanded
        DropArea {
            id: landing
            anchors.fill: parent
            keys: ["text/uri-list"]
            onEntered: event => {
                event.accepted = event.hasUrls && !!(event.supportedActions & Qt.CopyAction)
            }
            onDropped: event => {
                if (!event.hasUrls || !(event.supportedActions & Qt.CopyAction)) return
                const urls = Array.from(event.urls, url => url.toString())
                event.accept(Qt.CopyAction)
                desk.act("clips", "shelf", {action: "add", urls: urls}, result => {
                    root.preferShelf = !!result.ok
                    root.expanded = true
                    root.feedback = result.ok ? "" : result.message
                    root.refresh()
                })
            }
        }
        Keys.onMenuPressed: places.openList()
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onPressed: places.openList()
        }
        WorkspaceMenu {
            id: places
            visualParent: island
            bridge: desk
            onOpening: { root.expanded = false; root.editing = ""; root.copied = "" }
            onChoose: (action, key, name) => {
                if (["new", "name", "newSheet"].includes(action)) root.nameWorkspace(action, key, name)
                else if (["open", "review", "choose"].includes(action)) root.noteAction(action, key, name)
                else root.changeWorkspace(action, key, "")
            }
        }
        Connections {
            target: root
            function onNameWorkspace(action, key, name) {
                root.editingId = key
                root.editing = action
                editor.text = name
                Qt.callLater(function() {
                    namingHint.requestActivate()
                    helpLine.forceActiveFocus()
                    editor.selectAll()
                })
            }
        }
        // Panel windows reject keyboard focus. Let the naming hint take focus
        // and send the edit keys to the field in the panel.
        PlasmaCore.Dialog {
            id: namingHint
            visualParent: island
            location: PlasmaCore.Types.TopEdge
            type: PlasmaCore.Dialog.PopupMenu
            hideOnWindowDeactivate: true
            backgroundHints: PlasmaCore.Dialog.NoBackground
            visible: island.naming
            onVisibleChanged: if (!visible && !root.busy) root.editing = ""
            mainItem: Item {
                id: helpLine
                width: hintText.implicitWidth + 16
                height: hintText.implicitHeight + 14
                Keys.forwardTo: [editor]
                Rectangle {
                    anchors.fill: parent
                    anchors.topMargin: 6
                    color: desk.palette.surfaceMenu || desk.raised
                    radius: 6
                    Text {
                        id: hintText
                        anchors.centerIn: parent
                        text: "Up to 24 letters. Escape leaves it as it was."
                        font.family: "Geist"
                        font.pixelSize: desk.grow(12)
                        color: desk.ink
                    }
                }
            }
        }
        background: Rectangle {
            height: desk.grow(24, 30)
            anchors.verticalCenter: parent.verticalCenter
            radius: height / 2
            color: landing.containsDrag ? Qt.tint(root.black, Qt.alpha(desk.accent, .4))
                                       : root.expanded || places.visible ? "#1d2126" : "#060708"
            Rectangle {
                visible: island.activeFocus && !island.naming
                x: 14
                width: parent.width - 28
                height: 2
                y: parent.height - 3
                color: desk.accent
            }
        }
        contentItem: RowLayout {
            id: line
            spacing: island.naming ? 8 : 12
            TextInput {
                id: editor
                visible: island.naming
                Layout.preferredWidth: Math.min(200, Math.max(74, implicitWidth + 4))
                maximumLength: 24
                cursorVisible: island.naming
                persistentSelection: true
                clip: true
                color: root.ink
                font.family: "Geist"
                font.pixelSize: desk.grow(12)
                selectionColor: desk.accent
                selectedTextColor: desk.onAccent
                Accessible.name: "Workspace name"
                onAccepted: {
                    if (!text.trim()) return
                    if (root.editing === "newSheet") {
                        root.noteAction("newSheet", root.editingId, text.trim())
                        root.editing = ""
                    } else root.changeWorkspace(root.editing, root.editingId, text.trim())
                }
                Keys.onEscapePressed: root.editing = ""
            }
            C.AbstractButton {
                visible: island.naming
                focusPolicy: Qt.NoFocus
                enabled: !!editor.text.trim()
                background: Rectangle { radius: 6; color: root.chosen }
                leftPadding: 6
                rightPadding: 6
                topPadding: 2
                bottomPadding: 2
                Accessible.name: "Save workspace name"
                contentItem: Text {
                    text: "Enter"
                    color: root.muted
                    font.family: "Geist Mono"
                    font.pixelSize: desk.grow(11)
                }
                onClicked: editor.accepted()
            }
            Glyph { visible: island.flashing; name: "check"; color: desk.palette.stateOk || desk.ok }
            Glyph {
                visible: island.keeping
                name: root.kept.error ? "info" : "check"
                color: root.kept.error ? root.muted : desk.palette.stateOk || desk.ok
            }
            PC.Label {
                visible: !island.naming
                Layout.minimumWidth: 0
                Layout.fillWidth: true
                Layout.maximumWidth: island.keeping ? Math.min(320, Screen.width / 3) : desk.showXray ? 140 : 105
                text: island.keeping ? root.kept.message : island.flashing ? "Copied" : root.workspace
                textFormat: Text.PlainText
                color: root.ink
                font.family: "Geist"
                font.pixelSize: desk.grow(12)
                font.weight: Font.Medium
                elide: Text.ElideRight
            }
            C.AbstractButton {
                visible: island.keeping && !!root.kept.undo
                text: "Undo"
                Accessible.name: "Undo keep"
                onClicked: root.noteAction("undo", "", "")
                contentItem: Text {
                    text: "Undo"; color: root.muted
                    font { family: "Geist"; pixelSize: desk.grow(12) }
                }
            }
            PC.Label {
                id: countLabel
                visible: !island.keeping && !island.naming && (island.flashing || root.offline || root.total > 0)
                Layout.maximumWidth: island.flashing ? 112 : implicitWidth
                text: island.flashing ? root.copied : root.offline ? "clips off"
                      : !desk.showXray ? String(root.total) : root.total === 1 ? "1 clip" : root.total + " clips"
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.muted
                font.family: "Geist Mono"
                font.pixelSize: desk.grow(11)
            }
            Rectangle {
                visible: root.linked && !island.keeping && !island.flashing && !island.naming
                implicitHeight: 6
                implicitWidth: 6
                radius: 3
                color: desk.palette.accentLive || desk.accent
            }
        }
    }
    fullRepresentation: Item {
        id: panel
        readonly property real scale: desk.scale
        readonly property int clipWidth: desk.grow(480, Math.min(502, Screen.width - 64))
        readonly property bool split: root.hasShelf && scale <= 1.25 && Screen.width >= clipWidth + 444
        readonly property bool filesOnly: !split && root.hasShelf && root.preferShelf
        onFilesOnlyChanged: if (!filesOnly && root.expanded) Qt.callLater(root.focusList)
        readonly property int shown: Math.min(6, Math.max(filesOnly ? 0 : root.rows.length,
                                                          files.visible ? Math.max(3, files.count) : 0))
        readonly property int popupWidth: clipWidth + (split ? 380 : 0)
        readonly property int popupHeight: Math.min(Screen.height - 92,
            Math.round(Math.max(actionsMenu.visible ? 218 : 158, 80 + shown * 46) * scale))
        Layout.preferredWidth: popupWidth - padLeft - padRight
        Layout.preferredHeight: popupHeight - padTop - padBottom
        Layout.minimumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumWidth: Layout.preferredWidth
        Layout.maximumHeight: Layout.preferredHeight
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
                if (panel.filesOnly) files.focusRows()
                else list.forceActiveFocus()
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
            visible: !panel.filesOnly
            x: 20 - panel.padLeft
            y: Math.round(13 * panel.scale) - panel.padTop
            width: panel.clipWidth - 40
            height: Math.round(24 * panel.scale)
            spacing: 0
            Text {
                visible: !panel.searching
                Layout.fillWidth: true
                text: root.workspace
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.ink
                font.family: "Geist"
                font.pixelSize: Math.round(13 * panel.scale)
                font.weight: Font.DemiBold
            }
            Rectangle {
                visible: panel.searching
                Layout.fillWidth: true
                implicitHeight: header.height
                color: "transparent"
                RowLayout {
                    anchors.fill: parent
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
                        onAccepted: if (expandSearch.enabled && !list.count) expandSearch.clicked(); else root.use("paste", panel.current)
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
                            color: root.muted
                            font: search.font
                        }
                    }
                }
            }
            C.AbstractButton {
                id: toShelf
                visible: root.hasShelf && !panel.split && !panel.searching
                text: "Shelf"
                leftPadding: 8
                rightPadding: 8
                onClicked: { root.preferShelf = true; files.focusRows() }
                contentItem: Text {
                    text: toShelf.text
                    color: root.ink
                    font.family: "Geist"
                    font.pixelSize: desk.grow(12)
                    font.underline: toShelf.hovered || toShelf.visualFocus
                }
            }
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
                visible: !panel.searching
                text: panel.current?.pinned ? "Unpin" : "Pin"
                glyph: "push-pin"
                lit: !!panel.current?.pinned
                enabled: !!panel.current && !root.busy
                onClicked: root.use("pin", panel.current)
            }
            Text {
                leftPadding: 5
                text: "Super V"
                color: root.muted
                font.family: "Geist Mono"
                font.pixelSize: Math.round(11 * panel.scale)
            }
        }
        Text {
            visible: !panel.filesOnly
            x: header.x
            width: header.width
            y: panel.popupHeight - panel.padTop - Math.round(28 * panel.scale)
            text: root.feedback || (root.query || root.total ? "Enter pastes. Delete removes. Type to search."
                                                            : "Clips stay on this workspace.")
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: root.feedback ? desk.palette.stateWarn || desk.warning : root.muted
            font.family: "Geist"
            font.pixelSize: Math.round(11 * panel.scale)
        }
        Tiger.ActionMenu {
            id: actionsMenu
            edge: 236
            onClosed: list.forceActiveFocus()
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
            visible: !panel.filesOnly
            x: 10 - panel.padLeft
            y: Math.round(44 * panel.scale) - panel.padTop
            width: panel.clipWidth - 20
            height: panel.popupHeight - panel.padTop - y - Math.round(36 * panel.scale)
            clip: true
            spacing: 2
            model: root.rows
            boundsBehavior: Flickable.StopAtBounds
            currentIndex: panel.position
            keyNavigationEnabled: false
            Accessible.name: "Copied on " + root.workspace
            Accessible.description: "Enter pastes. Delete removes. Type to search."
            KeyNavigation.right: files.visible ? files : null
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
                height: Math.round(46 * panel.scale) - list.spacing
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
                        implicitWidth: 16
                        implicitHeight: 16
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
                            readonly property bool mono: clip.glyph === "terminal" || clip.glyph === "hash"
                            font.family: mono ? "Geist Mono" : "Geist"
                            font.pixelSize: Math.round((mono ? 12 : 13) * panel.scale)
                        }
                        Text {
                            width: parent.width
                            text: clip.modelData.other || root.appName(clip.modelData.app)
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
                        color: root.muted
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
        }
        Shelf {
            id: files
            host: root
            bridge: desk
            separate: panel.filesOnly
            visible: root.hasShelf && (panel.split || panel.filesOnly)
            x: (panel.split ? panel.clipWidth : 0) - panel.padLeft
            y: -panel.padTop
            width: panel.split ? 380 : panel.clipWidth
            height: panel.popupHeight
            onBack: { root.preferShelf = false; list.forceActiveFocus() }
        }
        Column {
            visible: list.visible && !list.count
            x: header.x
            width: header.width
            y: Math.round(65 * panel.scale) - panel.padTop
            spacing: 3
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: root.message ? "Clipboard unavailable" : root.query ? "No clips match “" + root.query + "”"
                                                                             : "Nothing copied on this workspace yet"
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.ink
                font.family: "Geist"
                font.weight: Font.Medium
                font.pixelSize: Math.round(13 * panel.scale)
            }
            C.AbstractButton {
                id: expandSearch
                width: parent.width
                enabled: !!root.query && !root.message && !root.every
                text: root.message || (root.query ? (root.every ? "Searched every workspace" : "Search every workspace")
                                           : "Copy something and it appears here. Passwords from the Vault never do.")
                onClicked: {
                    root.every = true
                    search.forceActiveFocus()
                    root.refresh()
                }
                contentItem: Text {
                    text: expandSearch.text
                    textFormat: Text.PlainText
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    color: expandSearch.enabled ? desk.palette.accentLive || desk.accent : root.muted
                    font.family: "Geist"
                    font.underline: expandSearch.visualFocus || expandSearch.hovered
                    font.pixelSize: Math.round(12 * panel.scale)
                }
            }
        }
    }
}
