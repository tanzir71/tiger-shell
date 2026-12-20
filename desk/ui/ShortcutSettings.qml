pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: "Shortcut"
    width: Math.min(screen.desktopAvailableWidth, 800 * s)
    height: Math.min(screen.desktopAvailableHeight, 484 * s)
    minimumWidth: Math.min(screen.desktopAvailableWidth, 670 * s)
    minimumHeight: Math.min(screen.desktopAvailableHeight, 420 * s)
    readonly property real s: Kit.Theme.scale
    property var lists: []
    property var apps: []
    property var line: ({})
    property var selected: ({app:"dolphin",name:"Files",keys:[]})
    property string page: "keys"
    property string error: ""
    property bool writing: false
    property bool editing: false
    property string kind: "keys"
    property string original: ""
    property string recorded: ""
    property int ticket: 0
    readonly property var duplicate: selected.keys.find(r => r.id !== original && r.keys === recorded)
    function edit(sheet, row) {
        selected = sheet.unknown ? {app: sheet.className, name: sheet.unknown, keys: []} : sheet
        page = "keys"
        error = ""
        editing = false
        show()
        raise()
        requestActivate()
        refresh()
        if (row || sheet.unknown) begin(row)
    }
    function refresh() {
        const id = ++ticket
        Kit.Theme.act("cheats", "lists", {}, data => {
            if (id !== root.ticket) return
            if (!data.ok) { root.error = data.message; return }
            root.lists = data.lists
            root.line = data.line || {}
            root.selected = root.lists.find(item => item.app === root.selected.app) || root.selected
        })
    }
    function update(method, args) {
        if (writing) return
        writing = true
        error = ""
        Kit.Theme.act("cheats", method, Object.assign({app: selected.app}, args), data => {
            root.writing = false
            if (!data.ok) { root.error = data.message; return }
            root.editing = false
            if (method === "restore") root.selected = Object.assign({}, root.selected, {keys: []})
            root.refresh()
        })
    }
    function choose(app) {
        selected = app
        editing = false
        error = ""
        page = "keys"
    }
    function addApp() {
        page = "apps"
        error = ""
        search.clear()
        search.forceActiveFocus()
        Kit.Theme.act("cheats", "apps", {}, data => {
            if (data.ok) root.apps = data.apps
            else root.error = data.message
        })
    }
    function begin(row) {
        error = ""
        editing = true
        original = row?.id || ""
        kind = row?.text ? "text" : row?.open ? "open" : "keys"
        recorded = row?.keys || ""
        value.text = row?.text || row?.open || ""
        label.text = row?.title || ""
        label.forceActiveFocus()
    }
    function save() {
        const row = {title: label.text.trim()}
        row[kind] = kind === "keys" ? recorded : value.text
        update("saveKey", {id: original, name: selected.name, row: row})
    }
    onVisibleChanged: if (!visible) {
        editing = false
        value.clear()
        label.clear()
        recorded = ""
        ++ticket
    }
    component Words: Text {
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Nav: C.AbstractButton {
        id: nav
        property string glyph: ""
        property string app: ""
        property bool current: false
        property string suffix: ""
        Layout.fillWidth: true
        Layout.preferredHeight: 32 * root.s
        background: Rectangle {
            radius: 6
            color: nav.current || nav.hovered || nav.visualFocus ? Kit.Theme.surfaceHover : "transparent"
        }
        contentItem: Item {
            Image {
                x: 10 * root.s; anchors.verticalCenter: parent.verticalCenter
                visible: !!nav.app
                source: nav.app ? "image://tiger/app/" + (nav.app === "desk" ? "tiger-shell" : nav.app) : ""
                width: 20 * root.s; height: width
            }
            Kit.Icon {
                visible: !nav.app
                x: 10 * root.s; anchors.verticalCenter: parent.verticalCenter
                name: nav.glyph; tint: nav.glyph === "plus" ? Kit.Theme.accentBase : Kit.Theme.textSecondary
            }
            Words {
                x: (nav.app ? 40 : 36) * root.s
                width: parent.width - x - 30 * root.s
                anchors.verticalCenter: parent.verticalCenter
                color: nav.glyph === "plus" ? Kit.Theme.accentBase : nav.current ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                text: nav.text
            }
            Words {
                anchors.right: parent.right; anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                text: nav.suffix; font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textTertiary
            }
        }
    }
    Rectangle {
        id: sidebar
        width: Math.min(200 * root.s, root.width * .27)
        height: root.height
        color: Kit.Theme.surfaceSidebar
        ColumnLayout {
            anchors.fill: parent; anchors.margins: 8 * root.s
            spacing: 0
            ListView {
                id: list
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.lists
                C.ScrollBar.vertical: Kit.ScrollBar {}
                delegate: Nav {
                    required property var modelData
                    width: list.width; height: 32 * root.s
                    text: modelData.name; app: modelData.app
                    current: root.page === "keys" && root.selected.app === app
                    suffix: String(modelData.keys.length)
                    onClicked: root.choose(modelData)
                }
                footer: Nav { width: list.width; height: 32 * root.s; text: "Add an app"; glyph: "plus"; onClicked: root.addApp() }
            }
            Nav { text: "The line"; glyph: "keyboard"; current: root.page === "line"; onClicked: root.page = "line" }
        }
    }
    ColumnLayout {
        anchors.left: sidebar.right
        anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.right: parent.right
        anchors.margins: 24 * root.s
        spacing: 10 * root.s
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Words {
                    Layout.fillWidth: true
                    font.pixelSize: 20 * root.s; font.weight: Font.DemiBold
                    text: root.page === "apps" ? "Add an app" : root.page === "line" ? "The line" : root.selected.name
                }
                Words {
                    visible: root.page !== "line"
                    Layout.fillWidth: true
                    color: Kit.Theme.textSecondary
                    text: root.page === "apps" ? "Choose one that is open, or any app on the stick." :
                          "The first six show when you point at the line. Drag to change the order."
                }
            }
            Kit.Switch {
                visible: root.page === "keys" && !root.editing
                checked: root.selected.enabled !== false
                text: "Show for " + root.selected.name
                working: root.writing
                onAsked: on => root.update("enable", {value: on})
            }
        }
        Words {
            visible: !!root.error; text: root.error; color: Kit.Theme.stateWarn
            Layout.fillWidth: true; wrapMode: Text.Wrap
        }
        Kit.Field {
            id: search
            visible: root.page === "apps"
            placeholderText: "Find an app"
            search: true
            Layout.fillWidth: true
        }
        ListView {
            id: applications
            visible: root.page === "apps"
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            model: root.apps.filter(a => a.name.toLowerCase().includes(search.text.toLowerCase()))
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: C.AbstractButton {
                id: candidate
                required property var modelData
                width: applications.width; height: 44 * root.s
                onClicked: {
                    const found = root.lists.find(a => a.app === modelData.app)
                    root.choose(found || Object.assign({}, modelData, {keys: []}))
                    if (!found) root.begin(null)
                }
                background: Rectangle { color: candidate.hovered || candidate.visualFocus ? Kit.Theme.surfaceRaised : "transparent"; radius: 8 }
                contentItem: RowLayout {
                    spacing: 10
                    Rectangle {
                        Layout.leftMargin: 10; implicitWidth: 24; implicitHeight: 24; radius: 6
                        color: Kit.Theme.surfaceHover
                        Words { anchors.centerIn: parent; text: candidate.modelData.name[0] || "" }
                    }
                    ColumnLayout {
                        spacing: 0; Layout.fillWidth: true
                        Words { Layout.fillWidth: true; text: candidate.modelData.name }
                        Words {
                            Layout.fillWidth: true
                            font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textSecondary
                            text: (candidate.modelData.running ? "Open now" : "On this stick") +
                                  (candidate.modelData.count ? ", " + candidate.modelData.count + " keys are ready for it" : "")
                        }
                    }
                    Words { visible: candidate.hovered || candidate.visualFocus; text: "Add"; Layout.rightMargin: 16 }
                }
            }
        }
        ColumnLayout {
            visible: root.page === "line"
            Layout.fillHeight: true; Layout.fillWidth: true; spacing: 12 * root.s
            Repeater {
                model: [
                    {title:"Where it is", note:"The panel opens from the same place.", key:"place", choices:["Left","Middle","Right"], values:["left","middle","right"], initial:"middle"},
                    {title:"When it opens", note:"Point at it, or only with Super /", key:"opens", choices:["Point","Key only"], values:["point","key"], initial:"point"},
                    {title:"How long to wait", note:"Longer if it opens by accident.", key:"wait", choices:["Short","Normal","Long"], values:["short","normal","long"], initial:"normal"},
                    {title:"Let it press keys", note:"Switch off to only read them.", key:"press", initial:false},
                    {title:"Show the line", note:"Super / works either way.", key:"show", initial:true}]
                delegate: RowLayout {
                    id: setting
                    required property var modelData
                    readonly property var value: root.line[modelData.key] ?? modelData.initial
                    Layout.fillWidth: true
                    Layout.preferredHeight: 38 * root.s
                    ColumnLayout {
                        Layout.fillWidth: true; spacing: 2
                        Words { text: setting.modelData.title; font.weight: Font.Medium }
                        Words { text: setting.modelData.note; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
                    }
                    Rectangle {
                        visible: !!setting.modelData.choices
                        implicitWidth: segment.implicitWidth + 6; implicitHeight: 32 * root.s
                        color: Kit.Theme.surfaceRaised; radius: 8
                        Row {
                            id: segment; anchors.centerIn: parent
                            Repeater {
                                model: setting.modelData.choices || []
                                Kit.Button {
                                    required property var modelData
                                    required property int index
                                    kind: "segment"; text: modelData
                                    checked: setting.modelData.values[index] === setting.value
                                    onClicked: root.update("line", {key: setting.modelData.key, value: setting.modelData.values[index]})
                                }
                            }
                        }
                    }
                    Kit.Switch {
                        visible: !setting.modelData.choices
                        checked: setting.value === true
                        working: root.writing
                        onAsked: on => root.update("line", {key: setting.modelData.key, value: on})
                    }
                }
            }
            Item { Layout.fillHeight: true }
        }
        Rectangle {
            visible: root.page === "keys" && root.editing
            Layout.fillWidth: true
            Layout.preferredHeight: editBox.implicitHeight + 24 * root.s
            radius: 8
            color: Kit.Theme.surfaceRaised
            ColumnLayout {
                id: editBox
                x: 12 * root.s; y: x; width: parent.width - 2 * x
                spacing: 8 * root.s
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    ColumnLayout {
                        spacing: 3; Layout.fillWidth: true
                        Words { text: "What it does"; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
                        Kit.Field { id: label; Layout.fillWidth: true; maximumLength: 120; placeholderText: "Name the shortcut" }
                    }
                    ColumnLayout {
                        spacing: 3; Layout.fillWidth: true
                        Words { text: root.kind === "keys" ? "Keys" : root.kind === "text" ? "Words" : "File or link"; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
                        Kit.Field {
                            id: capture
                            visible: root.kind === "keys"
                            Layout.fillWidth: true
                            placeholderText: "Press the keys now"
                            readOnly: true; text: root.recorded.replace(/Meta/g, "Super").replace(/\+/g, " ")
                            font.family: Kit.Theme.mono
                            Keys.priority: Keys.BeforeItem
                            Keys.onPressed: event => {
                                event.accepted = true
                                if (event.isAutoRepeat || [Qt.Key_Control,Qt.Key_Meta,Qt.Key_Alt,Qt.Key_Shift].includes(event.key)) return
                                if (event.key === Qt.Key_Return && !event.modifiers) { saveButton.forceActiveFocus(); return }
                                const key = desk.keyName(event.key, event.modifiers)
                                if (key) root.recorded = root.recorded && !root.recorded.includes(",") && chain.running ? root.recorded + ", " + key : key
                                chain.restart()
                            }
                            Timer { id: chain; interval: 800 }
                        }
                        Kit.Field {
                            id: value; visible: root.kind !== "keys"
                            Layout.fillWidth: true; maximumLength: 2048
                            placeholderText: root.kind === "text" ? "What to type" : "Full path or web address"
                        }
                    }
                }
                RowLayout {
                    spacing: 4
                    Layout.fillWidth: true
                    Words {
                        Layout.fillWidth: true
                        visible: root.kind === "keys" && !!root.duplicate
                        color: Kit.Theme.stateWarn
                        text: root.selected.name + " uses this for " + (root.duplicate?.title || "") + "."
                    }
                    Repeater {
                        model: root.kind === "keys" && root.duplicate ? [] : ["Press keys", "Type words", "Open something"]
                        Kit.Button {
                            required property int index
                            required property var modelData
                            readonly property string mode: ["keys", "text", "open"][index]
                            text: modelData; kind: "segment"; checked: root.kind === mode
                            leftPadding: 8; rightPadding: 8
                            onClicked: root.kind = mode
                        }
                    }
                    Item { Layout.fillWidth: true; visible: !root.duplicate }
                    Kit.Button { text: "Cancel"; surface: Kit.Theme.surfaceHover; onClicked: root.editing = false }
                    Kit.Button {
                        id: saveButton
                        text: "Save"; kind: "primary"
                        enabled: !root.writing && !!label.text.trim() && !!(root.kind === "keys" ? root.recorded : value.text.trim())
                        onClicked: root.save()
                    }
                }
            }
        }
        ListView {
            id: rows
            visible: root.page === "keys"
            Layout.fillWidth: true; Layout.fillHeight: true
            model: root.selected.keys
            clip: true
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: Item {
                id: line
                required property int index
                required property var modelData
                readonly property bool heading: index === 0 || index === 6
                width: rows.width
                height: (heading ? 56 : 36) * root.s
                Words {
                    visible: line.heading
                    x: 10; text: line.index ? "The rest" : "First six"
                    font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textTertiary
                }
                C.AbstractButton {
                    id: item
                    anchors.bottom: parent.bottom
                    width: parent.width; height: 36 * root.s
                    Accessible.name: line.modelData.title
                    onClicked: root.begin(line.modelData)
                    background: Rectangle { radius: 6; color: item.hovered || item.visualFocus ? Kit.Theme.surfaceHover : "transparent" }
                    contentItem: RowLayout {
                        spacing: 8
                        Rectangle {
                            Layout.preferredWidth: 24 * root.s
                            Layout.fillHeight: true
                            color: "transparent"
                            Grid {
                                anchors.centerIn: parent; columns: 2; spacing: 2
                                Repeater {
                                    model: 6
                                    Rectangle { width: 2; height: 2; radius: 1; color: Kit.Theme.textTertiary }
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.SizeVerCursor
                                preventStealing: true
                                property real origin
                                onPressed: mouse => origin = mouse.y
                                onReleased: mouse => {
                                    const newIndex = Math.max(0, Math.min(rows.count - 1, line.index + Math.round((mouse.y-origin) / (36 * root.s))))
                                    if (newIndex !== line.index) root.update("order", {id: line.modelData.id, index: newIndex})
                                }
                            }
                        }
                        Words { Layout.fillWidth: true; text: line.modelData.title }
                        Row {
                            spacing: 4
                            Repeater {
                                model: line.modelData.keys ? line.modelData.keys.split("+") : [line.modelData.text ? "Type" : "Open"]
                                Kit.Key { required property string modelData; text: modelData }
                            }
                        }
                        Kit.Button {
                            opacity: item.hovered || item.visualFocus || hovered || visualFocus ? 1 : 0
                            kind: "icon"; glyph: "trash"; Accessible.name: "Remove " + line.modelData.title
                            onClicked: root.update("deleteKey", {id: line.modelData.id})
                        }
                    }
                }
            }
        }
        RowLayout {
            visible: root.page === "keys" && !root.editing
            Kit.Button { text: "Add a key"; glyph: "plus"; onClicked: root.begin(null) }
            Kit.Button { text: "Put the list back as it came"; kind: "link"; onClicked: root.update("restore", {}) }
        }
    }
}
