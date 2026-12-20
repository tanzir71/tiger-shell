pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Quick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "X-ray"
    edge: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    leftGap: screen.width > 720 ? 88 : 8
    gap: 4
    escapeCloses: false
    showDownCard: false
    property var menu: ({})
    property bool sending: false
    property bool showApps: false
    property bool hint: false
    property string message: ""
    property int revision: 0
    readonly property bool down: Kit.Theme.serviceDown
    readonly property bool card: down || !!menu.why
    readonly property bool compact: screen.width < 1280
    // At the smaller width, put the four shortest examples first. The rest stay within reach by scrolling.
    readonly property bool smallFiles: compact && menu.app === "dolphin"
    readonly property var rows: {
        const all = menu.rows || []
        if (!smallFiles || all.length < 7) return all
        return [all[0], all[2], all[3], all[6], all[1], all[4], all[5], ...all.slice(7)]
    }
    readonly property var selected: rows[list.currentIndex]
    readonly property bool needsFile: hint || selected?.disabled === "Needs a file"
    readonly property bool canUse: !!selected && !selected.disabled && !hint && !card
    readonly property bool changes: canUse && selected.changes !== "Nothing"
    readonly property int line: Math.round(26 * Kit.Theme.scale)
    width: Math.min((card ? 360 : compact ? 356 : 520) * Kit.Theme.scale, screen.width - leftGap - 12)
    height: Math.min(screen.height - 96, card ? empty.implicitHeight + 34 :
                     (compact ? 4 * line + 9 : 7 * line + 18) + 11 + footer.implicitHeight + 7)

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["xray"], function(data) {
            if (root.revision !== ticket || data.down) return
            if (data.ok === false) {
                root.message = data.message
                return
            }
            if (!data.enabled) {
                root.hide()
                root.menu = {}
                return
            }
            const same = data.window === root.menu.window && data.app === root.menu.app &&
                         data.file === root.menu.file && data.why === root.menu.why
            const previous = list.currentIndex
            root.menu = data
            if (!same) {
                root.message = ""
                root.showApps = false
                root.hint = data.app === "dolphin" && !data.file
                copied.stop()
                list.positionViewAtBeginning()
            }
            list.currentIndex = same ? previous : data.app !== "dolphin" ? 0 :
                                root.smallFiles ? (data.file ? 1 : 0) : data.file ? 2 : 1
            if (!root.visible) root.show()
            if (!same && !root.card) list.forceActiveFocus()
        })
    }
    Component.onCompleted: refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "xray" || (root.visible && area === "front")) root.refresh()
        }
    }
    Quick.Shortcut {
        enabled: root.visible
        sequence: "Escape"
        onActivated: {
            if (root.down) root.hide()
            else Kit.Theme.call("Set", ["xray", "off"], function(result) {
                if (!result.ok) root.message = result.message
            })
        }
    }
    DropArea {
        anchors.fill: parent
        enabled: !root.down
        onEntered: drag => { drag.accepted = drag.hasUrls && drag.urls.length === 1 }
        onDropped: drop => {
            const path = desk.localPath(drop.urls[0])
            if (!path) {
                root.message = "Drop one local file here."
                return
            }
            drop.accept(Qt.CopyAction)
            Kit.Theme.act("xray", "file", {path: path}, result => {
                if (!result.ok) root.message = result.message
            })
        }
    }
    function openApp(id) {
        Kit.Theme.call("Open", ["app:org.kde." + id, "open"], result => {
            if (!result.ok) root.message = result.message
        })
    }
    function choose(index) {
        list.currentIndex = index
        hint = false
        message = ""
        copied.stop()
        list.forceActiveFocus()
    }
    function move(by) {
        for (let i = list.currentIndex + by; i >= 0 && i < rows.length; i += by) {
            if (!rows[i].disabled) { choose(i); return }
        }
    }
    function copyLine() {
        if (!canUse) return
        desk.copy(selected.command)
        copied.restart()
    }
    Timer { id: copied; interval: 1600 }
    function putLine() {
        if (!canUse || sending) return
        sending = true
        const line = selected.command
        Kit.Theme.call("Put", [line], function(result) {
            root.sending = false
            if (root.selected?.command === line) root.message = result.message
        })
    }
    component Words: Text {
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        lineHeightMode: Text.FixedHeight
        lineHeight: Math.round(16 * Kit.Theme.scale)
        elide: Text.ElideRight
    }
    ColumnLayout {
        id: empty
        visible: root.card
        x: 18
        y: 18
        width: parent.width - 36
        spacing: 4
        Words {
            Layout.fillWidth: true
            font.pixelSize: Kit.Theme.body
            font.weight: Font.DemiBold
            lineHeight: Math.round(18 * Kit.Theme.scale)
            text: root.down ? "The desk service stopped" : root.menu.why === "no-list" ?
                  "No commands for " + root.menu.name + " yet" : "Open an app first"
        }
        Words {
            Layout.fillWidth: true
            color: Kit.Theme.textSecondary
            elide: Text.ElideNone
            wrapMode: Text.Wrap
            text: root.down ? "Your apps and files are fine. Commands come back when it starts." :
                  root.message || (root.menu.why === "no-list" ?
                  (root.showApps ? root.menu.apps.join(", ") : "X-ray knows Files, Terminal, Browser, Kate and six more apps.") :
                  "X-ray shows what its menus do, as commands.")
        }
        Row {
            Layout.topMargin: 10
            spacing: 6
            Kit.Button {
                visible: root.down
                text: Kit.Theme.restarting ? "Starting…" : "Start it again"
                enabled: !Kit.Theme.restarting
                kind: "primary"
                onClicked: desk.restart()
            }
            Kit.Button {
                visible: !root.down && root.menu.why === "no-list"
                text: root.showApps ? "Hide the list" : "See the list"
                onClicked: root.showApps = !root.showApps
            }
            Kit.Button {
                visible: !root.down && root.menu.why === "nothing-in-front"
                text: "Open Files"
                onClicked: root.openApp("dolphin")
            }
            Kit.Button {
                visible: !root.down && root.menu.why === "nothing-in-front"
                text: "Open Terminal"
                onClicked: root.openApp("konsole")
            }
        }
    }
    ListView {
        id: list
        visible: !root.card
        x: 5
        y: 5
        width: parent.width - 10
        height: footer.y - y - 6
        model: root.rows
        clip: true
        focus: true
        activeFocusOnTab: true
        boundsBehavior: Flickable.StopAtBounds
        keyNavigationEnabled: false
        Keys.onDownPressed: root.move(1)
        Keys.onUpPressed: root.move(-1)
        Keys.onReturnPressed: if (root.canUse) copy.forceActiveFocus(Qt.TabFocusReason)
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Item {
            id: entry
            required property var modelData
            required property int index
            readonly property bool divider: root.menu.app === "dolphin" &&
                                            (root.smallFiles ? [3, 4, 7] : [2, 6, 7]).includes(index)
            readonly property bool chosen: index === list.currentIndex && !modelData.disabled
            width: list.width
            height: root.line + (divider ? 9 : 0)
            Rectangle {
                visible: entry.divider
                x: 8; y: 4
                width: parent.width - 16
                height: 1
                color: Kit.Theme.lineHairline
            }
            C.AbstractButton {
                id: row
                anchors.bottom: parent.bottom
                width: parent.width
                height: root.line
                leftPadding: 8
                rightPadding: 8
                hoverEnabled: true
                focusPolicy: Qt.NoFocus
                enabled: !entry.modelData.disabled
                Accessible.name: entry.modelData.title + ". " + (entry.modelData.disabled || entry.modelData.command)
                onClicked: root.choose(entry.index)
                Kit.Tip { text: entry.modelData.command; visible: row.hovered }
                background: Rectangle {
                    radius: 6
                    color: entry.chosen ? Kit.Theme.accentBase : row.hovered ? Kit.Theme.surfaceHover : "transparent"
                }
                contentItem: RowLayout {
                    spacing: 10
                    Words {
                        Layout.maximumWidth: list.width * .45
                        text: entry.modelData.title
                        font.pixelSize: Kit.Theme.body
                        color: !row.enabled ? Kit.Theme.textTertiary : entry.chosen ? Kit.Theme.accentOn : Kit.Theme.textPrimary
                    }
                    Words {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignRight
                        font.family: Kit.Theme.mono
                        readonly property string preview: entry.modelData.preview || entry.modelData.command
                        textFormat: entry.chosen || entry.modelData.disabled === "photos and documents only" ?
                                    Text.PlainText : Text.StyledText
                        text: entry.modelData.disabled === "photos and documents only" ? entry.modelData.disabled :
                              entry.chosen ? preview : Kit.Theme.command(preview)
                        color: !row.enabled ? Kit.Theme.textTertiary : entry.chosen ? Kit.Theme.accentOn : Kit.Theme.codeCommand
                    }
                }
            }
        }
    }
    ColumnLayout {
        id: footer
        visible: !root.card
        x: 13
        width: parent.width - 26
        y: root.height - implicitHeight - 8
        spacing: 0
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Kit.Theme.lineHairline }
        Words {
            Layout.topMargin: 11
            Layout.fillWidth: true
            color: Kit.Theme.textSecondary
            text: root.message || (root.needsFile ? "Choose a file in Files first. Then this row fills itself in." :
                  root.smallFiles && list.currentIndex === 1 ? root.selected?.explain.split(". ")[0] + "." :
                  root.selected?.disabled || root.selected?.explain || "")
            wrapMode: Text.Wrap
            elide: Text.ElideNone
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 1
            Layout.minimumHeight: Math.max(28, Kit.Theme.label + 12)
            spacing: 6
            Kit.Icon {
                name: !root.canUse ? "info" : root.changes ? "warning" : "shield-check"
                tint: fact.color
                edge: Kit.Theme.label + 2
            }
            Words {
                id: fact
                Layout.fillWidth: true
                color: !root.canUse ? Kit.Theme.textSecondary : root.changes ? Kit.Theme.stateWarn : Kit.Theme.stateOk
                text: root.needsFile ? "Needs a file" : !root.canUse ? root.selected?.disabled || "" :
                      root.changes ? "Changes " + root.selected.changes : "Only reads"
                wrapMode: Text.Wrap
                elide: Text.ElideNone
            }
            Kit.Button {
                id: copy
                visible: root.canUse
                kind: "link"
                text: copied.running ? "Copied" : "Copy"
                onClicked: root.copyLine()
            }
            Kit.Button {
                visible: root.canUse
                kind: "link"
                rightPadding: 0
                text: "Put in Terminal"
                enabled: !root.sending
                onClicked: root.putLine()
            }
        }
    }
}
