pragma ComponentBehavior: Bound
import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: "Shortcut"
    escapeCloses: !capture.activeFocus
    width: Math.min(screen.desktopAvailableWidth - 64, 800 * s)
    height: Math.min(screen.desktopAvailableHeight, 484 * s)
    minimumWidth: Math.min(screen.desktopAvailableWidth - 64, 620 * s)
    minimumHeight: Math.min(screen.desktopAvailableHeight, 420 * s)
    readonly property real s: Kit.Theme.scale
    readonly property bool compact: width < Math.max(735 * s, Kit.Theme.menuThreshold)
    property var lists: []
    readonly property var sidebarApps: lists.filter(a => a.pinned || a.app === selected.app)
    property var apps: []
    property var line: ({})
    property string lastButton: ""
    readonly property var mouseSettings: line.mouse || ({})
    readonly property bool testingMouse: visible && active && page === "mouse"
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
    function identify(button) {
        lastButton = button
        flash.restart()
    }
    function identifyMapped() {
        const mapped = ["back", "forward", "middle"].filter(k => mouseSettings[k])
        if (mapped.length !== 1) return false
        identify(mapped[0])
        return true
    }
    Timer { id: flash; interval: 750; onTriggered: root.lastButton = "" }
    MouseArea {
        anchors.fill: parent
        z: 8
        enabled: root.testingMouse
        acceptedButtons: Qt.BackButton | Qt.ForwardButton | Qt.MiddleButton
        onPressed: event => root.identify(event.button === Qt.BackButton ? "back" :
                                          event.button === Qt.ForwardButton ? "forward" : "middle")
    }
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
            if (!data.ok) { root.error = data.message; root.refresh(); return }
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
        editing = false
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
        Qml.Connections {
            target: nav
            function onClicked() { navigation.close() }
        }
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
    Kit.SideMenu {
        id: navigation
        parent: root.contentItem
        compact: root.width < Kit.Theme.menuThreshold
    }
    Rectangle {
        id: sidebar
        width: navigation.compact ? 0 : Math.min(200 * root.s - 4, root.width * .263)
        height: root.height
        color: Kit.Theme.surfaceSidebar
        ColumnLayout {
            parent: navigation.compact ? navigation.contentItem : sidebar
            anchors.fill: parent; anchors.margins: Kit.Theme.hold(8)
            anchors.leftMargin: Kit.Theme.hold(8) - 4
            spacing: 0
            ListView {
                id: list
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.sidebarApps
                C.ScrollBar.vertical: Kit.ScrollBar {}
                delegate: Nav {
                    required property var modelData
                    width: list.width; height: 32 * root.s
                    text: modelData.name; app: modelData.app
                    current: root.page === "keys" && root.selected.app === app
                    suffix: String(modelData.keys.length)
                    onClicked: root.choose(modelData)
                }
                footer: Nav { width: list.width; height: 32 * root.s; text: "Add an app"; glyph: "plus"; current: root.page === "apps"; onClicked: root.addApp() }
            }
            Nav { text: "The line"; glyph: "keyboard"; current: root.page === "line"; onClicked: { root.error = ""; root.editing = false; root.page = "line" } }
            Nav { text: "Mouse buttons"; glyph: "mouse"; current: root.page === "mouse"; onClicked: { root.error = ""; root.editing = false; root.page = "mouse" } }
        }
    }
    ColumnLayout {
        anchors.left: sidebar.right
        anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.right: parent.right
        anchors.margins: Kit.Theme.hold(24); anchors.topMargin: Kit.Theme.hold(18)
        anchors.rightMargin: Kit.Theme.hold(24) - 4
        anchors.bottomMargin: (root.page === "keys" ? root.editing ? 46 : 36 : 24) * root.s
        spacing: Kit.Theme.hold(14)
        RowLayout {
            Layout.fillWidth: true
            Kit.Button {
                visible: navigation.compact
                text: "Menu"
                glyph: "list-bullets"
                onClicked: navigation.open()
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: Kit.Theme.hold(2)
                Words {
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold
                    text: root.page === "apps" ? "Add an app" : root.page === "line" ? "The line" :
                          root.page === "mouse" ? "Mouse buttons" : root.selected.name
                }
                Words {
                    visible: root.page !== "line"
                    Layout.fillWidth: true
                    color: Kit.Theme.textSecondary
                    wrapMode: Text.Wrap
                    text: root.page === "apps" ? "Choose one that is open, or any app on the stick." :
                          root.page === "mouse" ? "For a mouse with extra buttons. The same in every app." :
                          "The first six show when you point at the line. Drag to change the order."
                }
            }
            Kit.Switch {
                visible: root.page === "mouse"
                checked: root.mouseSettings.enabled === true
                Accessible.name: "Use mouse buttons for Shortcut"
                working: root.writing
                onAsked: on => root.update("mouse", {key:"enabled", value:on})
            }
            Words {
                visible: root.page === "keys" && !root.editing && !root.compact
                text: "Show for " + root.selected.name
                Layout.maximumWidth: 136 * root.s
                color: Kit.Theme.textSecondary
            }
            Kit.Switch {
                visible: root.page === "keys" && !root.editing
                checked: root.selected.enabled !== false
                Accessible.name: "Show for " + root.selected.name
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
            Layout.preferredHeight: 34 * root.s
            placeholderText: "Find an app"
            search: true
            Layout.fillWidth: true
        }
        ListView {
            id: applications
            visible: root.page === "apps"
            spacing: Kit.Theme.hold(2)
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            model: root.apps.filter(a => !root.lists.some(b => b.pinned && a.app === b.app) &&
                                    a.name.toLowerCase().includes(search.text.toLowerCase()))
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: C.AbstractButton {
                id: candidate
                required property var modelData
                width: applications.width; height: 44 * root.s
                onClicked: {
                    const found = root.lists.find(a => a.app === modelData.app)
                    root.choose(found || Object.assign({}, modelData, {keys: []}))
                    if (found) root.update("enable", {value: true})
                    else root.begin(null)
                }
                background: Rectangle {
                    color: candidate.hovered || candidate.visualFocus || (applications.currentItem === candidate && search.activeFocus) ?
                           Kit.Theme.surfaceRaised : "transparent"
                    radius: 8
                }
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
                    Kit.Button {
                        visible: !!candidate.modelData.running || candidate.hovered || candidate.visualFocus || activeFocus
                        text: "Add"; Layout.rightMargin: 8
                        surface: Kit.Theme.surfaceHover
                        onClicked: candidate.clicked()
                    }
                }
            }
        }
        ColumnLayout {
            visible: root.page === "mouse"
            Layout.fillHeight: true; Layout.fillWidth: true; spacing: Kit.Theme.hold(3)
            Repeater {
                model: [{key:"back", title:"Back button", note:"Side, nearest you"},
                        {key:"forward", title:"Forward button", note:"Side, furthest away"},
                        {key:"middle", title:"Wheel, pressed", note:""}]
                delegate: Rectangle {
                    id: buttonRow
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: 47 * root.s
                    radius: 8
                    color: root.lastButton === modelData.key ? Kit.Theme.accentSoft : "transparent"
                    Column {
                        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter
                        spacing: 1
                        Words { text: buttonRow.modelData.title; font.weight: Font.Medium }
                        Words {
                            visible: !!text
                            text: buttonRow.modelData.note
                            font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textSecondary
                        }
                    }
                    Kit.Choice {
                        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        Accessible.name: buttonRow.modelData.title
                        width: 200 * root.s
                        enabled: root.mouseSettings.enabled === true && !root.writing
                        model: [{id:"off", title:"Leave as it is"}, {id:"point", title:"Shortcut at the pointer"}]
                        value: root.mouseSettings[buttonRow.modelData.key] ? "point" : "off"
                        onPicked: choice => root.update("mouse", {key:buttonRow.modelData.key, value:choice === "point"})
                    }
                }
            }
            Rectangle {
                Layout.fillWidth: true; Layout.preferredHeight: 47 * root.s
                Layout.topMargin: Kit.Theme.hold(10)
                color: Kit.Theme.surfaceRaised; radius: 8
                Kit.Icon { x: 12 * root.s; anchors.verticalCenter: parent.verticalCenter; name: "info"; tint: Kit.Theme.textSecondary }
                Column {
                    x: 38 * root.s; anchors.verticalCenter: parent.verticalCenter
                    Words { text: "Press a button to see which one it is"; font.weight: Font.Medium }
                    Words { text: "Its row lights up here."; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
                }
            }
            Item { Layout.fillHeight: true }
        }
        ColumnLayout {
            visible: root.page === "line"
            Layout.topMargin: Kit.Theme.hold(5)
            Layout.fillHeight: true; Layout.fillWidth: true; spacing: Kit.Theme.hold(12)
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
                    Item { Layout.fillWidth: true }
                    Rectangle {
                        visible: !!setting.modelData.choices
                        implicitWidth: segment.implicitWidth + 6; implicitHeight: 32 * root.s
                        color: Kit.Theme.surfaceRaised; radius: 8
                        Row {
                            id: segment; anchors.centerIn: parent; spacing: 1
                            Repeater {
                                model: setting.modelData.choices || []
                                Kit.Button {
                                    required property var modelData
                                    required property int index
                                    kind: "segment"; text: modelData
                                    implicitHeight: Math.round(26 * root.s)
                                    background: Rectangle {
                                        radius: 6
                                        color: parent.checked ? Kit.Theme.lineStrong : parent.hovered ? Kit.Theme.surfaceHover : "transparent"
                                    }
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
            Layout.preferredHeight: editBox.implicitHeight + 28 * root.s
            radius: 10
            color: Kit.Theme.surfaceRaised
            ColumnLayout {
                id: editBox
                x: 14 * root.s; y: x; width: parent.width - 2 * x
                spacing: Kit.Theme.hold(12)
                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    ColumnLayout {
                        spacing: 3; Layout.fillWidth: true
                        Words { visible: !root.compact; text: "What it does"; color: Kit.Theme.textTertiary; font.pixelSize: Kit.Theme.caption }
                        Kit.Field {
                            id: label
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            maximumLength: 120; placeholderText: "Name the shortcut"
                            background: Rectangle { radius: 6; color: Kit.Theme.surfaceHover }
                            KeyNavigation.tab: root.kind === "keys" ? capture : value
                        }
                    }
                    ColumnLayout {
                        spacing: 3
                        Layout.fillWidth: false
                        Layout.minimumWidth: (root.compact ? 150 : 220) * root.s
                        Layout.maximumWidth: Layout.minimumWidth
                        Words { visible: !root.compact; text: root.kind === "keys" ? "Keys" : root.kind === "text" ? "Words" : "File or link"; color: Kit.Theme.textTertiary; font.pixelSize: Kit.Theme.caption }
                        Kit.Field {
                            id: capture
                            Accessible.name: "Keys"
                            background: Rectangle { radius: 6; color: capture.activeFocus ? Kit.Theme.accentSoft : Kit.Theme.surfaceHover }
                            onActiveFocusChanged: chain.stop()
                            Keys.onShortcutOverride: event => event.accepted = true
                            visible: root.kind === "keys"
                            Layout.fillWidth: true
                            placeholderText: "Press the keys now"
                            readOnly: true; text: root.recorded.replace(/Meta/g, "Super").replace(/\+/g, " ")
                            font.family: Kit.Theme.mono
                            font.pixelSize: text ? Kit.Theme.label : Kit.Theme.body
                            leftPadding: activeFocus && !text ? 20 : 10
                            Rectangle {
                                visible: capture.activeFocus && !capture.text
                                x: 10; anchors.verticalCenter: parent.verticalCenter
                                width: 2; height: Math.round(16 * root.s); color: Kit.Theme.accentBase
                            }
                            Keys.priority: Keys.BeforeItem
                            Keys.onPressed: event => {
                                event.accepted = true
                                if (event.isAutoRepeat || [Qt.Key_Control,Qt.Key_Meta,Qt.Key_Alt,Qt.Key_Shift].includes(event.key)) return
                                if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && !event.modifiers) {
                                    saveButton.forceActiveFocus()
                                    return
                                }
                                const key = desk.keyName(event.key, event.modifiers)
                                if (key) root.recorded = root.recorded && !root.recorded.includes(",") && chain.running ? root.recorded + ", " + key : key
                                chain.restart()
                            }
                            Timer { id: chain; interval: 800 }
                        }
                        Kit.Field {
                            id: value; visible: root.kind !== "keys"
                            background: Rectangle { radius: 6; color: Kit.Theme.surfaceHover }
                            Layout.fillWidth: true; maximumLength: 2048
                            placeholderText: root.kind === "text" ? "What to type" : "Full path or web address"
                        }
                    }
                }
                RowLayout {
                    spacing: 4
                    Layout.fillWidth: true
                    Kit.Icon {
                        visible: root.kind === "keys" && !!root.duplicate
                        name: "info"; edge: 14; tint: Kit.Theme.stateWarn
                    }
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
                            leftPadding: (root.compact ? 3 : 12) * root.s; rightPadding: leftPadding
                            onClicked: root.kind = mode
                        }
                    }
                    Item { Layout.fillWidth: true; visible: root.kind !== "keys" || !root.duplicate }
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
                height: (heading ? index === 0 ? 50 : 58 : 36) * root.s
                Words {
                    visible: line.heading
                    x: 10 * root.s; text: line.index ? "The rest" : "First six"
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
                            Layout.preferredWidth: 28 * root.s
                            Layout.fillHeight: true
                            color: "transparent"
                            Grid {
                                anchors.centerIn: parent; anchors.horizontalCenterOffset: 3 * root.s
                                columns: 2; spacing: Kit.Theme.hold(2)
                                Repeater {
                                    model: 6
                                    Rectangle { width: Math.round(2 * root.s); height: width; radius: width / 2; color: Kit.Theme.textTertiary }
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
                            implicitWidth: 28 * root.s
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
