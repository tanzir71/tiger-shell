pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window as Windows
import QtQuick.Controls.Basic as C
import QtQml as Qml
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

// The hover surface never owns the keyboard. Only the Super+/ view takes
// numbers and Escape. It is hidden before sending a numbered shortcut.
Kit.Panel {
    id: root
    title: "Shortcut"
    property bool fullVisible: false
    property bool fullScreenApp: false
    property bool numbered: false
    property bool expanded: false
    property bool deskTab: false
    property bool sending: false
    property bool lineMenu: false
    property bool places: false
    property bool atPointer: false
    property int pointerX: 0
    property int pointerY: 0
    property string place: "middle"
    property var preferences: ({})
    property bool enabledForApp: true
    property string notice: ""
    property string error: ""
    property string tick: ""
    property var queued: null
    property var sent: null
    property var sheet: ({keys: [], deskKeys: [], line: {}, name: "", window: ""})
    property int ticket: 0
    property int fetch: 0
    signal fullSheet()
    signal edit(var sheet, var row)

    readonly property real s: Math.min(Kit.Theme.scale, (screen.width - 64) / (atPointer ? 358 : 528))
    readonly property int columns: atPointer ? 2 : 3
    readonly property var entries: (deskTab ? sheet.deskKeys : sheet.keys) || []
    readonly property var regular: entries.filter(row => !row.more)
    readonly property var top: atPointer && regular.length >= 5 ?
                                   [regular[0], regular[1], regular[3], regular[4]] : regular.slice(0, 2 * columns)
    readonly property var more: entries.filter(row => row.more).concat(regular.slice(2 * columns)).slice(0, 6)
    readonly property bool warning: !!notice || !!sheet.unknown
    readonly property bool command: !warning && !deskTab && !!sheet.word
    readonly property bool disabled: !!notice && notice !== "unknown"
    readonly property var shown: warning ? top.slice(0, columns) : expanded ? more.concat(top) : top
    readonly property int rowCount: Math.max(1, Math.ceil(shown.length / columns))
    readonly property int jump: warning ? 57 : command ? 48 : 0
    readonly property int anchor: LayerShell.Window.AnchorBottom | (place === "left" ? LayerShell.Window.AnchorLeft :
                                     place === "right" ? LayerShell.Window.AnchorRight : 0)
    readonly property string appName: sheet.unknown || sheet.name || "The desk"
    interactive: numbered
    escapeCloses: false
    fill: "transparent"
    width: Kit.Theme.hold(Math.round((lineMenu ? places ? 326 : 200 : atPointer ? 358 : 528) * s), atPointer || lineMenu ? 502 : screen.width - 64)
    height: Math.round((lineMenu ? 123 : 54 + rowCount * 52 + jump) * s) + (atPointer ? 0 : 22)
    edge: atPointer ? LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft : anchor
    gap: atPointer ? Math.max(8, Math.min(screen.height - height - 8, pointerY - height - 4)) : 0
    leftGap: atPointer ? Math.max(8, Math.min(screen.width - width - 8, pointerX + 6)) : place === "left" ? 12 : 0
    LayerShell.Window.margins.bottom: 0
    LayerShell.Window.margins.right: !atPointer && place === "right" ? 12 : 0
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: numbered ? LayerShell.Window.KeyboardInteractivityExclusive
                                                       : LayerShell.Window.KeyboardInteractivityNone

    function openByKey() {
        if (visible) { hide(); return }
        if (fullVisible) { fullSheet(); return }
        openPanel(true, false)
    }
    function point(x, y) {
        if (visible) { hide(); return }
        pointerX = x
        pointerY = y
        openPanel(false, false, false, true)
    }
    function openPanel(byKey, menu, hover = false, floating = false) {
        const request = ++ticket
        Kit.Theme.call("State", ["cheats"], data => {
            if (request !== root.ticket || data.ok === false || root.fullVisible) return
            if (byKey && data.app === "konsole") { root.fullSheet(); return }
            if (hover && (data.enabled === false || data.line?.opens === "key")) return
            if (floating && data.enabled === false) return
            root.atPointer = floating
            root.present(data, byKey, menu)
            if (hover) closeLater.restart()
        })
    }
    function present(data, byKey, menu) {
        sheet = data
        preferences = data.line || {}
        place = preferences.place || "middle"
        fullScreenApp = !!data.fullScreen
        numbered = !!byKey
        expanded = places = false
        lineMenu = !!menu
        deskTab = !!data.unknown || data.app === "desk" || !data.keys.length
        queued = null
        notice = data.private ? "private" : ""
        tick = error = ""
        show()
        if (numbered) {
            requestActivate()
            keys.forceActiveFocus()
        }
    }
    function updateWindow() {
        const request = ++fetch
        Kit.Theme.call("State", ["front"], d => {
            if (request !== root.fetch || d.ok === false) return
            // KWin briefly reports the exclusive number layer as the active window.
            // The service still requires the original window after this layer hides.
            if (root.visible && root.numbered && d.panel) return
            root.fullScreenApp = !!d.fullScreen
            if (!root.visible) root.readLine()
            if (!root.visible || root.sending || !root.sheet.window) return
            if (d.window !== root.sheet.window) {
                root.notice = "changed"
                root.queued = null
            }
        })
    }
    function readLine() {
        Kit.Theme.call("State", ["cheats"], data => {
            if (data.ok === false || root.visible) return
            root.preferences = data.line || {}
            root.place = root.preferences.place || "middle"
            root.enabledForApp = data.enabled !== false
        })
    }
    function change(action, args, done) {
        Kit.Theme.act("cheats", action, args, data => {
            if (data.ok) done()
            else { root.error = data.message; root.notice = "error" }
        })
    }
    function configure(row) {
        const choice = deskTab && !sheet.unknown ? Object.assign({}, sheet, {app: "desk", name: "The desk", keys: sheet.deskKeys}) : sheet
        hide()
        edit(choice, row || null)
    }
    function fromSheet(data, row) {
        if (sending) return
        atPointer = false
        present(data, true, false)
        choose(row)
    }
    function choose(row) {
        if (sending || disabled || !row) return
        if (sheet.line?.press === false) {
            notice = "error"
            error = "Pressing keys is off in Shortcut settings."
            return
        }
        if (sheet.line?.press !== true) {
            queued = row
            notice = "allow"
            return
        }
        send(row)
    }
    function allow() {
        const row = queued
        if (numbered) hide()
        consent.row = row
        consent.interval = numbered ? 90 : 0
        consent.restart()
    }
    Timer {
        id: consent
        property var row
        onTriggered: root.change("allow", {target: root.sheet.window}, () => {
            root.sheet = Object.assign({}, root.sheet, {line: Object.assign({}, root.sheet.line, {press: true})})
            root.notice = ""
            root.queued = null
            if (consent.row) root.send(consent.row)
        })
    }
    function send(row) {
        const keyboard = numbered
        const target = sheet.window
        sending = true
        if (keyboard) hide()
        // Give the compositor time to release the exclusive keyboard layer.
        deliver.action = () => Kit.Theme.act("cheats", "press", {target: target, id: row.id}, data => {
            root.sending = false
            if (!data.ok) {
                root.error = data.message
                root.notice = data.message.includes("password") ? "private" :
                              data.message.includes("in front") ? "changed" : "error"
                if (!root.visible) { root.numbered = false; root.show() }
            } else if (keyboard || !root.visible) {
                root.sent = row
                toast.restart()
            } else {
                root.tick = row.id
                clearTick.restart()
                if (data.changed) root.notice = "changed"
            }
        })
        deliver.interval = keyboard ? 90 : 0
        deliver.restart()
    }
    function words(row) {
        if (row?.text) return "Type words"
        if (row?.open) return "Open"
        return (row?.keys || "").replace(/Meta/g, "Super").replace(/\+/g, " ")
    }
    function listAction(action) {
        if (action === "position") { places = !places; return }
        if (action === "hide") { pause.restart(); hide(); return }
        if (action === "settings") { configure(null); return }
        if (action === "list") { hide(); fullSheet(); return }
        change("place", {value: action}, () => { root.place = action; root.hide() })
    }
    onVisibleChanged: if (!visible) {
        ++ticket
        closeLater.stop()
        tileMenu.close()
        if (!sending) queued = null
    }
    Component.onCompleted: updateWindow()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "front") root.updateWindow()
            if (area === "cheats" && !root.visible) root.readLine()
            if (area === "cheats" && root.visible && root.sheet.app === "konsole" && !root.sending && !root.notice)
                root.openPanel(root.numbered, false, false, root.atPointer)
        }
    }
    Timer { id: deliver; property var action; onTriggered: action() }
    Timer { id: clearTick; interval: 600; onTriggered: root.tick = "" }
    Timer { id: toast; interval: 1000; onTriggered: root.sent = null }
    Timer { id: pause; interval: 3600000 }
    Timer {
        id: closeLater
        interval: 280
        onTriggered: if (!root.numbered && !inside.hovered && !tileMenu.visible && !root.sending) root.hide()
    }
    HoverHandler {
        id: inside
        onHoveredChanged: if (hovered) closeLater.stop(); else closeLater.restart()
    }
    Item {
        id: keys
        anchors.fill: parent
        focus: root.numbered
        Keys.onEscapePressed: root.hide()
        Keys.onPressed: event => {
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_6 && !event.isAutoRepeat) {
                event.accepted = true
                root.choose(root.top[event.key - Qt.Key_1])
            }
        }
    }
    component Label: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Math.round(12 * root.s)
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Line: Rectangle {
        property bool bright: true
        color: bright ? Kit.Theme.textPrimary : Kit.Theme.textTertiary
        width: bright ? 88 : 72
        height: bright ? 4 : 3
        radius: 2
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        x: root.place === "left" ? 0 : root.place === "right" ? parent.width - width : (parent.width - width) / 2
    }
    Windows.Window {
        id: handle
        transientParent: null
        title: "Shortcut"
        visible: !root.visible && !root.fullVisible && !root.fullScreenApp && !pause.running &&
                 root.preferences.show !== false && root.enabledForApp
        flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        color: "transparent"
        readonly property bool hint: near.hovered && root.preferences.opens === "key" && !toast.running
        width: toast.running ? Math.max(130, receipt.implicitWidth + 16) : hint ? help.implicitWidth + 16 : 104
        height: toast.running || hint ? Math.max(38, help.implicitHeight + 20) : 10
        LayerShell.Window.scope: "tiger-shortcut-line"
        LayerShell.Window.anchors: root.anchor
        LayerShell.Window.margins.left: root.place === "left" ? 12 : 0
        LayerShell.Window.margins.right: root.place === "right" ? 12 : 0
        // Plasma's transparent dock padding can otherwise win the first
        // hover when it starts after this window. The line is only 10 px tall.
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.activateOnShow: false
        Line { bright: near.hovered || toast.running }
        Rectangle {
            visible: handle.hint
            width: parent.width; height: help.implicitHeight + 6
            radius: 6; color: Kit.Theme.surfaceMenu
            Row {
                id: help
                anchors.centerIn: parent
                spacing: 8
                Label { text: "Shortcut"; anchors.verticalCenter: parent.verticalCenter }
                Row {
                    spacing: 8
                    Kit.Key { text: "Super" }
                    Kit.Key { text: "/" }
                }
            }
        }
        Rectangle {
            visible: toast.running
            width: parent.width; height: 24
            radius: 6; color: Kit.Theme.surfaceMenu
            Row {
                id: receipt
                anchors.centerIn: parent
                spacing: 8
                Kit.Icon { anchors.verticalCenter: parent.verticalCenter; name: "check"; tint: Kit.Theme.stateOk; edge: 12 }
                Label { text: root.sent?.title || "" }
                Label { text: root.words(root.sent); color: Kit.Theme.textTertiary; font.family: Kit.Theme.mono; font.pixelSize: 11 }
            }
        }
        Timer {
            id: wait
            interval: root.preferences.wait === "short" ? 60 : root.preferences.wait === "long" ? 360 : 120
            onTriggered: if (near.hovered && !root.sending && root.preferences.opens !== "key") root.openPanel(false, false, true)
        }
        HoverHandler {
            id: near
            onHoveredChanged: {
                if (hovered) wait.restart()
                else { wait.stop(); if (!root.visible && !root.sending) ++root.ticket }
            }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: mouse => { wait.stop(); root.openPanel(false, mouse.button === Qt.RightButton) }
        }
    }
    Line { visible: !root.fullScreenApp && !root.atPointer }
    Rectangle {
        id: card
        visible: !root.lineMenu
        width: root.width
        height: root.height - (root.atPointer ? 0 : 22)
        color: Kit.Theme.surfaceMenu
        radius: 14
        Rectangle {
            id: message
            visible: root.warning || root.command
            x: 12 * root.s; y: x
            height: (root.warning ? 47 : 38) * root.s
            width: parent.width - 2 * x
            color: Kit.Theme.surfaceRaised
            radius: 8
            Kit.Icon {
                visible: root.warning
                x: 12 * root.s; anchors.verticalCenter: parent.verticalCenter
                edge: Kit.Theme.grow(16, 20)
                name: root.notice === "private" ? "lock-simple" : root.notice === "changed" || root.notice === "error" ? "warning" : "keyboard"
                tint: root.notice === "allow" ? Kit.Theme.accentBase : name === "warning" ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
            }
            Column {
                visible: root.warning
                x: 38 * root.s; width: buttons.x - x - 8
                anchors.verticalCenter: parent.verticalCenter
                spacing: 1
                Label {
                    width: parent.width; font.weight: Font.Medium
                    text: root.notice === "allow" ? "Let Shortcut press keys for you?" :
                          root.notice === "private" ? "Not while a password is being typed" :
                          root.notice === "changed" ? root.appName + " is no longer in front" :
                          root.notice === "error" ? "Could not press the keys" : "No keys for " + root.appName + " yet"
                }
                Label {
                    width: parent.width; font.pixelSize: Math.round(11 * root.s); color: Kit.Theme.textSecondary
                    text: root.notice === "allow" ? "Only the tile you press, only in the app in front." :
                          root.notice === "private" ? "Press the keys yourself." :
                          root.notice === "changed" ? "Nothing was pressed." : root.notice === "error" ? root.error :
                          "Add the ones you use. It takes a minute."
                }
            }
            Row {
                visible: root.command
                x: 12 * root.s; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                Label { text: root.sheet.word || ""; color: Kit.Theme.codeCommand; font.family: Kit.Theme.mono }
                Label { text: (root.sheet.examples?.length || 0) + " ready lines for it"; color: Kit.Theme.textSecondary }
            }
            Row {
                id: buttons
                anchors.right: parent.right; anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6
                Kit.Button {
                    visible: root.notice === "allow"
                    text: "Not now"
                    surface: Kit.Theme.surfaceHover
                    onClicked: { root.queued = null; root.notice = "" }
                }
                Kit.Button {
                    visible: root.notice !== "private"
                    text: root.command ? "See them" : root.notice === "allow" ? "Allow" :
                          root.notice === "changed" ? "Show " + root.appName : root.notice === "error" ? "Close" : "Add keys"
                    kind: root.notice === "allow" ? "primary" : "quiet"
                    surface: Kit.Theme.surfaceHover
                    onClicked: {
                        if (root.command) { root.hide(); root.fullSheet() }
                        else if (root.notice === "allow") root.allow()
                        else if (root.notice === "changed") root.change("show", {target: root.sheet.window}, () => root.hide())
                        else if (root.notice === "error") root.hide()
                        else root.configure(null)
                    }
                }
            }
        }
        Grid {
            x: 12 * root.s
            y: (12 + root.jump) * root.s
            columns: root.columns
            spacing: Kit.Theme.hold(6)
            Repeater {
                model: root.shown
                delegate: Rectangle {
                    id: tile
                    required property var modelData
                    required property int index
                    readonly property bool sent: !!root.tick && root.tick === modelData.id
                    width: Math.round(164 * root.s)
                    height: Math.round(46 * root.s)
                    color: hover.hovered && !root.disabled ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                    radius: 8
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.title + " " + root.words(modelData)
                    Accessible.onPressAction: root.choose(modelData)
                    HoverHandler { id: hover }
                    MouseArea {
                        anchors.fill: parent
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        enabled: !root.disabled
                        onClicked: mouse => {
                            if (mouse.button === Qt.LeftButton) root.choose(tile.modelData)
                            else {
                                tileMenu.row = tile.modelData
                                const p = mapToItem(root.contentItem, mouse.x, mouse.y)
                                tileMenu.popup(p.x, p.y)
                            }
                        }
                    }
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 10 * root.s
                        width: parent.width - (tile.sent || root.numbered ? 40 : 20) * root.s
                        spacing: 1
                        Label {
                            width: parent.width; text: tile.modelData.title; font.weight: Font.Medium
                            color: root.disabled ? Kit.Theme.textTertiary : Kit.Theme.textPrimary
                        }
                        Label {
                            width: parent.width; text: root.words(tile.modelData)
                            color: tile.sent ? Kit.Theme.stateOk : root.disabled ? Kit.Theme.textTertiary : Kit.Theme.textSecondary
                            font.family: Kit.Theme.mono; font.pixelSize: Math.round(11 * root.s)
                        }
                    }
                    Label {
                        visible: root.numbered && !tile.sent && text.length > 0
                        readonly property int number: tile.index + 1 - (root.expanded && !root.warning ? root.more.length : 0)
                        text: number > 0 ? String(number) : ""
                        anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                        color: Kit.Theme.textTertiary; font.family: Kit.Theme.mono; font.pixelSize: Math.round(11 * root.s)
                    }
                    Kit.Icon {
                        visible: tile.sent
                        anchors.right: parent.right; anchors.rightMargin: 10; anchors.verticalCenter: parent.verticalCenter
                        name: "check"; tint: Kit.Theme.stateOk; edge: Kit.Theme.grow(14, 20)
                    }
                }
            }
        }
        Row {
            id: tabs
            x: 12 * root.s
            anchors.bottom: parent.bottom; anchors.bottomMargin: Kit.Theme.hold(10)
            spacing: 4
            Repeater {
                model: [root.appName, "The desk"]
                delegate: C.AbstractButton {
                    id: tab
                    required property int index
                    required property string modelData
                    visible: index === 1 || root.sheet.app !== "desk" || !!root.sheet.unknown
                    readonly property bool selected: root.deskTab === (index === 1)
                    height: Math.round(26 * root.s)
                    width: Math.min(156 * root.s, tabName.implicitWidth + 12 * root.s)
                    Accessible.name: modelData
                    onClicked: {
                        if (!index && root.sheet.unknown) { root.configure(null); return }
                        root.deskTab = index === 1
                        root.expanded = false
                    }
                    background: Rectangle { radius: 6; color: tab.selected || tab.hovered ? Kit.Theme.surfaceHover : "transparent" }
                    contentItem: Row {
                        id: tabName
                        spacing: Kit.Theme.hold(7)
                        leftPadding: 6 * root.s
                        Image {
                            anchors.verticalCenter: parent.verticalCenter
                            width: (tab.index ? 13 : 16) * root.s; height: width
                            source: "image://tiger/app/" + (tab.index ? "tiger-shell" : root.sheet.unknown ? "application-x-executable" : root.sheet.app || "dolphin")
                        }
                        Label {
                            anchors.verticalCenter: parent.verticalCenter
                            text: tab.modelData; color: tab.selected ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                            width: Math.min(implicitWidth, 108 * root.s)
                        }
                    }
                }
            }
        }
        Row {
            anchors.right: parent.right; anchors.rightMargin: Kit.Theme.hold(12)
            anchors.verticalCenter: tabs.verticalCenter
            spacing: 6
            Kit.Button {
                visible: !root.warning && root.more.length > 0 && !root.atPointer
                kind: "icon"
                text: root.expanded ? "Fewer" : "All " + root.entries.length
                rightPadding: 22 * root.s
                Kit.Icon {
                    anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 4
                    edge: Kit.Theme.grow(12, 20); tint: Kit.Theme.textTertiary
                    name: "caret-down"
                    rotation: root.expanded ? 0 : 180
                }
                onClicked: {
                    if (!root.expanded && root.entries.length > root.top.length + root.more.length) {
                        root.hide()
                        root.fullSheet()
                    } else root.expanded = !root.expanded
                }
            }
            Kit.Button {
                kind: "icon"; glyph: "note-pencil"; Accessible.name: "Edit shortcuts"
                implicitWidth: Math.round(26 * root.s)
                onClicked: root.configure(null)
            }
        }
    }
    Kit.ActionMenu {
        id: tileMenu
        property var row: null
        paper: Kit.Theme.surfaceMenu; ink: Kit.Theme.textPrimary; muted: Kit.Theme.textTertiary
        accent: Kit.Theme.accentBase; onAccent: Kit.Theme.accentOn; textScale: root.s
        actions: [{id:"edit", label:"Change it"}, {id:"move", label: row?.more ? "Show on hover" : "Move to the full list"},
                  {id:"copy", label:"Copy the keys"}, {id:"deleteKey", label:"Remove", divider:true}]
        onChosen: action => {
            if (action === "edit") root.configure(row)
            else if (action === "copy") desk.copy(row.keys || row.text || row.open)
            else root.change(action, {id: row.id, app: row.app}, () => root.openPanel(root.numbered, false))
        }
    }
    component Options: Rectangle {
        required property var options
        height: (10 + options.length * 26 + (options.length === 4 ? 9 : 0)) * root.s
        radius: 10
        color: Kit.Theme.surfaceMenu
        Column {
            x: 5 * root.s; y: x
            Repeater {
                model: parent.parent.options
                delegate: Rectangle {
                    id: choice
                    required property var modelData
                    required property int index
                    readonly property bool sub: modelData.id === "position"
                    readonly property bool marked: over.hovered || sub && root.places
                    width: parent.parent.width - 10 * root.s
                    height: (index === 3 ? 35 : 26) * root.s
                    color: "transparent"
                    Rectangle { visible: choice.index === 3; y: 4; height: 1; width: parent.width; color: Kit.Theme.lineHairline }
                    Rectangle {
                        anchors.bottom: parent.bottom
                        width: parent.width; height: 26 * root.s
                        radius: 6; color: choice.marked ? Kit.Theme.accentBase : "transparent"
                        Label {
                            anchors.verticalCenter: parent.verticalCenter
                            x: (choice.modelData.position ? 28 : 8) * root.s
                            color: choice.marked ? Kit.Theme.accentOn : Kit.Theme.textPrimary
                            text: choice.modelData.label
                        }
                        Kit.Icon {
                            visible: choice.sub || choice.modelData.id === root.place
                            name: choice.sub ? "caret-right" : "check"
                            edge: 12 * root.s; tint: choice.sub ? Kit.Theme.textTertiary : Kit.Theme.textPrimary
                            anchors.verticalCenter: parent.verticalCenter
                            x: choice.sub ? parent.width - 20 * root.s : 8 * root.s
                        }
                    }
                    HoverHandler { id: over; onHoveredChanged: if (hovered && choice.sub) root.places = true }
                    TapHandler { onTapped: root.listAction(choice.modelData.id) }
                }
            }
        }
    }
    Options {
        visible: root.lineMenu
        width: 200 * root.s
        options: [{id:"list",label:"Keys for " + root.appName + "…"}, {id:"position",label:"Where the line is"},
                  {id:"hide",label:"Hide for an hour"}, {id:"settings",label:"Shortcut settings"}]
    }
    Options {
        visible: root.lineMenu && root.places
        x: 196 * root.s; y: 22 * root.s; width: 130 * root.s
        options: [{id:"left", label:"Left", position:true}, {id:"middle",label:"Middle",position:true},
                  {id:"right",label:"Right",position:true}]
    }
}
