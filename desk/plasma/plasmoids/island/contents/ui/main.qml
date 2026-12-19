pragma ComponentBehavior: Bound

import QtQuick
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
    signal focusSearch()
    Tiger.Desk {
        id: desk
        onChanged: area => { if (area === "clips") root.refresh() }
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
            list.push({id: entry.id, index: item.index, pinned: entry.pinned,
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
            } else if (action === "copy") root.expanded = false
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
            refresh()
            Qt.callLater(root.focusSearch)
        }
    }
    compactRepresentation: PC.ToolButton {
        id: island
        Layout.preferredWidth: line.implicitWidth + 24
        Layout.preferredHeight: 24
        Accessible.name: root.workspace + ", " + countLabel.text
        onClicked: root.expanded = !root.expanded
        // Black in every theme, Padma too, as in 1.1 and 5.2 to 5.4. Its words stay light to match.
        background: Rectangle {
            height: 24
            anchors.verticalCenter: parent.verticalCenter
            radius: 12
            color: island.visualFocus || island.hovered || root.expanded ? "#1d2126" : "#060708"
        }
        contentItem: RowLayout {
            id: line
            spacing: 10
            PC.Label {
                Layout.maximumWidth: 140
                text: root.workspace
                textFormat: Text.PlainText
                color: "#f4f7fa"
                font.family: "Geist"
                font.pixelSize: 12
                font.weight: Font.Medium
                elide: Text.ElideRight
            }
            PC.Label {
                id: countLabel
                text: root.total === 1 ? "1 clip" : root.total + " clips"
                color: "#9aa3ad"
                font.family: "Geist Mono"
                font.pixelSize: 11
            }
            Rectangle { implicitHeight: 6; implicitWidth: 6; radius: 3; color: desk.accent }
        }
    }
    fullRepresentation: ColumnLayout {
        id: panel
        Layout.preferredWidth: Math.round(520 * desk.scale)
        Layout.preferredHeight: Math.min(350 * desk.scale, Screen.height - 100)
        spacing: 8
        readonly property int position: root.rows.findIndex(row => row.id === root.selected)
        readonly property var current: root.rows[position]
        function move(delta) {
            const size = root.rows.length
            if (!size) return
            root.selected = root.rows[(position + size + delta) % size].id
            list.positionViewAtIndex(position, ListView.Contain)
        }
        Connections {
            target: root
            function onFocusSearch() { search.forceActiveFocus() }
        }
        // As 4.1, without the shelf and tabs this version leaves out: no outlines, a quiet header,
        // grey for the chosen clip.
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 16
            Layout.rightMargin: 16
            Layout.topMargin: 10
            PC.Label {
                Layout.fillWidth: true
                text: "Copied"
                color: desk.muted
                font.family: "Geist"
                font.pixelSize: Math.round(12 * desk.scale)
            }
            PC.Label {
                text: "Meta V"
                color: desk.muted
                font.family: "Geist Mono"
                font.pixelSize: Math.round(11 * desk.scale)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 8
            Layout.rightMargin: 8
            PC.TextField {
                id: search
                Layout.fillWidth: true
                leftPadding: 10
                placeholderText: "Search copied text"
                background: Rectangle {
                    implicitHeight: Math.round(30 * desk.scale)
                    radius: 6
                    color: Qt.alpha(desk.ink, search.activeFocus ? .1 : .06)
                }
                text: root.query
                onTextEdited: root.query = text
                focus: true
                onAccepted: root.use("paste", panel.current)
                Keys.onUpPressed: panel.move(-1)
                Keys.onDownPressed: panel.move(1)
                Keys.onDeletePressed: event => {
                    if (!text) root.use("remove", panel.current)
                    else event.accepted = false
                }
                Keys.onEscapePressed: {
                    if (text) root.query = ""
                    else root.expanded = false
                }
            }
            PC.ToolButton {
                text: panel.current?.pinned ? "Unpin" : "Pin"
                display: C.AbstractButton.IconOnly
                enabled: !!panel.current && !root.busy
                onClicked: root.use("pin", panel.current)
                C.ToolTip.text: text
                C.ToolTip.visible: hovered
                contentItem: K.Icon {
                    source: desk.icon("push-pin")
                    isMask: true
                    color: panel.current?.pinned ? desk.link : desk.ink
                    implicitWidth: 16
                    implicitHeight: 16
                }
            }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.leftMargin: 8
            Layout.rightMargin: 8
            clip: true
            model: root.rows
            activeFocusOnTab: true
            boundsBehavior: Flickable.StopAtBounds
            currentIndex: panel.position
            keyNavigationEnabled: false
            Keys.onUpPressed: panel.move(-1)
            Keys.onDownPressed: panel.move(1)
            Keys.onDeletePressed: root.use("remove", panel.current)
            Keys.onReturnPressed: root.use("paste", panel.current)
            C.ScrollBar.vertical: C.ScrollBar {}
            delegate: PC.Button {
                id: clip
                required property var modelData
                width: list.width
                height: Math.round(44 * desk.scale)
                leftPadding: 12
                rightPadding: 12
                focusPolicy: Qt.NoFocus
                flat: true
                Accessible.name: modelData.text
                onClicked: {
                    root.selected = modelData.id
                    list.forceActiveFocus()
                }
                onDoubleClicked: root.use("paste", modelData)
                background: Rectangle {
                    radius: 6
                    color: root.selected === clip.modelData.id ? Qt.alpha(desk.ink, .08)
                        : clip.hovered ? Qt.alpha(desk.ink, .04) : "transparent"
                }
                contentItem: RowLayout {
                    spacing: 10
                    PC.Label {
                        Layout.fillWidth: true
                        text: clip.modelData.text
                        font.family: "Geist"
                        font.pixelSize: Math.round(13 * desk.scale)
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }
                    K.Icon {
                        visible: clip.modelData.pinned
                        source: desk.icon("push-pin")
                        isMask: true
                        color: desk.link
                        Layout.preferredWidth: 14
                        Layout.preferredHeight: 14
                        Accessible.name: "Pinned"
                    }
                }
            }
            PC.Label {
                anchors.centerIn: parent
                visible: !list.count
                text: root.query ? "No matching clips" : "No text on this workspace"
                color: desk.muted
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 8
            PC.Label {
                Layout.fillWidth: true
                text: root.message || "Enter pastes. Delete removes."
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                color: desk.muted
                font.pixelSize: Math.round(11 * desk.scale)
            }
            PC.ToolButton { text: "Remove"; enabled: !!panel.current; onClicked: root.use("remove", panel.current) }
            PC.ToolButton { text: "Copy"; enabled: !!panel.current; onClicked: root.use("copy", panel.current) }
            PC.ToolButton { text: "Paste"; enabled: !!panel.current; onClicked: root.use("paste", panel.current) }
        }
    }
}
