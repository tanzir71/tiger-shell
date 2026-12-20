pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

ColumnLayout {
    id: media
    required property var viewModel
    readonly property bool photos: viewModel.tab === 1
    readonly property var parts: viewModel.folder ? viewModel.folder.split("/") : []
    readonly property bool loading: viewModel.loading && !viewModel.items.length
    readonly property bool tiles: photos || loading
    readonly property int columns: Math.max(1, Math.floor((width + 8) / (viewModel.compact ? 280 : 190)))
    readonly property int tileWidth: Math.floor((width + 8) / columns) - 8
    readonly property int tileHeight: viewModel.compact ? Math.min(160, tileWidth * .56) : columns === 3 ? 92 : Math.round(tileWidth * 104 / 185)
    readonly property bool previewing: preview.visible
    readonly property int gridHeight: Math.max(tileHeight, Math.ceil(viewModel.items.length / columns) *
                                             (tileHeight + 8) - 8) + (warning.visible ? warning.height + spacing : 0)
    property string picture: ""
    spacing: photos ? 12 : 14
    onVisibleChanged: if (!visible) preview.close()
    function openItem(row) {
        if (!row) return
        if (row.directory) viewModel.folder = row.folder
        else if (row.image) {
            picture = row.url
            preview.open()
        } else viewModel.action("open", {items: [row.id]})
    }
    function select(row) {
        if (row.directory) return
        const before = viewModel.chosen
        viewModel.chosen = before.includes(row.id) ? before.filter(k => k !== row.id) :
            photos ? before.concat(row.id) : [row.id]
    }
    function dateText(row) {
        if (!row.date) return ""
        const d = new Date(row.date * 1000)
        if (d.toDateString() === new Date().toDateString())
            return row.directory ? "Today" : Qt.formatTime(d, "hh:mm")
        return Qt.formatDate(d, (Date.now() - d.getTime()) < 604800000 ? "dddd" : "d MMM")
    }
    component Label: Text {
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        elide: Text.ElideRight
    }
    component Entry: Item {
        id: entry
        required property var modelData
        readonly property bool selected: media.viewModel.chosen.includes(modelData.id)
        readonly property bool lit: hover.hovered || activeFocus
        activeFocusOnTab: true
        Accessible.name: modelData.name || ""
        Accessible.role: Accessible.ListItem
        Accessible.onPressAction: media.openItem(modelData)
        Keys.onSpacePressed: media.select(modelData)
        Keys.onReturnPressed: media.openItem(modelData)
        HoverHandler { id: hover }
        TapHandler {
            onTapped: media.select(entry.modelData)
            onDoubleTapped: media.openItem(entry.modelData)
        }
        DragHandler {
            id: move
            target: null
            enabled: !!entry.modelData.url
        }
        Drag.active: move.active
        Drag.dragType: Drag.Automatic
        Drag.supportedActions: Qt.CopyAction
        Drag.proposedAction: Qt.CopyAction
        Drag.mimeData: ({"text/uri-list": modelData.url || ""})
    }
    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: warning.implicitHeight + 16
        visible: media.photos && media.viewModel.slow && !media.loading
        radius: 8
        color: Kit.Theme.surfaceRaised
        RowLayout {
            id: warning
            anchors.fill: parent
            anchors.leftMargin: 12
            anchors.rightMargin: 12
            spacing: 10
            Kit.Icon { name: "bluetooth"; edge: 14; tint: Kit.Theme.textSecondary }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: "Linked over Bluetooth only. Photos show small, and 10 MB takes about a minute."
            }
        }
    }
    GridView {
        id: grid
        visible: media.tiles
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.rightMargin: -8
        clip: true
        cellWidth: media.tileWidth + 8
        cellHeight: media.tileHeight + 8
        boundsBehavior: Flickable.StopAtBounds
        model: media.loading ? (media.viewModel.delayed ? Array(media.columns).fill({}) : []) :
            media.photos ? media.viewModel.items : []
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Entry {
            id: photo
            width: media.tileWidth
            height: media.tileHeight
            Rectangle { anchors.fill: parent; radius: 8; color: Kit.Theme.surfaceRaised }
            Image {
                id: thumb
                anchors.fill: parent
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                cache: false
                sourceSize.width: 360
                source: photo.modelData.preview || ""
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: -4
                radius: 12
                border.width: 4
                border.color: Kit.Theme.surfaceWindow
                color: "transparent"
            }
            Label {
                anchors.centerIn: parent
                width: parent.width - 24
                horizontalAlignment: Text.AlignHCenter
                visible: thumb.status !== Image.Ready && !media.loading
                text: photo.modelData.name || ""
            }
            Rectangle {
                x: parent.width - width - 8
                y: parent.height - height - 8
                visible: photo.selected || photo.lit
                width: 18
                height: width
                radius: width / 2
                color: photo.selected ? Kit.Theme.accentBase : Kit.Theme.surfaceHover
                Kit.Icon { anchors.centerIn: parent; visible: photo.selected; name: "check"; edge: 11; tint: Kit.Theme.accentOn }
            }
        }
        Label {
            y: grid.cellHeight + 6
            visible: media.loading && media.viewModel.delayed
            text: media.photos ? "Loading photos. The newest come first." : "Loading files…"
        }
    }
    RowLayout {
        visible: !media.tiles
        Layout.fillWidth: true
        spacing: 8
        Kit.Icon {
            edge: 14; name: "arrow-left"; tint: Kit.Theme.textSecondary
            visible: !!media.parts.length
            TapHandler { onTapped: media.viewModel.folder = media.parts.slice(0, -1).join("/") }
        }
        Label {
            text: "Phone"
            TapHandler { onTapped: media.viewModel.folder = "" }
        }
        Kit.Icon { visible: !!media.parts.length; edge: 10; name: "caret-right"; tint: Kit.Theme.textTertiary }
        Label {
            Layout.fillWidth: true
            font.weight: Font.Medium
            color: Kit.Theme.textPrimary
            text: media.parts.join(" / ")
            elide: Text.ElideLeft
        }
        Label {
            font.pixelSize: Kit.Theme.caption
            color: Kit.Theme.textTertiary
            text: media.viewModel.items.length + (media.viewModel.items.length === 1 ? " item" : " items")
        }
    }
    ListView {
        id: rows
        visible: !media.tiles
        Layout.fillWidth: true
        Layout.fillHeight: true
        spacing: 2
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: media.tiles ? [] : media.viewModel.items
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Entry {
            id: file
            property string amount: modelData.size || ""
            Component.onCompleted: {
                if (!modelData.directory || amount) return
                Kit.Theme.act("phonefiles", "count", {id: media.viewModel.peer, folder: modelData.folder}, function(reply) {
                    if (file && reply.count !== undefined)
                        file.amount = reply.count.toLocaleString(Qt.locale("en_US"), "f", 0) + (reply.count === 1 ? " item" : " items")
                })
            }
            width: rows.width
            height: Math.max(38, Kit.Theme.body + 22)
            Rectangle {
                anchors.fill: parent
                radius: 6
                color: file.selected ? Kit.Theme.accentSoft : file.lit ? Kit.Theme.surfaceRaised : "transparent"
            }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                spacing: 12
                Kit.Icon {
                    name: file.modelData.directory ? "folder" : file.modelData.image ? "image" : "file-text"
                    tint: Kit.Theme.textSecondary
                }
                Label {
                    Layout.fillWidth: true
                    text: file.modelData.name
                    color: Kit.Theme.textPrimary
                    font.pixelSize: Kit.Theme.body
                }
                Label { font.pixelSize: Kit.Theme.caption; text: file.amount }
                Label {
                    Layout.preferredWidth: 110
                    horizontalAlignment: Text.AlignRight
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
                    text: media.dateText(file.modelData)
                }
            }
        }
        Label { anchors.centerIn: parent; visible: !rows.count; text: "This folder is empty" }
    }
    C.Popup {
        id: preview
        anchors.centerIn: C.Overlay.overlay
        width: Math.max(100, media.viewModel.host.width - 60)
        height: Math.max(100, media.viewModel.host.height - 60)
        modal: true
        focus: true
        onClosed: media.picture = ""
        background: Rectangle { radius: 12; color: Kit.Theme.surfaceWindow }
        contentItem: Item {
            Image {
                id: photoView
                anchors.fill: parent
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                cache: false
                sourceSize.width: 1600
                source: media.picture
            }
            Label { anchors.centerIn: parent; visible: photoView.status === Image.Error; text: "Unable to open this picture." }
            Kit.Button { anchors.right: parent.right; text: "Done"; onClicked: preview.close() }
        }
    }
}
