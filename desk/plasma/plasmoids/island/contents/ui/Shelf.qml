pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.kirigami as K
import "../../../../tigershell" as Tiger

FocusScope {
    id: shelf
    required property var host
    required property var bridge
    required property bool separate
    property bool every: false
    property var rows: []
    property string message: ""
    property int revision: 0
    readonly property int count: rows.length
    readonly property var available: rows.filter(row => row.there)
    signal back()

    function focusRows() { files.forceActiveFocus() }
    function show(rows) {
        if (JSON.stringify(shelf.rows) === JSON.stringify(rows)) return
        const key = files.currentItem?.modelData.id
        shelf.rows = rows
        files.currentIndex = rows.length ? Math.max(0, rows.findIndex(row => row.id === key)) : -1
    }
    function update() {
        const ticket = ++revision
        if (!visible || !host.expanded || source.Drag.active) return
        bridge.act("clips", "shelf", {action: "list", every: every}, result => {
            if (!shelf || ticket !== revision || source.Drag.active) return
            if (result.ok === false) {
                message = result.message
                show([])
            } else {
                show(result.shelf)
            }
        })
    }
    onVisibleChanged: {
        if (visible) {
            show(host.shelf)
            update()
        } else {
            ++revision
            every = false
            message = ""
            show([])
        }
    }
    Connections {
        target: shelf.host
        function onShelfChanged() { shelf.update() }
        function onExpandedChanged() {
            if (!shelf.host.expanded) {
                ++shelf.revision
                shelf.every = false
                shelf.message = ""
                shelf.show([])
            } else shelf.update()
        }
    }
    Timer {
        running: shelf.visible && shelf.host.expanded && shelf.count && !menu.visible && !source.Drag.active
        interval: 1500
        repeat: true
        onTriggered: shelf.update()
    }
    function use(action, row) {
        if (!row || host.busy || (!row.there && action !== "remove")) return
        host.busy = true
        bridge.act("clips", "shelf", {action: action, ids: [row.id], every: every, phone: host.recipient?.id},
                   result => {
            shelf.host.busy = false
            shelf.message = result.message || ""
            if (result.ok && action === "open") shelf.host.expanded = false
            else shelf.update()
        })
    }
    function size(bytes) {
        return bytes < 1000 ? bytes + " B" : bytes < 1e6 ? (bytes / 1000).toFixed(1) + " KB"
             : bytes < 1e9 ? (bytes / 1e6).toFixed(1) + " MB" : (bytes / 1e9).toFixed(1) + " GB"
    }

    // Keep the platform drag on one stable item even if the row moves.
    Item {
        id: source
        Drag.dragType: Drag.Automatic
        Drag.supportedActions: Qt.CopyAction
        Drag.proposedAction: Qt.CopyAction
        Drag.onDragFinished: {
            Drag.active = false
            Drag.mimeData = {}
            shelf.update()
        }
    }
    component FileDrag: DragHandler {
        id: gesture
        required property var batch
        target: null
        enabled: batch.length > 0
        cursorShape: active ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        onActiveChanged: {
            if (!active || source.Drag.active) return
            shelf.message = ""
            shelf.bridge.act("clips", "shelf", {action: "drag", ids: batch.map(row => row.id), every: shelf.every},
                             result => {
                if (!gesture || !gesture.active || !shelf.host.expanded) return
                if (!result.ok) {
                    shelf.message = result.message
                    shelf.update()
                    return
                }
                source.Drag.mimeData = {"text/uri-list": result.urls.join("\r\n") + "\r\n"}
                source.Drag.active = true
            })
        }
    }
    component Link: C.AbstractButton {
        id: link
        implicitHeight: shelf.bridge.grow(24)
        leftPadding: 6
        rightPadding: 6
        hoverEnabled: true
        background: Rectangle { radius: 6; color: link.hovered || link.visualFocus ? shelf.host.pill : "transparent" }
        contentItem: Text {
            text: link.text
            font.family: "Geist"
            font.pixelSize: shelf.bridge.grow(12)
            verticalAlignment: Text.AlignVCenter
            color: link.enabled ? shelf.host.ink : shelf.host.muted
        }
    }
    RowLayout {
        x: 20
        y: shelf.bridge.grow(13)
        width: parent.width - 34
        height: shelf.bridge.grow(24)
        spacing: 4
        Text {
            Layout.fillWidth: true
            text: "Shelf"
            font.family: "Geist"
            font.weight: Font.DemiBold
            font.pixelSize: shelf.bridge.grow(13)
            color: shelf.host.ink
        }
        Link {
            visible: shelf.host.otherShelves || shelf.every
            text: shelf.every ? "Here only" : "All workspaces"
            onClicked: {
                shelf.every = !shelf.every
                shelf.message = ""
                shelf.update()
                shelf.focusRows()
            }
        }
        Link {
            visible: shelf.available.length > 1
            text: "Drag all"
            focusPolicy: Qt.NoFocus
            FileDrag { batch: shelf.available }
        }
        Link { visible: shelf.separate; text: "Clips"; onClicked: shelf.back() }
    }
    ListView {
        id: files
        x: 10
        y: shelf.bridge.grow(44)
        width: parent.width - 20
        height: parent.height - y - shelf.bridge.grow(36)
        spacing: 2
        clip: true
        focus: true
        model: shelf.rows
        boundsBehavior: Flickable.StopAtBounds
        Accessible.name: "Files on the shelf"
        Keys.onEscapePressed: shelf.host.expanded = false
        Keys.onLeftPressed: shelf.back()
        Keys.onMenuPressed: if (currentItem) menu.showFor(currentItem)
        Keys.onReturnPressed: shelf.use("open", currentItem?.modelData)
        Keys.onDeletePressed: shelf.use("remove", currentItem?.modelData)
        C.ScrollBar.vertical: C.ScrollBar {}
        delegate: Item {
            id: entry
            required property var modelData
            required property int index
            width: files.width
            height: shelf.bridge.grow(46) - files.spacing
            Accessible.name: modelData.name
            Accessible.role: Accessible.ListItem
            Accessible.description: info.text
            Rectangle {
                anchors.fill: parent
                radius: 8
                color: entry.ListView.isCurrentItem ? shelf.host.chosen : over.hovered ? shelf.host.hover : "transparent"
            }
            HoverHandler { id: over }
            TapHandler {
                onTapped: { files.currentIndex = entry.index; shelf.focusRows() }
                onDoubleTapped: shelf.use("open", entry.modelData)
            }
            TapHandler {
                acceptedButtons: Qt.RightButton
                onTapped: menu.showFor(entry)
            }
            FileDrag { batch: entry.modelData.there ? [entry.modelData] : [] }
            K.Icon {
                x: 12
                anchors.verticalCenter: parent.verticalCenter
                width: 16; height: 16
                source: shelf.bridge.icon("file-text")
                isMask: true
                color: shelf.host.muted
            }
            Column {
                x: 39
                width: more.x - x - 6
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2
                Text {
                    width: parent.width
                    text: entry.modelData.name
                    textFormat: Text.PlainText
                    font.family: "Geist"
                    font.pixelSize: shelf.bridge.grow(13)
                    color: entry.modelData.there ? shelf.host.ink : shelf.host.muted
                    elide: Text.ElideMiddle
                }
                Text {
                    id: info
                    width: parent.width
                    text: entry.modelData.there ? [shelf.size(entry.modelData.size), entry.modelData.from,
                        shelf.every ? entry.modelData.workspace : ""].filter(Boolean).join("  ·  ") : "It is no longer there"
                    textFormat: Text.PlainText
                    font.family: "Geist"
                    font.pixelSize: shelf.bridge.grow(11)
                    color: shelf.host.muted
                    elide: Text.ElideRight
                }
            }
            Link {
                id: more
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                text: "•••"
                Accessible.name: "Actions for " + entry.modelData.name
                onClicked: menu.showFor(entry)
            }
        }
    }
    Text {
        visible: !shelf.count
        anchors.centerIn: parent
        text: "Drop files on the island."
        color: shelf.host.muted
        font.family: "Geist"
        font.pixelSize: shelf.bridge.grow(13)
    }
    Text {
        x: 20
        y: parent.height - shelf.bridge.grow(28)
        width: parent.width - 40
        text: shelf.message || "Files stay here until you sign out."
        textFormat: Text.PlainText
        elide: Text.ElideRight
        font.family: "Geist"
        font.pixelSize: shelf.bridge.grow(11)
        color: shelf.host.muted
    }
    Tiger.ActionMenu {
        id: menu
        property var row: null
        textScale: shelf.bridge.scale
        paper: shelf.host.chosen
        ink: shelf.host.ink
        muted: shelf.host.muted
        accent: shelf.bridge.accent
        onAccent: shelf.bridge.onAccent
        edge: 222
        actions: [
            {id: "open", label: "Open", key: "Enter", disabled: !row?.there},
            {id: "send", label: "Send to " + (shelf.host.recipient?.name || "phone"),
             disabled: !row?.there || !shelf.host.recipient},
            {id: "remove", label: "Take off the shelf", key: "Del", divider: true}
        ].filter(a => a.id !== "send" || !!shelf.host.recipient)
        function showFor(entry) {
            files.currentIndex = entry.index
            row = entry.modelData
            const point = entry.mapToItem(shelf, entry.width - width, entry.height / 2)
            popup(shelf, point.x, point.y)
        }
        onChosen: action => shelf.use(action, row)
        onClosed: shelf.focusRows()
    }
}
