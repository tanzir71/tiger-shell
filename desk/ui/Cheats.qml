pragma ComponentBehavior: Bound
import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Shortcut"
    corner: 12
    edge: LayerShell.Window.AnchorBottom
    gap: 0
    readonly property real s: Kit.Theme.scale
    readonly property int bottom: wanted + 88 <= screen.height ? 76 : 10
    readonly property int wanted: head.height + body.implicitHeight + foot.height
    LayerShell.Window.margins.bottom: bottom
    LayerShell.Window.margins.right: 0
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: pinned ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                  : LayerShell.Window.KeyboardInteractivityExclusive
    width: Math.min(1000 * s, screen.width - 64)
    height: Math.min(wanted, screen.height - bottom - 12)
    property bool pinned: false
    property bool mine: false
    property bool adding: false
    property bool expanded: false
    property bool deskOnly: false
    property string removing: ""
    property int current: 0
    property int revision: 0
    property int personalRevision: 0
    property string status: ""
    property var sheet: ({app: "desk", name: "Desk", word: "", target: 0, keys: [], examples: []})
    property var saved: []
    property var delivery: null
    signal pressTile(var sheet, var row)
    readonly property bool narrow: width < 680 * s
    readonly property bool commandMissing: !deskOnly && !!sheet.unknownCommand
    readonly property bool noKeys: !deskOnly && (!!sheet.unknown || !sheet.keys.length)
    readonly property bool empty: mine ? !adding && !saved.length : commandMissing || noKeys
    readonly property var rows: mine ? saved : deskOnly ? [] : sheet.examples
    readonly property var keys: deskOnly ? sheet.deskKeys : sheet.keys
    readonly property var tiles: {
        if (mine || empty) return []
        if (sheet.word && !deskOnly) return keys.slice(0, 6)
        if (!expanded && keys.length > 12) return keys.slice(0, 11).concat([{count: keys.length - 11}])
        return keys
    }
    readonly property var parts: rows[0]?.parts || []
    readonly property string appName: deskOnly ? "The desk" : sheet.unknown || sheet.name
    readonly property string manualName: sheet.word || sheet.suggestion || ""
    readonly property string warning: "That line has a word after --password. Anyone who opens this file can read it."
    readonly property bool risky: /(?:^|\s)--password(?:=|\s+)\S/i.test(command.text)

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["cheats"], data => {
            if (ticket !== root.revision || !root.visible) return
            if (data.ok === false) { root.status = data.message; return }
            const old = root.sheet
            root.sheet = data
            if (data.app !== old.app || data.word !== old.word || data.window !== old.window) {
                root.expanded = root.deskOnly = false
                if (!root.mine) { root.current = 0; view.contentY = 0 }
            }
            if (!root.mine && data.message) root.status = data.message
        })
    }
    function personal(action, args, start = false) {
        const ticket = ++personalRevision
        Kit.Theme.act("cheats", action, args, data => {
            if (ticket !== root.personalRevision || !root.visible || !root.mine) return
            root.status = data.ok ? "" : data.message
            if (!data.ok) return
            root.saved = data.rows
            root.cancelEdit()
            root.current = 0
            view.contentY = 0
            if (start) root.beginEdit()
        })
    }
    function cancelEdit() {
        removing = ""
        adding = false
        nickname.clear()
        command.clear()
        view.forceActiveFocus()
    }
    function section(personalLines, start = false) {
        ++personalRevision
        cancelEdit()
        mine = personalLines
        deskOnly = false
        status = ""
        saved = []
        current = 0
        view.contentY = 0
        if (mine) personal("mine", {}, start)
        else refresh()
    }
    function beginEdit(title = "", line = sheet.word || "") {
        removing = ""
        adding = true
        nickname.text = title
        command.text = line
        nickname.forceActiveFocus()
        view.contentY = 0
    }
    function manual() {
        if (!sheet.manual) { status = "Type a command with a local manual in Terminal first."; return }
        Kit.Theme.act("cheats", "manual", {word: manualName}, data => {
            if (data.ok) root.hide()
            else root.status = data.message
        })
    }
    function choose(row) {
        if (!row || adding || removing || delivery) return
        if (row.count) { expanded = true; return }
        const data = sheet
        hide()
        pressTile(data, row)
    }
    function use(index) {
        const row = rows[index]
        if (delivery || !row || adding || removing) return
        delivery = mine ? {id: row.id, line: row.line, target: sheet.target} :
                          {word: sheet.word, index: index, line: row.line, target: sheet.target}
        hide()
        afterHide.start()
    }
    Timer {
        id: afterHide
        interval: 160
        onTriggered: Kit.Theme.act("cheats", "put", root.delivery, data => {
            root.delivery = null
            if (!data.ok) { root.show(); root.status = data.message }
        })
    }
    onVisibleChanged: {
        if (visible) {
            expanded = false
            section(false)
            requestActivate()
        } else {
            ++revision
            ++personalRevision
            pinned = mine = adding = false
            saved = []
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
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Caption: Words { font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textTertiary }
    component Rule: Rectangle { width: parent.width; height: 1; color: Kit.Theme.lineHairline }
    Item {
        id: head
        width: parent.width
        height: Math.round((root.narrow ? 92 : 53) * root.s)
        Item {
            id: identity
            x: 16 * root.s
            width: (root.narrow ? controls.x : tabs.x) - x - 8
            height: Math.round(52 * root.s)
            Image {
                id: icon
                visible: !root.sheet.unknown || root.deskOnly
                width: 22 * root.s; height: width
                anchors.verticalCenter: parent.verticalCenter
                source: "image://tiger/app/" + (root.deskOnly || root.sheet.app === "desk" ? "tiger-shell" : root.sheet.app)
                sourceSize.width: width
            }
            Kit.Icon {
                visible: !icon.visible
                edge: 14; name: "squares-four"; tint: Kit.Theme.textSecondary
                anchors.centerIn: icon
            }
            Words {
                id: nameLabel
                anchors.left: icon.right; anchors.leftMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                text: root.sheet.word || root.appName
                font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold
                width: Math.min(implicitWidth, Math.max(0, parent.width - x - (inApp.visible ? inApp.implicitWidth + 10 : 0)))
            }
            Words {
                id: inApp
                anchors.left: nameLabel.right; anchors.leftMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                visible: !!root.sheet.word && identity.width > 180 * root.s
                text: "in Terminal"; color: Kit.Theme.textTertiary
            }
        }
        Row {
            id: tabs
            y: (root.narrow ? 51 : 12) * root.s
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 4
            Kit.Button {
                text: head.width < 400 * root.s ? "Keys" : "Keys and commands"
                kind: "tab"; checked: !root.mine
                onClicked: root.section(false)
            }
            Kit.Button {
                text: "My own"; kind: "tab"; checked: root.mine
                onClicked: root.section(true)
            }
            Kit.Button {
                text: root.sheet.review ? "Review manual" : "Full manual"; kind: "tab"
                enabled: !!root.sheet.manual
                onClicked: root.manual()
            }
        }
        Row {
            id: controls
            anchors.right: parent.right; anchors.rightMargin: Kit.Theme.hold(14)
            y: (identity.height - height) / 2
            spacing: Kit.Theme.hold(14)
            Kit.Button {
                glyph: "push-pin"; kind: "icon"; checked: root.pinned
                Accessible.name: root.pinned ? "Unpin Shortcut" : "Keep open while typing"
                onClicked: root.pinned = !root.pinned
            }
            Kit.Key {
                anchors.verticalCenter: parent.verticalCenter
                text: "Esc"
                TapHandler { onTapped: root.hide() }
            }
        }
        Rule { anchors.bottom: parent.bottom }
    }
    Flickable {
        id: view
        anchors.top: head.bottom; anchors.bottom: foot.top
        width: parent.width
        contentHeight: body.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        Keys.onPressed: event => {
            if (root.adding || root.removing || event.modifiers || event.isAutoRepeat) return
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_9) {
                root.choose(root.tiles[event.key - Qt.Key_1])
            } else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                root.use(root.current)
            } else if (event.key === Qt.Key_Up || event.key === Qt.Key_Down) {
                const step = event.key === Qt.Key_Down ? 1 : -1
                if (!root.rows.length) {
                    view.contentY = Math.max(0, Math.min(view.contentHeight - view.height, view.contentY + step * 80 * root.s))
                } else {
                    root.current = Math.max(0, Math.min(root.rows.length - 1, root.current + step))
                    const item = lines.itemAt(root.current)
                    if (item) {
                        const y = item.mapToItem(body, 0, 0).y
                        view.contentY = Math.max(0, Math.min(view.contentY, y), y + item.height - view.height)
                    }
                }
            } else return
            event.accepted = true
        }
        Column {
            id: body
            width: view.width
            spacing: Kit.Theme.hold(12)
            topPadding: root.empty ? 0 : 14 * root.s
            bottomPadding: root.empty ? 0 : (root.mine && !root.adding ? 14 : 12) * root.s
            Item {
                visible: root.empty
                width: parent.width
                height: Math.max(132 * root.s, emptyWords.implicitHeight + 34)
                Column {
                    id: emptyWords
                    x: 26 * root.s
                    width: parent.width - x * 2
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: Kit.Theme.hold(4)
                    Words {
                        width: parent.width
                        font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold
                        text: root.mine ? "Keep the lines you use here" :
                              root.commandMissing ? "No matching command" : "No sheet for " + root.appName + " yet"
                    }
                    Words {
                        width: parent.width
                        color: Kit.Theme.textSecondary
                        wrapMode: Text.Wrap
                        text: root.mine ? "They are saved on this desk as plain text. Leave passwords out." :
                              !root.commandMissing ? "Its own help lists every key. You can also start a list here." :
                              root.sheet.suggestion ? "The closest command is " + root.sheet.suggestion + "." :
                              "Check the spelling or choose another command in Terminal."
                    }
                    Item { height: 4 * root.s; width: 1 }
                    Flow {
                        width: parent.width; spacing: 6
                        Kit.Button {
                            kind: "primary"
                            text: root.mine ? "Add a line" : root.commandMissing && root.sheet.manual ?
                                  (root.sheet.review ? "Open the review manual" : "Open the " + root.manualName + " manual") : "Add my own line"
                            onClicked: {
                                if (root.mine) root.beginEdit()
                                else if (root.commandMissing && root.sheet.manual) root.manual()
                                else root.section(true, true)
                            }
                        }
                        Kit.Button {
                            visible: !root.mine && !root.commandMissing
                            text: "See the desk’s keys"; surface: Kit.Theme.surfaceHover
                            onClicked: { root.deskOnly = true; view.forceActiveFocus() }
                        }
                    }
                }
            }
            Grid {
                id: grid
                visible: root.tiles.length > 0
                x: 14 * root.s
                width: parent.width - 2 * x
                columns: Math.max(1, Math.min(6, Math.floor((width + 8) / (150 * root.s))))
                spacing: Kit.Theme.hold(8)
                Repeater {
                    model: root.tiles
                    delegate: C.AbstractButton {
                        id: tile
                        required property int index
                        required property var modelData
                        width: Math.floor((grid.width + grid.spacing) / grid.columns - grid.spacing)
                        height: 72 * root.s
                        Accessible.name: modelData.count ? more.text : modelData.title + " " + (modelData.keys || "")
                        onClicked: root.choose(modelData)
                        background: Rectangle {
                            radius: 10
                            color: tile.visualFocus || tile.hovered ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                        }
                        contentItem: Item {
                            Words {
                                id: more
                                visible: !!tile.modelData.count
                                anchors.centerIn: parent
                                text: (tile.modelData.count || "") + " more"; color: Kit.Theme.accentBase
                            }
                            Caption {
                                id: number
                                visible: tile.index < 9 && !tile.modelData.count
                                anchors.right: parent.right; anchors.rightMargin: Kit.Theme.hold(10)
                                y: 12 * root.s; text: String(tile.index + 1)
                            }
                            Row {
                                id: caps
                                x: 10 * root.s; y: x; spacing: Kit.Theme.hold(4)
                                readonly property real available: parent.width - (number.visible ? 30 : 20) * root.s
                                transformOrigin: Item.TopLeft
                                scale: Math.min(1, available / Math.max(1, implicitWidth))
                                Repeater {
                                    model: tile.modelData.keys ? tile.modelData.keys.split("+") :
                                           tile.modelData.open ? ["Open"] : tile.modelData.text ? ["Type words"] : []
                                    delegate: Kit.Key { required property string modelData; text: modelData }
                                }
                            }
                            Words {
                                x: 10 * root.s; width: parent.width - 2 * x
                                anchors.bottom: parent.bottom; anchors.bottomMargin: Kit.Theme.hold(10)
                                text: tile.modelData.title || ""
                            }
                        }
                    }
                }
            }
            Rectangle {
                id: edit
                x: 14 * root.s
                visible: root.mine && root.adding
                width: parent.width - 2 * x
                height: fields.implicitHeight + 24 * root.s
                color: Kit.Theme.surfaceRaised; radius: 10
                ColumnLayout {
                    id: fields
                    x: 12 * root.s; y: x; width: parent.width - x * 2; spacing: Kit.Theme.hold(10)
                    GridLayout {
                        Layout.fillWidth: true
                        columns: root.narrow ? 1 : 2
                        columnSpacing: 8
                        ColumnLayout {
                            Layout.preferredWidth: 280 * root.s
                            Layout.fillWidth: root.narrow
                            spacing: Kit.Theme.hold(4)
                            Caption { text: "What it does" }
                            Kit.Field {
                                id: nickname
                                Layout.fillWidth: true; maximumLength: 90
                                Accessible.name: "What it does"
                                background: Rectangle { radius: 6; color: Kit.Theme.surfaceHover }
                                onAccepted: command.forceActiveFocus()
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: Kit.Theme.hold(4)
                            Caption { text: "The line" }
                            Kit.Field {
                                id: command
                                Layout.fillWidth: true; maximumLength: 600
                                Accessible.name: "The line"
                                font.family: Kit.Theme.mono
                                background: Rectangle { radius: 6; color: Kit.Theme.surfaceHover }
                                onAccepted: if (save.enabled) save.click()
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Words {
                            Layout.fillWidth: true
                            text: root.risky ? root.warning : "One line, up to 600 characters."
                            wrapMode: Text.Wrap
                            color: root.risky ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                        }
                        Kit.Button { text: "Cancel"; surface: Kit.Theme.surfaceHover; onClicked: root.cancelEdit() }
                        Kit.Button {
                            id: save
                            text: "Save"; kind: "primary"
                            enabled: nickname.text.trim().length > 0 && command.text.trim().length > 0
                            onClicked: root.personal("add", {title: nickname.text, line: command.text})
                        }
                    }
                }
            }
            Column {
                visible: root.rows.length > 0
                x: 14 * root.s
                width: parent.width - 2 * x
                spacing: Kit.Theme.hold(root.mine ? 4 : 2)
                Repeater {
                    id: lines
                    model: root.rows
                    delegate: Rectangle {
                        id: line
                        required property int index
                        required property var modelData
                        readonly property bool confirm: root.mine && root.removing === modelData.id
                        readonly property bool selected: !root.adding && root.current === index && !confirm
                        readonly property bool masked: !!modelData.password
                        width: parent.width; height: (root.narrow ? 62 : 34) * root.s
                        radius: 6
                        color: confirm ? Kit.Theme.surfaceRaised : selected ? Kit.Theme.accentSoft :
                               hover.hovered ? Kit.Theme.surfaceHover : "transparent"
                        HoverHandler { id: hover }
                        MouseArea {
                            anchors.fill: parent
                            enabled: !line.confirm && !root.adding && !root.removing
                            onClicked: root.use(line.index)
                        }
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: Kit.Theme.hold(12); anchors.rightMargin: Kit.Theme.hold(12)
                            spacing: 6
                            GridLayout {
                                Layout.fillWidth: true
                                visible: !line.confirm && !line.masked
                                columns: root.narrow ? 1 : 2
                                columnSpacing: Kit.Theme.hold(10); rowSpacing: 2
                                Words {
                                    Layout.preferredWidth: Math.min(330 * root.s, line.width * .37)
                                    Layout.fillWidth: root.narrow
                                    Layout.maximumWidth: root.narrow ? line.width - 96 : Math.min(330 * root.s, line.width * .37)
                                    textFormat: Text.StyledText
                                    text: Kit.Theme.command(line.modelData.line)
                                    font.family: Kit.Theme.mono
                                }
                                Words {
                                    Layout.fillWidth: true
                                    text: line.modelData.title
                                    color: Kit.Theme.textSecondary
                                }
                            }
                            Kit.Icon {
                                visible: line.masked && !line.confirm
                                name: "warning"; edge: 14; tint: Kit.Theme.stateWarn
                            }
                            Words {
                                Layout.fillWidth: true
                                visible: line.masked || line.confirm
                                text: line.confirm ? "Remove “" + line.modelData.title + "”?" : root.warning
                                color: line.confirm ? Kit.Theme.textPrimary : Kit.Theme.stateWarn
                            }
                            Kit.Button {
                                visible: line.confirm
                                text: "Remove"; kind: "stop"; surface: Kit.Theme.surfaceHover
                                onClicked: root.personal("remove", {id: line.modelData.id})
                            }
                            Kit.Button {
                                visible: line.confirm
                                text: "Keep"; surface: Kit.Theme.surfaceHover
                                onClicked: root.cancelEdit()
                            }
                            Kit.Button {
                                visible: line.selected && !line.masked && !root.narrow
                                kind: "link"; text: "Put in Terminal"
                                enabled: !root.removing
                                onClicked: root.use(line.index)
                            }
                            Kit.Key {
                                visible: line.selected && !line.masked
                                text: "Enter"
                            }
                            Kit.Button {
                                visible: root.mine && !line.confirm && (!line.selected || hover.hovered || line.masked)
                                glyph: "trash"; kind: "icon"
                                Accessible.name: "Remove " + line.modelData.title
                                enabled: !root.adding
                                onClicked: root.removing = line.modelData.id
                            }
                        }
                    }
                }
            }
            Repeater {
                model: root.parts
                delegate: RowLayout {
                    required property var modelData
                    x: 26 * root.s; width: body.width - 2 * x
                    Words { text: modelData[0]; font.family: Kit.Theme.mono; color: Kit.Theme.codeCommand }
                    Words { Layout.fillWidth: true; text: modelData[1]; color: Kit.Theme.textSecondary; wrapMode: Text.Wrap }
                }
            }
            Words {
                visible: !root.mine && !root.deskOnly && !!root.sheet.word && !root.rows.length && !root.status
                x: 26 * root.s; width: body.width - 2 * x
                text: root.sheet.manual ? "No offline examples. Open Full manual for this command." :
                                         "There are no examples for this command."
                color: Kit.Theme.textSecondary
            }
            Words {
                x: 26 * root.s; width: body.width - 2 * x
                visible: !!root.status; text: root.status
                color: Kit.Theme.stateWarn; wrapMode: Text.Wrap
            }
        }
    }
    Item {
        id: foot
        width: parent.width
        anchors.bottom: parent.bottom
        height: root.empty && !root.mine ? 0 : Math.round(37 * root.s)
        visible: height > 0
        Rule {}
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: Kit.Theme.hold(16); anchors.rightMargin: Kit.Theme.hold(16)
            Caption {
                Layout.fillWidth: true; color: Kit.Theme.textSecondary
                text: root.mine ? (root.saved.length ? root.saved.length + " of 200 lines" : "") :
                      root.rows.length ? "Enter puts the line in Terminal. It never runs by itself." :
                      root.appName + " is in front. Keys go to it when this sheet closes."
            }
            Kit.Button {
                visible: root.mine && root.saved.length > 0 && !root.adding
                text: "Add a line"; kind: "link"
                onClicked: root.beginEdit()
            }
            Caption {
                visible: !root.narrow
                text: root.mine ? "~/.local/share/tigershell/mine.yaml" : root.parts.length ? "From Toolbox" :
                      root.rows[0]?.local ? "From Tiger Shell" :
                      root.rows.length ? "From tldr-pages, CC BY 4.0" : ""
            }
        }
    }
}
