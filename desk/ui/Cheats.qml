pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Window as Windows
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Cheat-sheet"
    corner: 14
    edge: LayerShell.Window.AnchorBottom
    gap: 0
    LayerShell.Window.margins.bottom: 14
    LayerShell.Window.margins.right: 0
    LayerShell.Window.activateOnShow: !hoverOpen
    width: Math.min(1000 * Kit.Theme.scale, screen.width - 24)
    height: Math.min(370 * Kit.Theme.scale, screen.height - 90)
    readonly property bool small: width < 735 * Kit.Theme.scale
    property bool hoverOpen: false
    property bool mine: false
    property bool busy: false
    property bool adding: false
    property int revision: 0
    property int personalRevision: 0
    property int keyPage: 0
    property string status: ""
    property string deliveryError: ""
    property var sheet: ({app: "desk", name: "Desk", word: "", target: 0, keys: [], examples: []})
    property var saved: []
    property var delivery: null
    readonly property int perPage: Math.max(1, Math.min(6, Math.floor((width - 92) / (144 * Kit.Theme.scale))))
    readonly property int keyPages: Math.max(1, Math.ceil(sheet.keys.length / perPage))
    readonly property var rows: mine ? saved : sheet.examples

    // This separate surface never takes keyboard focus from the app underneath.
    Windows.Window {
        id: handle
        transientParent: null
        visible: !root.visible && !root.busy
        flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        // A quiet grey bar 4 above the edge, as 1.1; the accent is kept for what is on.
        color: "transparent"
        width: 72
        height: 3
        LayerShell.Window.scope: "tiger-cheats-handle"
        LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
        LayerShell.Window.margins.bottom: 4
        LayerShell.Window.layer: LayerShell.Window.LayerTop
        LayerShell.Window.exclusionZone: 0
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false
        Rectangle {
            anchors.fill: parent
            radius: 1.5
            color: Kit.Theme.textTertiary
            HoverHandler {
                onHoveredChanged: if (hovered && !root.visible && !root.busy) {
                    root.hoverOpen = true
                    root.show()
                }
            }
        }
    }
    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["cheats"], function(data) {
            if (ticket !== root.revision || !root.visible) return
            if (data.ok === false) {
                root.status = data.message
                return
            }
            const different = data.app !== root.sheet.app || data.word !== root.sheet.word || data.target !== root.sheet.target
            root.sheet = data
            if (different) root.keyPage = 0
            if (!root.mine) {
                root.status = data.message
                if (different || lines.currentIndex < 0) lines.currentIndex = root.rows.length ? 0 : -1
            }
        })
    }
    function personal(action, args) {
        const ticket = ++personalRevision
        Kit.Theme.act("cheats", action, args, function(data) {
            if (ticket !== root.personalRevision || !root.visible || !root.mine) return
            root.status = data.message || ""
            if (!data.ok) return
            root.saved = data.rows
            root.adding = false
            nickname.clear()
            command.clear()
            lines.currentIndex = root.saved.length ? 0 : -1
            lines.forceActiveFocus()
        })
    }
    function section(personalLines) {
        deliveryError = ""
        mine = personalLines
        status = ""
        adding = false
        if (mine) personal("mine", {})
        else {
            saved = []
            refresh()
            lines.forceActiveFocus()
        }
    }
    function use(index) {
        if (busy || !rows[index]) return
        deliveryError = ""
        const row = rows[index]
        delivery = mine ? {id: row.id, line: row.line, target: sheet.target} :
                          {word: sheet.word, index: index, line: row.line, target: sheet.target}
        busy = true
        hide()
        afterHide.start()
    }
    Timer {
        id: afterHide
        interval: 160
        onTriggered: {
            const args = root.delivery
            root.delivery = null
            Kit.Theme.act("cheats", "put", args, function(data) {
                root.busy = false
                if (!data.ok) {
                    root.show()
                    root.deliveryError = data.message
                }
            })
        }
    }
    function moveKeyPage(direction) {
        keyPage = (keyPage + direction + keyPages) % keyPages
    }
    onKeyPagesChanged: if (keyPage >= keyPages) keyPage = 0
    onVisibleChanged: {
        if (visible) {
            keyPage = 0
            section(false)
        } else {
            ++revision
            ++personalRevision
            saved = []
            adding = mine = hoverOpen = false
            nickname.clear()
            command.clear()
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "front" || area === "cheats")) root.refresh()
        }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 10
        GridLayout {
            Layout.fillWidth: true
            columns: root.small ? 1 : 2
            RowLayout {
                Layout.fillWidth: true
                Kit.Icon { name: root.sheet.app === "konsole" ? "terminal-window" : "keyboard" }
                Words {
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.section
                    font.weight: Font.DemiBold
                    text: root.sheet.word ? root.sheet.word + " in Terminal" : root.sheet.name
                    elide: Text.ElideRight
                    maximumLineCount: 1
                }
                Kit.Button { visible: root.small; glyph: "x"; Accessible.name: "Close"; onClicked: root.hide() }
            }
            Flow {
                Layout.fillWidth: true
                Layout.preferredWidth: rowTabs.implicitWidth + mineTab.implicitWidth + manual.implicitWidth + closeTab.implicitWidth + 18
                Layout.preferredHeight: implicitHeight
                spacing: 4
                Kit.Button {
                    id: rowTabs
                    text: "Keys and commands"
                    kind: "tab"
                    checked: !root.mine
                    onClicked: root.section(false)
                }
                Kit.Button {
                    id: mineTab
                    text: "My own"
                    kind: "tab"
                    checked: root.mine
                    onClicked: root.section(true)
                }
                Kit.Button {
                    id: manual
                    text: "Full manual"
                    kind: "tab"
                    enabled: !!root.sheet.word
                    onClicked: Kit.Theme.act("cheats", "manual", {word: root.sheet.word}, function(data) {
                        if (data.ok) root.hide()
                        else root.status = data.message
                    })
                }
                Kit.Button {
                    id: closeTab
                    visible: !root.small
                    kind: "icon"
                    glyph: "x"
                    Accessible.name: "Close"
                    onClicked: root.hide()
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            visible: !root.mine
            spacing: 6
            Kit.Button {
                visible: root.keyPages > 1
                kind: "icon"
                glyph: "caret-left"
                Accessible.name: "Previous shortcuts"
                onClicked: root.moveKeyPage(-1)
            }
            Repeater {
                model: root.sheet.keys.slice(root.keyPage * root.perPage, (root.keyPage + 1) * root.perPage)
                delegate: Rectangle {
                    id: shortcut
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.minimumWidth: 0
                    implicitHeight: Math.max(74, Kit.Theme.body * 5 + 10)
                    color: Kit.Theme.surfaceRaised
                    radius: 10
                    ColumnLayout {
                        anchors.fill: parent
                        anchors.margins: 9
                        spacing: 4
                        Flow {
                            Layout.fillWidth: true
                            spacing: 4
                            Accessible.role: Accessible.StaticText
                            Accessible.name: shortcut.modelData.keys
                            Repeater {
                                model: shortcut.modelData.keys.split("+")
                                delegate: Kit.Key { required property string modelData; text: modelData }
                            }
                        }
                        Words {
                            Layout.fillWidth: true
                            text: shortcut.modelData.title
                            maximumLineCount: 2
                            elide: Text.ElideRight
                        }
                    }
                }
            }
            Kit.Button {
                visible: root.keyPages > 1
                kind: "icon"
                glyph: "caret-right"
                Accessible.name: "Next shortcuts"
                onClicked: root.moveKeyPage(1)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            visible: root.mine && !root.adding
            Words { Layout.fillWidth: true; text: "Saved on this desk. Keep passwords out of these lines." }
            Kit.Button {
                text: "Add a line"
                glyph: "plus"
                onClicked: { root.adding = true; nickname.forceActiveFocus() }
            }
        }
        GridLayout {
            visible: root.adding
            Layout.fillWidth: true
            columns: root.small ? 1 : 3
            Kit.Field { id: nickname; Layout.fillWidth: true; placeholderText: "Name"; maximumLength: 90 }
            Kit.Field {
                id: command
                Layout.fillWidth: true
                Layout.preferredWidth: 390
                Layout.minimumWidth: 0
                font.family: Kit.Theme.mono
                placeholderText: "Command"
                maximumLength: 480
                onAccepted: if (save.enabled) save.click()
            }
            RowLayout {
                Kit.Button {
                    id: save
                    kind: "primary"
                    text: "Save"
                    enabled: !!nickname.text.trim() && !!command.text.trim()
                    onClicked: root.personal("add", {title: nickname.text, line: command.text})
                }
                Kit.Button { text: "Cancel"; onClicked: { root.adding = false; lines.forceActiveFocus() } }
            }
        }
        Words {
            visible: !!text
            Layout.fillWidth: true
            color: Kit.Theme.textSecondary
            text: root.deliveryError || root.status || (root.rows.length || root.adding ? "" : root.mine ? "No saved lines yet." :
                root.sheet.app === "konsole" ? "Try typing ls at the prompt for offline examples." :
                "Use the arrows to see more keys. Open Terminal for command examples.")
        }
        ListView {
            id: lines
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 0
            clip: true
            focus: true
            model: root.rows
            spacing: 3
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            Keys.onReturnPressed: root.use(currentIndex)
            Keys.onEnterPressed: root.use(currentIndex)
            Keys.onLeftPressed: if (!root.mine) root.moveKeyPage(-1)
            Keys.onRightPressed: if (!root.mine) root.moveKeyPage(1)
            delegate: Rectangle {
                id: row
                required property var modelData
                required property int index
                width: lines.width
                height: Math.max(36, info.implicitHeight + 12)
                radius: 6
                color: row.ListView.isCurrentItem ? Kit.Theme.accentSoft :
                       pointer.hovered ? Kit.Theme.surfaceHover : "transparent"
                HoverHandler { id: pointer }
                RowLayout {
                    id: info
                    width: parent.width - 16
                    x: 8
                    y: 6
                    GridLayout {
                        columns: root.small ? 1 : 2
                        Layout.fillWidth: true
                        Words {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 300
                            Layout.minimumWidth: 0
                            textFormat: Text.StyledText
                            text: Kit.Theme.command(row.modelData.line)
                            font.family: Kit.Theme.mono
                            color: Kit.Theme.codeCommand
                        }
                        Words {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 395
                            Layout.minimumWidth: 0
                            text: row.modelData.title
                            color: Kit.Theme.textSecondary
                        }
                        TapHandler { onTapped: { lines.currentIndex = row.index; lines.forceActiveFocus() } }
                    }
                    Kit.Button {
                        visible: row.ListView.isCurrentItem || pointer.hovered
                        text: root.small ? "" : "Put in Terminal"
                        glyph: root.small ? "terminal-window" : ""
                        Accessible.name: "Put in Terminal"
                        onClicked: root.use(row.index)
                    }
                    Kit.Button {
                        visible: root.mine
                        kind: "icon"
                        glyph: "trash"
                        Accessible.name: "Remove " + row.modelData.title
                        onClicked: root.personal("remove", {id: row.modelData.id})
                    }
                }
            }
        }
        GridLayout {
            Layout.fillWidth: true
            columns: root.small ? 1 : 2
            Words {
                Layout.fillWidth: true
                text: "Enter puts the line in Terminal. It never runs by itself."
                color: Kit.Theme.textSecondary
                font.pixelSize: Kit.Theme.caption
            }
            Words { text: "From tldr-pages, CC BY 4.0"; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
        }
    }
}
