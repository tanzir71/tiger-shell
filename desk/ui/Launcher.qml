pragma ComponentBehavior: Bound
import QtQuick
import QtQuick as Quick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Launcher"
    corner: 12
    showDownCard: false
    edge: LayerShell.Window.AnchorTop
    gap: Math.max(8, Math.min(116, Math.round((screen.height - 520) / 2 - (s > 1.25 ? 62 : 34))))
    LayerShell.Window.margins.right: 0
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    escapeCloses: false
    width: Math.min(880 * s, screen.width - (s > 1.25 ? 120 : 64))
    height: Math.min(Math.round(520 + 80 * (s - 1)), screen.height - gap - 90,
                     Math.ceil(header.height + desired + footer.height + message.height))
    readonly property real s: Kit.Theme.scale
    readonly property int split: Math.min(Math.round(width * .49), Math.round(430 + 150 * (s - 1)))
    readonly property int rowHeight: Kit.Theme.listHeight
    readonly property bool narrow: width < 700
    readonly property bool stopped: Kit.Theme.serviceDown
    readonly property bool home: !sign && !query.text.trim()
    readonly property bool compact: home || miss || sign === "$" || sign === "@"
    readonly property bool single: sign === "=" || sign === ">"
    readonly property bool ready: !stopped && !late && displayed === generation
    readonly property int desired: {
        if (stopped) return Math.max(77, down.implicitHeight + 22)
        if (late) return 62
        if (!ready) return 80
        if (home) return (results.length ? 34 + results.length * rowHeight : 0) + tries.implicitHeight + 27
        if (miss) return 80 + results.length * rowHeight
        if (!results.length) return 60
        if (compact) return 14 + results.length * rowHeight
        if (single) return details.implicitHeight + (sign === "=" ? 29 : 34)
        if (results.length >= 5) return 520
        return Math.max(98, listRows + 12, details.implicitHeight + 36)
    }
    readonly property int listRows: results.reduce((h, r, i) => h + rowHeight + (section(i) ? sectionHeight(i) : 0), 0)
    property string sign: ""
    property bool miss: false
    property bool late: false
    property bool busy: false
    property string closest: ""
    property string status: ""
    property int generation: 0
    property int displayed: -1
    property var results: []
    readonly property var selected: results[list.currentIndex] || null
    readonly property var preview: selected?.preview || {}
    readonly property var signs: [[">", "a command"], ["?", "cheat-sheets"], ["=", "work it out"],
                                  ["$", "settings"], ["@", "phone"]].filter(p => p[0] !== "@" || root.linked)
    property bool linked: false
    function phoneState() {
        Kit.Theme.call("State", ["phone"], data => { root.linked = data.link === true })
    }
    readonly property var hints: ({">": "Put an editable line in Terminal", "?": "Find a cheat-sheet",
                                   "=": "Try (3 + 2) * 4 or 2 GiB in MiB", "$": "Find a setting",
                                   "@": "Ring it, send a file, or choose a clip"})
    signal lookInToolbox(string words)

    function tryQuestion() { showQuery("what is on my network") }
    function showQuery(words) {
        sign = ""
        query.text = words
        if (!visible) show()
        else search()
        requestActivate()
        query.forceActiveFocus()
    }
    function prefix(value) {
        sign = value
        query.clear()
        query.forceActiveFocus()
        search()
    }
    function section(i) {
        if (home) return i === 0 ? "Carry on" : ""
        if (compact || single || !results[i]) return ""
        if (i === 0) return "Best match"
        const current = results[i].kind
        if (i > 1 && current === results[i-1]?.kind) return ""
        if (current === "Tool" || current === "App" || current === "Recipe" || sign === "?") return current + "s"
        return i === 1 || ["Tool", "App", "Recipe"].includes(results[i-1]?.kind) ? "Also" : ""
    }
    function sectionHeight(i) { return Math.round(28 + 6 * (s - 1)) + (i > 0 ? 4 : 0) }
    function search() {
        if (!visible || stopped || busy) return
        const ticket = ++generation
        status = ""
        miss = late = false
        if (!waiting.running) waiting.start()
        const value = query.text.trim()
        function finish(rows, error = "") {
            if (ticket !== root.generation || !root.visible) return
            waiting.stop()
            root.late = false
            root.status = error
            root.results = Array.from(rows || [])
            root.displayed = ticket
            list.currentIndex = root.results.length ? 0 : -1
            list.positionViewAtBeginning()
            pane.contentY = 0
        }
        if (!sign && !value) {
            Kit.Theme.act("find", "recent", {}, data => finish(data.rows, data.message || ""))
            return
        }
        Kit.Theme.call("Find", [sign + value], data => {
            if (ticket !== root.generation || !root.visible) return
            if (data.ok === false) { finish([], data.message); return }
            // D-Bus lists can be sequences instead of JS arrays.
            if (data.length || root.sign) { finish(data); return }
            Kit.Theme.act("find", "near", {query: value}, info => {
                if (ticket !== root.generation || !root.visible) return
                root.closest = info.word || ""
                const items = []
                if (root.closest) items.push({title: root.closest, text: info.count + " results", icon: "magnifying-glass", id: "near"})
                items.push({title: "Look for it in the Toolbox", text: (info.tools || "All") + " tools, by what they do",
                            icon: "toolbox", id: "tools"})
                items.push({title: "Search the web", text: "Opens Browser", icon: "globe", id: "web"})
                root.miss = true
                finish(items)
            })
        })
    }
    function refresh() { search() }
    function use(action) {
        if (busy || !selected || !ready) return
        const row = selected
        const value = query.text.trim()
        if (miss && row.id === "near") { showQuery(closest); return }
        if (miss && row.id === "tools") { hide(); lookInToolbox(value); return }
        if (sign === "=") { desk.copy(row.title); hide(); return }
        if (sign === "$" && row.switch) { list.currentItem?.flip(); return }
        const choice = action || row.actions?.[0]?.id
        busy = true
        status = ""
        const leave = sign === ">" || sign === "@" || ["put", "install", "window", "card", "learn", "visit", "open"].includes(choice)
        if (leave) hide()
        function done(data) {
            root.busy = false
            if (data.ok) { root.hide(); root.clear() }
            else {
                if (!root.visible) root.show()
                root.status = data.message
                query.forceActiveFocus()
            }
        }
        if (row.id === "resume:ring") Kit.Theme.call("Open", [row.id, "resume"], done)
        else if (miss) Kit.Theme.act("find", "web", {query: value}, done)
        else if (sign === "@") Kit.Theme.act("find", "phone", {id: row.id, phone: row.phone}, done)
        else if (sign === ">") Kit.Theme.call("Put", [row.preview.command], done)
        else Kit.Theme.call("Open", [row.id, choice], done)
    }
    function move(direction) {
        if (!ready || !results.length || single) return
        list.currentIndex = (list.currentIndex + direction + results.length) % results.length
        list.positionViewAtIndex(list.currentIndex, ListView.Contain)
        pane.contentY = 0
    }
    function focusAction(i) {
        const button = actions.itemAt(i)
        if (button) button.forceActiveFocus(Qt.TabFocusReason)
        else query.forceActiveFocus(Qt.TabFocusReason)
    }
    function clear() {
        sign = ""
        query.clear()
        results = []
        miss = late = false
        status = ""
    }
    onVisibleChanged: {
        if (visible) { phoneState(); query.forceActiveFocus(); search() }
        else {
            ++generation
            waiting.stop()
            if (!busy) clear()
        }
    }
    Timer {
        id: waiting
        interval: 1000
        onTriggered: if (!root.ready && root.visible) root.late = true
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "phone" && root.visible) root.phoneState()
            if (area === "find" || (area === "phone" && root.sign === "@")
                    || (area === "controls" && root.sign === "$")) root.search()
        }
    }
    Quick.Shortcut {
        sequence: "Escape"
        enabled: root.visible
        onActivated: {
            if (query.text || root.sign) root.prefix("")
            else root.hide()
        }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
        wrapMode: Text.Wrap
        verticalAlignment: Text.AlignVCenter
    }
    component Small: Words { color: Kit.Theme.textTertiary; font.pixelSize: Kit.Theme.caption }
    component Rule: Rectangle { width: parent.width; height: 1; color: Kit.Theme.lineHairline }
    RowLayout {
        id: header
        x: 18
        width: parent.width - 36
        height: Math.round(57 + 20 * (root.s - 1))
        spacing: 12
        Kit.Icon { name: "magnifying-glass"; tint: Kit.Theme.textSecondary; edge: Kit.Theme.grow(16, 20) }
        Words {
            visible: !!root.sign; text: root.sign
            font.pixelSize: Kit.Theme.section; font.family: Kit.Theme.mono; color: Kit.Theme.codeCommand
        }
        Kit.Field {
            id: query
            Layout.fillWidth: true
            placeholderText: root.hints[root.sign] || "Find an app, setting, tool or note"
            maximumLength: root.sign ? 255 : 256
            font.pixelSize: Kit.Theme.section
            leftPadding: 0
            focus: true
            background: null
            onTextChanged: {
                if (!root.sign && text && ">=?@$".includes(text[0])) {
                    root.sign = text[0]
                    text = text.slice(1).replace(/^\s+/, "")
                }
                root.search()
            }
            onAccepted: root.use("")
            Keys.onDownPressed: root.move(1)
            Keys.onUpPressed: root.move(-1)
            Keys.onTabPressed: root.focusAction(0)
            Keys.onBacktabPressed: root.focusAction(actions.count - 1)
            Keys.onPressed: event => {
                if (event.key === Qt.Key_Backspace && !text && root.sign) {
                    root.prefix(""); event.accepted = true
                }
            }
        }
        Kit.Key { text: "Esc"; TapHandler { onTapped: root.hide() } }
    }
    Rule { y: header.height - 1 }
    Item {
        id: body
        anchors.top: header.bottom
        anchors.bottom: message.top
        width: parent.width
        clip: true
        Kit.Down {
            id: down
            visible: root.stopped
            width: parent.width - 8; x: 4; anchors.verticalCenter: parent.verticalCenter
            color: "transparent"
        }
        RowLayout {
            visible: !root.stopped && (root.late || (root.ready && !root.results.length && !root.home && !root.status))
            x: 18; width: parent.width - 36
            anchors.verticalCenter: parent.verticalCenter
            spacing: 10
            Kit.Icon { name: root.late ? "clock" : "magnifying-glass"; edge: 16; tint: Kit.Theme.textTertiary }
            Words {
                Layout.fillWidth: true
                text: root.late ? "Reading tools and your notes. This happens once after you log in." :
                      query.text ? "Nothing matches in this group." : root.hints[root.sign] || ""
            }
        }
        Column {
            id: missing
            visible: root.ready && root.miss
            x: 18; y: 22; spacing: 3
            width: parent.width - 36
            Words {
                width: parent.width
                text: "Nothing is called “" + query.text + "”"
                font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold; color: Kit.Theme.textPrimary
                maximumLineCount: 1; elide: Text.ElideRight
            }
            Words { text: root.closest ? "The closest word here is " + root.closest + "." : "Try one of these places." }
        }
        ListView {
            id: list
            x: 8
            y: root.miss ? 70 : 5
            visible: root.ready && !root.single
            width: (root.compact || root.narrow ? parent.width : root.split) - 16
            height: Math.max(0, parent.height - y - (root.home ? tries.implicitHeight + 32 : 5))
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: root.results
            C.ScrollBar.vertical: Kit.ScrollBar {}
            onCurrentIndexChanged: pane.contentY = 0
            delegate: Column {
                id: result
                required property int index
                required property var modelData
                width: list.width
                readonly property string sectionName: root.section(index)
                readonly property bool switching: root.sign === "$" && !!modelData.switch
                property string value: ""
                property string problem: ""
                property bool changing: false
                property bool fetching: false
                function read() {
                    if (!switching || fetching) return
                    fetching = true
                    Kit.Theme.call("Get", [modelData.id.slice(8)], data => {
                        if (!result) return
                        result.fetching = false
                        result.value = data.value || ""
                        result.problem = data.ok === false ? data.message : ""
                    })
                }
                function flip() {
                    if (!switching || changing) return
                    if (!value) { read(); return }
                    changing = true
                    Kit.Theme.call("Set", [modelData.id.slice(8), value === "on" ? "off" : "on"], data => {
                        if (!result) return
                        result.changing = false
                        if (data.ok === false) result.problem = data.message
                        else result.read()
                    })
                }
                Timer {
                    interval: 260
                    running: result.switching && root.visible && root.ready &&
                             (result.index === list.currentIndex || root.results.length <= 4)
                    onTriggered: result.read()
                }
                Small {
                    x: 10
                    topPadding: result.index === 0 ? 0 : 4
                    height: visible ? root.sectionHeight(result.index) : 0
                    visible: !!result.sectionName
                    text: result.sectionName
                }
                Kit.Row {
                    width: parent.width
                    height: root.rowHeight
                    glyph: result.modelData.icon
                    appIcon: result.modelData.kind === "Recipe" || result.modelData.id === "tools" ? "tiger-toolbox" :
                             result.modelData.id === "web" ? "firefox" :
                             ["File", "Sheet"].includes(result.modelData.kind) ? "tiger-slate" : ""
                    tile: root.sign !== "$"
                    tileSize: Math.round(26 + 16 * (root.s - 1))
                    inset: Math.round(10 + 8 * (root.s - 1))
                    text: result.modelData.title
                    detail: result.problem || result.modelData.text || ""
                    previewed: true
                    hint: (root.miss || root.sign === "@") ? (selected ? "Enter" : "") :
                          result.switching ? "" : result.modelData.review ? "Local review" :
                          result.modelData.installed === false ? "Not installed" :
                          (["File", "Sheet"].includes(result.modelData.kind) ? "Note" : result.modelData.kind || "")
                    selected: list.currentIndex === result.index
                    focusPolicy: Qt.NoFocus
                    rightPadding: result.switching ? (selected && root.width > 600 ? 274 : 58) : 10
                    onClicked: {
                        list.currentIndex = result.index
                        if (root.compact) root.use("")
                    }
                    onDoubleClicked: if (!root.compact) root.use("")
                    Row {
                        visible: result.switching
                        anchors.right: parent.right; anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 12
                        Small {
                            anchors.verticalCenter: parent.verticalCenter
                            visible: result.index === list.currentIndex && !!result.value && root.width > 600
                            text: "desk set " + result.modelData.id.slice(8) + (result.value === "on" ? " off" : " on")
                            font.family: Kit.Theme.mono
                        }
                        Kit.Switch {
                            working: result.changing
                            checked: result.value === "on"
                            enabled: !!result.value
                            Accessible.name: result.modelData.title
                            onAsked: result.flip()
                        }
                    }
                }
            }
        }
        Column {
            id: tries
            visible: root.home && root.ready
            x: 18
            y: parent.height - implicitHeight - 16
            width: parent.width - 36
            spacing: 8
            Small { text: "Try asking" }
            Flow {
                width: parent.width; spacing: 6
                Repeater {
                    model: ["what is on my network", "recover deleted photos", "turn off the mic"]
                    delegate: Kit.Button {
                        required property string modelData
                        text: modelData
                        onClicked: root.showQuery(modelData)
                    }
                }
            }
        }
        Rectangle {
            visible: pane.visible && !root.single
            x: root.split; width: 1; height: parent.height
            color: Kit.Theme.lineHairline
        }
        Flickable {
            id: pane
            visible: root.ready && !!root.selected && !root.compact && (!root.narrow || root.single)
            x: root.single ? 18 : root.split + 23
            y: root.sign === "=" ? 15 : 18
            width: Math.max(0, parent.width - x - 18)
            height: Math.max(0, parent.height - (root.single ? root.sign === "=" ? 29 : 34 : 36))
            clip: true
            contentHeight: details.implicitHeight
            contentWidth: width
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            Column {
                id: details
                width: pane.width - 4
                spacing: Kit.Theme.hold(12)
                RowLayout {
                    visible: root.sign !== ">"
                    width: parent.width
                    Words {
                        Layout.maximumWidth: details.width
                        color: Kit.Theme.textPrimary; font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold
                        text: root.selected?.title || ""
                    }
                    Words { visible: root.selected?.installed === false && !root.selected?.review; text: "Not on this stick"; color: Kit.Theme.stateWarn }
                    Item { Layout.fillWidth: true }
                }
                Words {
                    width: parent.width
                    visible: root.sign !== ">" && !!text
                    font.pixelSize: Kit.Theme.body
                    font.family: root.sign === "=" ? Kit.Theme.mono : Kit.Theme.family
                    text: root.selected?.text || ""
                }
                Kit.Command {
                    width: parent.width
                    visible: line.length > 0
                    line: root.preview.command || ""
                }
                Column {
                    width: parent.width
                    visible: root.sign !== "=" && !!root.preview.explain?.length
                    spacing: 8
                    Repeater {
                        model: root.preview.explain || []
                        delegate: RowLayout {
                            required property var modelData
                            width: details.width
                            spacing: 8
                            Words {
                                Layout.preferredWidth: Math.min(120 * root.s, details.width * .42)
                                font.family: Kit.Theme.mono
                                color: root.sign === "=" ? Kit.Theme.textTertiary :
                                       text.startsWith("-") ? Kit.Theme.codeFlag : Kit.Theme.codeValue
                                text: parent.modelData[0]
                            }
                            Words {
                                Layout.fillWidth: true
                                text: parent.modelData[1]
                                font.family: root.sign === "=" ? Kit.Theme.mono : Kit.Theme.family
                            }
                        }
                    }
                }
                Flow {
                    visible: root.sign === "=" && !!root.preview.explain?.length
                    width: parent.width; spacing: 22
                    Repeater {
                        model: root.sign === "=" ? root.preview.explain || [] : []
                        delegate: Row {
                            required property var modelData
                            spacing: 8
                            Words { text: parent.modelData[0]; color: Kit.Theme.textTertiary }
                            Words { text: parent.modelData[1]; color: Kit.Theme.textPrimary; font.family: Kit.Theme.mono }
                        }
                    }
                }
                Rectangle {
                    visible: !!root.selected?.needs
                    width: parent.width; height: need.implicitHeight + 20
                    radius: 10; color: Kit.Theme.surfaceRaised
                    Words {
                        id: need
                        x: 12; y: 10; width: parent.width - 24
                        text: "Needed first · " + (root.selected?.needs || "")
                    }
                }
                Flow {
                    visible: !!root.preview.command && root.sign !== "="
                    width: parent.width; spacing: 16
                    component Fact: Row {
                        property string label
                        property string glyph
                        property color ink: Kit.Theme.textSecondary
                        spacing: 5
                        Kit.Icon {
                            anchors.verticalCenter: parent.verticalCenter
                            name: parent.glyph; edge: Kit.Theme.grow(14, 20); tint: parent.ink
                        }
                        Words { text: parent.label; color: parent.ink }
                    }
                    Fact {
                        label: root.selected?.review ? "Works offline" : root.selected?.installed === false ? "Needs internet" :
                               root.preview.changes === "Nothing" ? "Only looks" : root.preview.changes || ""
                        ink: label === "Only looks" ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                        glyph: label === "Only looks" || root.selected?.review ? "shield-check" : root.selected?.installed === false ? "globe" : "info"
                    }
                    Fact { visible: !!root.preview.time; label: root.preview.time || ""; glyph: "clock" }
                    Fact { label: root.preview.admin ? "Asks for admin" : "No admin"; glyph: "lock-simple" }
                }
                Flow {
                    width: parent.width; spacing: 6
                    visible: root.sign !== "="
                    Repeater {
                        id: actions
                        model: root.sign === ">" ? (root.selected?.actions || []).slice(0, 1) : root.selected?.actions || []
                        delegate: Kit.Button {
                            required property var modelData
                            required property int index
                            text: modelData.title
                            kind: index === 0 ? "primary" : "quiet"
                            onClicked: root.use(modelData.id)
                            Keys.onTabPressed: root.focusAction(index + 1)
                            Keys.onBacktabPressed: root.focusAction(index - 1)
                            onActiveFocusChanged: if (activeFocus)
                                pane.contentY = Math.max(0, pane.contentHeight - pane.height)
                        }
                    }
                }
            }
        }
    }
    Words {
        id: message
        visible: root.ready && !!root.status
        x: 18; width: parent.width - 36
        anchors.bottom: footer.top
        height: visible ? Math.max(32, lineCount * (Kit.Theme.label + 4) + 14) : 0
        text: root.status; color: Kit.Theme.stateWarn
    }
    Item {
        id: footer
        anchors.bottom: parent.bottom
        width: parent.width
        visible: root.s < 1.4 || root.compact || root.single
        height: visible ? links.implicitHeight + 19 : 0
        Rule {}
        Flow {
            id: links
            x: 18; y: 9; width: parent.width - 36
            spacing: 18
            Repeater {
                model: root.signs
                delegate: Row {
                    required property var modelData
                    spacing: 6
                    Words { text: parent.modelData[0]; font.family: Kit.Theme.mono; color: Kit.Theme.codeCommand }
                    Words { text: parent.modelData[1] }
                    TapHandler { onTapped: root.prefix(parent.modelData[0]) }
                }
            }
        }
    }
}
