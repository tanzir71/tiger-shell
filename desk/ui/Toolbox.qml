pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: "Toolbox"
    width: Math.min(1180 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(654 * Kit.Theme.scale, screen.desktopAvailableHeight - 64)
    minimumWidth: Math.min(440, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(370, screen.desktopAvailableHeight - 64)
    escapeCloses: false
    readonly property bool compact: width < 940 * Kit.Theme.scale
    readonly property bool narrow: width < 720 * Kit.Theme.scale
    property bool menuOpen: false
    property bool practiceOpen: false
    property string page: "catalogue"
    property bool detailOpen: false
    property bool learning: true
    property bool review: false
    property string job: ""
    property string pending: ""
    property string message: ""
    property bool loading: false
    // Only the first answer is waited for; a later one replaces the list when it comes.
    readonly property bool waiting: loading && !index.length
    property int revision: 0
    property var jobs: []
    property var index: []
    property var featured: []
    property var matches: []
    property var byId: ({})
    property var known: []
    property var stopWords: []
    property var questions: []
    property int recipeCount: 0
    property string manual: ""
    property bool offline: false
    property bool temporary: false
    property bool installedOnly: false
    property bool readyOnly: false
    property bool noAdmin: false
    property var expanded: [1]
    property string question: ""
    property var terms: []
    property var displayRows: []
    readonly property var topic: jobs.find(j => j.id === root.job)
    readonly property bool grouped: !!job && !query.text.trim()
    readonly property var selected: displayRows[results.currentIndex]?.id ? displayRows[results.currentIndex] : null
    readonly property var first: matches[0] || null
    readonly property int rowHeight: Math.round(52 * Kit.Theme.scale)
    readonly property bool shortList: height < 415 * Kit.Theme.scale
    readonly property bool showMenu: !compact || menuOpen
    readonly property bool showDetail: !learning && selected !== null && (!narrow || detailOpen)
    readonly property bool showMain: !(compact && menuOpen) && !(narrow && showDetail)

    function refresh() {
        const generation = ++revision
        loading = true
        Kit.Theme.call("State", ["tools"], function(data) {
            if (generation !== root.revision) return
            root.loading = false
            if (data.ok === false) {
                root.message = data.message
                return
            }
            root.message = ""
            const topics = {}
            const lookup = {}
            root.jobs = data.jobs
            root.stopWords = data.stopWords || []
            root.questions = data.asks || []
            root.recipeCount = data.recipeCount || 0
            root.manual = data.manual || ""
            root.offline = !!data.offline
            root.temporary = !!data.temporary
            data.jobs.forEach(j => { topics[j.id] = j.title + " " + j.question })
            root.index = data.tools.map(function(tool) {
                lookup[tool.id] = tool
                return {tool: tool, name: tool.name.toLowerCase(),
                        text: [tool.name, tool.does, ...tool.jobs.map(id => topics[id])].join(" ").toLowerCase()}
            })
            root.byId = lookup
            root.featured = data.featured.map(id => lookup[id])
            if (root.pending) root.visit(root.pending, true)
            else root.search(root.selected?.id || "")
        })
    }
    function openSection(section) {
        if (section === "recipes") { openRecipe(""); return }
        pending = ""
        browse("", section === "learn")
        practiceOpen = section === "practice"
        show()
        raise()
        requestActivate()
    }
    function openLesson(id) {
        practiceOpen = false
        page = "catalogue"
        pending = id
        if (visible) refresh()
        else show()
        raise()
        requestActivate()
    }
    function openRecipe(id) {
        practiceOpen = false
        menuOpen = false
        pending = ""
        page = "recipes"
        if (!visible) show()
        recipes.openCard(id)
        raise()
        requestActivate()
    }
    function openPath() {
        page = "path"
        pending = job = ""
        learning = true
        menuOpen = detailOpen = review = false
    }
    function tokens(text) {
        const words = text.toLowerCase().replace(/’/g, "'").split(/[\s,.!?]+/)
        return words.filter((w, i) => w && !stopWords.includes(w) && words.indexOf(w) === i)
    }
    function search(keep) {
        terms = tokens(query.text)
        let best = 1
        let picks = []
        question = ""
        for (const q of questions) {
            const count = tokens(q.say).filter(w => terms.includes(w)).length
            if (count > best) {
                best = count
                picks = q.tools
                question = q.say
            }
        }
        const rows = []
        for (const item of index) {
            const tool = item.tool
            if (job && !tool.jobs.includes(job)) continue
            if (installedOnly && tool.installed !== true) continue
            if (readyOnly && !tool.first) continue
            if (noAdmin && (!tool.first || tool.first.startsWith("sudo "))) continue
            if (picks.length ? !picks.includes(tool.id) : !terms.every(w => item.text.includes(w))) continue
            const score = picks.length ? -picks.indexOf(tool.id) :
                terms.reduce((n, w) => n + (item.name.startsWith(w) ? 2 : item.name.includes(w) ? 1 : 0), 0)
            rows.push({tool: tool, name: item.name, score: score,
                       level: job && tool.start === job ? 0 : tool.level || 4})
        }
        rows.sort((a, b) => b.score - a.score || a.level - b.level ||
                  (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))
        matches = rows.map(item => item.tool)
        arrange(keep)
    }
    function arrange(keep) {
        let list = []
        if (grouped && matches.length) {
            const labels = ["Parts other tools need", "Start with these", "Then these", "When you know the job well"]
            for (const level of [1, 2, 3, 0]) {
                const tools = matches.filter(t => t.level === level)
                if (!tools.length) continue
                list.push({heading: labels[level], level: level, count: tools.length})
                if (expanded.includes(level)) list = list.concat(tools)
            }
        } else list = matches
        displayRows = list
        let chosen = list.findIndex(t => t.id && t.id === keep)
        if (chosen < 0) chosen = list.findIndex(t => !!t.id)
        results.currentIndex = chosen
        if (!keep || chosen < 0) results.positionViewAtBeginning()
        else results.positionViewAtIndex(chosen, ListView.Contain)
    }
    function toggleGroup(level) {
        const opening = !expanded.includes(level)
        expanded = opening ? expanded.concat([level]) : expanded.filter(n => n !== level)
        arrange(opening ? matches.find(t => t.level === level)?.id : selected?.id)
        if (results.currentIndex < 0) query.forceActiveFocus()
    }
    function resetFilters() {
        installedOnly = readyOnly = noAdmin = false
        expanded = [1]
    }
    function example(text) {
        browse("", false)
        query.text = text
        search("")
    }
    function browse(id, learn) {
        practiceOpen = false
        page = "catalogue"
        learning = learn
        review = detailOpen = menuOpen = false
        job = id
        resetFilters()
        query.clear()
        search("")
        query.forceActiveFocus()
    }
    function visit(id, asLesson) {
        pending = ""
        const tool = byId[id]
        if (!tool) {
            message = "This tool is no longer in the catalogue."
            return
        }
        learning = menuOpen = false
        job = ""
        resetFilters()
        query.text = tool.name
        search(id)
        choose(results.currentIndex, asLesson)
    }
    function choose(i, asLesson) {
        const entry = displayRows[i]
        if (!entry) return
        if (entry.heading) { toggleGroup(entry.level); return }
        results.currentIndex = i
        detailOpen = true
        review = asLesson
        if (narrow || review) Qt.callLater(detail.focusContent)
    }
    function move(step) {
        if (!displayRows.length) return
        learning = review = false
        const current = results.currentIndex
        const next = query.activeFocus && step > 0 ? 0 :
                     (Math.max(0, current) + step + displayRows.length) % displayRows.length
        results.currentIndex = next
        results.positionViewAtIndex(next, ListView.Contain)
        results.forceActiveFocus(Qt.TabFocusReason)
    }
    function headline() {
        const n = matches.length
        if (grouped) return topic?.title || ""
        if (!n) return ""
        if (question) return n + (n === 1 ? " tool to " : " tools to ") + question
        if (!query.text.trim()) return "All " + n + " tools"
        if (n === 1) return "One match for “" + query.text.trim() + "”"
        return n + " tools match “" + query.text.trim() + "”"
    }
    function offer(index, x, y) {
        const tool = displayRows[index]
        if (!tool?.id) return
        results.currentIndex = index
        const options = []
        if (tool.first && !(tool.install && offline)) {
            if (tool.window && !tool.install) options.push({id: "open", label: "Open " + tool.name})
            else if (!detail.needsPath || tool.install) {
                options.push({id: "put", label: tool.install ? "Put install line in Terminal" : "Put in Terminal", key: "Enter"})
                options.push({id: "copy", label: "Copy the line", key: "Ctrl C"})
            }
        }
        options.push({id: "learn", label: "Learn it"})
        if (tool.home?.startsWith("https://")) options.push({id: "web", label: "Open its website", divider: true})
        if (manual) options.push({id: "manual", label: "Open the manual", divider: !options.some(o => o.divider)})
        actions.actions = options
        actions.popup(x, y)
    }
    function putCurrent() {
        if (!selected?.first || (selected.install && offline) || (detail.needsPath && !selected.install)) {
            choose(results.currentIndex, false)
            return
        }
        detailOpen = true
        detail.primary()
    }
    Kit.ActionMenu {
        id: actions
        paper: Kit.Theme.surfaceMenu
        ink: Kit.Theme.textPrimary
        muted: Kit.Theme.textTertiary
        accent: Kit.Theme.accentBase
        onAccent: Kit.Theme.accentOn
        textScale: Kit.Theme.scale
        edge: 224
        actions: []
        onChosen: action => {
            if (!root.selected) return
            if (action === "put" || action === "open") root.putCurrent()
            else if (action === "copy") desk.copy(root.selected.install || root.selected.first)
            else if (action === "learn") root.choose(results.currentIndex, true)
            else if (action === "web") Qt.openUrlExternally(root.selected.home)
            else if (action === "manual") Qt.openUrlExternally(root.manual)
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "tools" || area === "networks")) root.refresh()
        }
    }
    onVisibleChanged: if (visible) {
        refresh()
        if (page === "catalogue") query.forceActiveFocus()
    } else actions.close()
    onCompactChanged: menuOpen = false
    onSelectedChanged: {
        actions.close()
        if (selected) review = false
    }
    Shortcut {
        sequence: "Escape"
        enabled: root.visible
        onActivated: {
            if (root.practiceOpen) root.practiceOpen = false
            else if (root.menuOpen) root.menuOpen = false
            else if (root.page === "recipes") recipes.back()
            else if (root.page === "path") pathView.back()
            else if (root.review) root.review = false
            else if (root.narrow && root.detailOpen) root.detailOpen = false
            else if (!query.activeFocus && root.page === "catalogue" && !root.learning) query.forceActiveFocus()
            else if (query.text) root.browse(root.job, false)
            else root.hide()
        }
    }
    Shortcut {
        sequence: "Ctrl+F"
        enabled: root.visible
        onActivated: {
            root.practiceOpen = false
            root.page = "catalogue"
            root.learning = root.detailOpen = root.menuOpen = root.review = false
            query.forceActiveFocus()
            query.selectAll()
        }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    component Heading: Words {
        font.pixelSize: Kit.Theme.title
        font.weight: Font.DemiBold
        Layout.fillWidth: true
    }
    component Dots: Row {
        id: dots
        required property int level
        visible: level > 0
        spacing: 3
        Repeater {
            model: 3
            delegate: Rectangle {
                required property int index
                width: 5
                height: 5
                radius: 3
                color: index < dots.level ? Kit.Theme.accentBase : Kit.Theme.lineStrong
            }
        }
    }
    Recipes {
        id: recipes
        anchors.fill: parent
        visible: root.page === "recipes"
        active: root.visible && visible
        onLeave: root.browse("", true)
    }
    Practice {
        anchors.fill: parent
        visible: root.practiceOpen
        active: root.visible && root.practiceOpen
        onLeave: root.practiceOpen = false
    }
    RowLayout {
        visible: root.page !== "recipes" && !root.practiceOpen
        anchors.fill: parent
        spacing: 0
        Rectangle {
            color: Kit.Theme.surfaceSidebar
            visible: root.showMenu
            Layout.fillHeight: true
            Layout.preferredWidth: root.compact ? root.width : Math.round(216 * Kit.Theme.scale)
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 8
                anchors.topMargin: 12
                spacing: 1
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Learn"
                    glyph: "book-open"
                    implicitHeight: Kit.Theme.rowHeight + 4
                    selected: root.learning
                    onClicked: root.browse("", true)
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Find a tool"
                    glyph: "magnifying-glass"
                    implicitHeight: Kit.Theme.rowHeight + 4
                    selected: !root.learning && !root.job
                    onClicked: root.browse("", false)
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Recipes"
                    hint: root.recipeCount ? String(root.recipeCount) : ""
                    glyph: "cards-three"
                    implicitHeight: Kit.Theme.rowHeight + 4
                    onClicked: root.openRecipe("")
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Practice sites"
                    hint: "2"
                    glyph: "flask"
                    implicitHeight: Kit.Theme.rowHeight + 4
                    onClicked: { root.menuOpen = false; root.practiceOpen = true }
                }
                Words {
                    text: "By job"
                    Layout.leftMargin: 10
                    Layout.topMargin: 12
                    color: Kit.Theme.textTertiary
                    font.pixelSize: Kit.Theme.caption
                }
                ListView {
                    id: topics
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: root.jobs
                    boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: Kit.ScrollBar {}
                    delegate: Kit.Row {
                        required property var modelData
                        required property int index
                        width: topics.width
                        height: Kit.Theme.rowHeight
                        text: modelData.title
                        hint: String(modelData.count)
                        typeSize: Kit.Theme.label
                        ink: selected ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                        selected: modelData.id === root.job
                        Accessible.description: modelData.question + " " + hint + " tools"
                        Kit.Tip { text: modelData.title; visible: parent.hovered || parent.visualFocus }
                        onActiveFocusChanged: if (activeFocus) topics.positionViewAtIndex(index, ListView.Contain)
                        onClicked: root.browse(modelData.id, false)
                    }
                }
                Words {
                    Layout.leftMargin: 10
                    Layout.bottomMargin: 10
                    Layout.fillWidth: true
                    visible: root.index.length > 0
                    color: Kit.Theme.textSecondary
                    text: root.index.length + " tools · Search works offline"
                    font.pixelSize: Kit.Theme.caption
                }
            }
        }
        LearningPath {
            id: pathView
            visible: root.page === "path" && !root.menuOpen
            active: root.visible && root.page === "path"
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            onLeave: root.browse("", true)
            onPractice: root.practiceOpen = true
        }
        ColumnLayout {
            visible: root.page === "catalogue" && root.showMain
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.margins: root.compact ? 14 : 24
            spacing: 14
            Heading { visible: root.learning; text: "What do you want to do?" }
            RowLayout {
                Layout.fillWidth: true
                Kit.Button {
                    visible: root.compact
                    glyph: "book-open"
                    text: "Jobs"
                    onClicked: { root.detailOpen = false; root.menuOpen = true }
                }
                Kit.Field {
                    id: query
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Layout.preferredHeight: Math.max(38, Kit.Theme.listHeight - 4)
                    placeholderText: root.topic ? "Find inside " + root.topic.title : "Find a tool"
                    Words {
                        visible: !query.text && query.width > 380 * Kit.Theme.scale
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.right: parent.right
                        anchors.rightMargin: 12
                        text: "Plain words work"
                        color: Kit.Theme.textTertiary
                        font.pixelSize: Kit.Theme.caption
                    }
                    maximumLength: 256
                    leftPadding: 38
                    Kit.Icon {
                        x: 12
                        anchors.verticalCenter: parent.verticalCenter
                        name: "magnifying-glass"
                        tint: Kit.Theme.textSecondary
                    }
                    onTextEdited: {
                        root.learning = root.review = root.detailOpen = false
                        root.search("")
                    }
                    Keys.onDownPressed: root.move(1)
                    Keys.onUpPressed: root.move(-1)
                    onAccepted: {
                        root.learning = false
                        root.choose(results.currentIndex, false)
                    }
                }
            }
            Words {
                visible: !!root.message && root.index.length > 0
                Layout.fillWidth: true
                text: root.message
                color: Kit.Theme.stateWarn
            }
            Rectangle {
                visible: !!root.message && !root.index.length && !root.loading
                Layout.fillWidth: true
                implicitHeight: failed.implicitHeight + 22
                color: Kit.Theme.surfaceRaised
                radius: 12
                RowLayout {
                    id: failed
                    anchors.centerIn: parent
                    width: parent.width - 28
                    spacing: 12
                    Kit.Icon { name: "warning"; tint: Kit.Theme.stateWarn }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Words { Layout.fillWidth: true; text: "The list of tools did not open"; font.weight: Font.Medium }
                        Words {
                            Layout.fillWidth: true
                            color: Kit.Theme.textSecondary
                            font.pixelSize: Kit.Theme.label
                            text: "The tools still work in Terminal. Recipes work too."
                        }
                    }
                    Kit.Button { text: "Try again"; surface: Kit.Theme.surfaceHover; onClicked: root.refresh() }
                }
            }
            Item { visible: !root.index.length && !root.loading; Layout.fillHeight: true }
            Flickable {
                id: home
                visible: root.learning && root.index.length > 0
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                contentHeight: lessons.implicitHeight
                contentWidth: width
                C.ScrollBar.vertical: Kit.ScrollBar {}
                boundsBehavior: Flickable.StopAtBounds
                ColumnLayout {
                    id: lessons
                    width: home.width
                    spacing: 14
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: intro.implicitHeight + 30
                        color: Kit.Theme.accentSoft
                        radius: 10
                        ColumnLayout {
                            id: intro
                            width: parent.width - 30
                            x: 15
                            y: 15
                            spacing: 6
                            Words { Layout.fillWidth: true; text: "Learn one tool at a time"; font.weight: Font.DemiBold }
                            Words {
                                Layout.fillWidth: true
                                text: "Choose a card. Read what the tool does, check each part of its command and try the question."
                                color: Kit.Theme.textSecondary
                            }
                        }
                    }
                    Kit.Row {
                        Layout.fillWidth: true
                        text: "Web apps, step by step"
                        detail: "Eight steps · Choose how much help you want"
                        glyph: "book-open"
                        surface: Kit.Theme.surfaceRaised
                        implicitHeight: Kit.Theme.listHeight + 12
                        onClicked: root.openPath()
                    }
                    Heading { text: "Tools to start with"; font.pixelSize: Kit.Theme.section }
                    GridLayout {
                        id: featuredGrid
                        Layout.fillWidth: true
                        columns: width > 585 * Kit.Theme.scale ? 3 : width > 390 * Kit.Theme.scale ? 2 : 1
                        columnSpacing: 10
                        rowSpacing: 10
                        Repeater {
                            model: root.featured
                            delegate: C.AbstractButton {
                                id: card
                                required property var modelData
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                Layout.minimumWidth: 0
                                Layout.fillHeight: true
                                implicitHeight: cardWords.implicitHeight + 28
                                hoverEnabled: true
                                focusPolicy: Qt.StrongFocus
                                Accessible.name: modelData.name + ". " + modelData.does
                                onClicked: root.visit(modelData.id, true)
                                Keys.onReturnPressed: click()
                                onActiveFocusChanged: if (activeFocus) {
                                    const top = mapToItem(lessons, 0, 0).y
                                    if (top < home.contentY) home.contentY = top
                                    if (top + height > home.contentY + home.height) home.contentY = top + height - home.height
                                }
                                background: Rectangle {
                                    radius: 10
                                    color: card.visualFocus ? Kit.Theme.accentSoft : card.hovered ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                                }
                                ColumnLayout {
                                    id: cardWords
                                    width: card.width - 28
                                    x: 14
                                    y: 14
                                    spacing: 4
                                    RowLayout {
                                        Layout.fillWidth: true
                                        Words { Layout.fillWidth: true; text: card.modelData.name; font.weight: Font.Medium }
                                        Dots { level: card.modelData.level }
                                    }
                                    Words { Layout.fillWidth: true; text: card.modelData.does; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.label }
                                    Words {
                                        Layout.fillWidth: true
                                        font.pixelSize: Kit.Theme.caption
                                        text: root.known.includes(card.modelData.id) ? "Answered" : card.modelData.difficulty
                                        color: Kit.Theme.accentBase
                                    }
                                }
                            }
                        }
                    }
                    Words {
                        Layout.fillWidth: true
                        color: Kit.Theme.textSecondary
                        text: "Levels only sort the list. Nothing is locked."
                    }
                }
            }
            ColumnLayout {
                visible: !root.learning && root.matches.length > 0 && (!root.shortList || root.grouped)
                Layout.fillWidth: true
                spacing: 2
                Heading {
                    text: root.headline()
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
                Words {
                    visible: !root.shortList && (root.grouped || !!root.question)
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.textSecondary
                    text: root.grouped ? (root.topic?.question || "") + " " + root.matches.length + " tools, " +
                          root.matches.filter(t => t.installed === true).length + " on this stick." :
                          root.first ? "Start with " + root.first.name + "." : ""
                }
            }
            Flow {
                visible: !root.learning && !!root.job
                Layout.fillWidth: true
                Layout.preferredHeight: implicitHeight
                spacing: 6
                Repeater {
                    model: [{key: "installedOnly", label: "On this stick"},
                            {key: "readyOnly", label: "Has a ready line"}, {key: "noAdmin", label: "No admin"}]
                    delegate: Kit.Button {
                        required property var modelData
                        text: modelData.label
                        checked: root[modelData.key]
                        glyph: checked ? "check" : ""
                        onClicked: {
                            root[modelData.key] = !root[modelData.key]
                            root.search("")
                        }
                    }
                }
            }
            Kit.Wait {
                id: waitPanel
                Layout.fillWidth: true
                visible: running && stage >= 4
                running: root.waiting
                doing: "Looking up the tools"
                blocker: "The desk service may be busy with a long job. Its log says what it is doing."
                fix: "Ask again"
                onFixed: root.refresh()
            }
            Column {
                visible: root.waiting && waitPanel.stage >= 2
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: 2
                Repeater {
                    model: 4
                    delegate: Item {
                        width: parent.width
                        height: root.rowHeight
                        Row {
                            anchors.verticalCenter: parent.verticalCenter
                            x: 14
                            spacing: 16
                            Rectangle { width: 80; height: 10; radius: 5; color: Kit.Theme.surfaceRaised }
                            Rectangle { width: Math.min(340, Math.max(0, parent.parent.width - 124)); height: 10; radius: 5; color: Kit.Theme.surfaceRaised }
                        }
                    }
                }
            }
            Item { visible: root.waiting && waitPanel.stage < 2; Layout.fillHeight: true }
            Flickable {
                id: empty
                visible: !root.learning && !root.matches.length && root.index.length > 0
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                contentWidth: width
                contentHeight: suggestions.implicitHeight
                C.ScrollBar.vertical: Kit.ScrollBar {}
                ColumnLayout {
                    id: suggestions
                    width: empty.width
                    spacing: 6
                    Heading {
                        text: root.job ? "No tools match these filters" : "No tool does “" + query.text.trim() + "”"
                    }
                    Words {
                        Layout.fillWidth: true
                        text: root.job ? "Try another filter or search all the tools." :
                                         "Say what you want to happen, like “recover deleted photos”."
                        color: Kit.Theme.textSecondary
                        font.pixelSize: Kit.Theme.label
                    }
                    Kit.Button { visible: !!root.job; text: "Clear filters"; onClicked: root.browse(root.job, false) }
                    Words {
                        Layout.topMargin: 10
                        text: "People often look for"
                        color: Kit.Theme.textTertiary
                        font.pixelSize: Kit.Theme.caption
                    }
                    Flow {
                        Layout.fillWidth: true
                        Layout.preferredHeight: implicitHeight
                        spacing: 6
                        Repeater {
                            model: ["recover deleted photos", "read photo metadata", "record my desktop"]
                            delegate: Kit.Button {
                                required property string modelData
                                text: modelData
                                onClicked: root.example(modelData)
                            }
                        }
                    }
                }
            }
            ListView {
                id: results
                visible: !root.learning && root.matches.length > 0
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 0
                clip: true
                model: root.displayRows
                spacing: 2
                keyNavigationEnabled: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: Kit.ScrollBar {}
                Keys.onRightPressed: {
                    root.choose(currentIndex, false)
                    if (root.selected) Qt.callLater(detail.focusContent)
                }
                Keys.onReturnPressed: root.putCurrent()
                Keys.onEnterPressed: root.putCurrent()
                delegate: ToolResult {
                    width: results.width
                    terms: root.terms
                    rowHeight: root.rowHeight
                    expanded: root.expanded.includes(modelData.level)
                    starter: root.job ? modelData.start === root.job : !!root.question && index === 0
                    onClicked: root.choose(index, false)
                    onMenuRequested: (x, y) => root.offer(index, x, y)
                    onActiveFocusChanged: if (activeFocus) {
                        results.currentIndex = index
                        results.positionViewAtIndex(index, ListView.Contain)
                    }
                }
            }
            Flow {
                visible: results.activeFocus && !!root.selected
                Layout.fillWidth: true
                Layout.preferredHeight: implicitHeight
                spacing: 10
                Repeater {
                    model: [["Enter", root.selected?.first ? "Put in Terminal" : "Details"],
                            ["Right", "Its buttons"], ["Esc", "Back to the box"]]
                    delegate: Row {
                        required property var modelData
                        spacing: 6
                        Rectangle {
                            width: keyLabel.implicitWidth + 12
                            height: keyLabel.implicitHeight + 4
                            radius: 3
                            color: Kit.Theme.surfaceRaised
                            Words {
                                id: keyLabel
                                anchors.centerIn: parent
                                font.family: Kit.Theme.mono
                                font.pixelSize: Kit.Theme.caption
                                text: modelData[0]
                            }
                        }
                        Words {
                            anchors.verticalCenter: parent.verticalCenter
                            text: modelData[1]
                            font.pixelSize: Kit.Theme.caption
                            color: Kit.Theme.textSecondary
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 250 * Kit.Theme.scale
            color: Kit.Theme.surfaceSidebar
            visible: root.page === "catalogue" && root.learning && root.index.length > 0 && !root.compact
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 12
                Heading { text: "This session"; font.pixelSize: Kit.Theme.section }
                Words {
                    Layout.fillWidth: true
                    text: root.known.length === 1 ? "One question answered" : root.known.length + " questions answered"
                    color: Kit.Theme.textSecondary
                }
                Repeater {
                    model: root.featured
                    delegate: Kit.Row {
                        required property var modelData
                        Layout.fillWidth: true
                        text: modelData.name
                        glyph: root.known.includes(modelData.id) ? "check" : "book-open"
                        implicitHeight: Kit.Theme.rowHeight
                        onClicked: root.visit(modelData.id, true)
                    }
                }
                Item { Layout.fillHeight: true }
                Words { Layout.fillWidth: true; text: "Before you start"; font.weight: Font.DemiBold }
                Words {
                    Layout.fillWidth: true
                    text: "Use copies of your own files. You decide when to press Enter in Terminal."
                    color: Kit.Theme.textSecondary
                }
            }
        }
        ToolDetail {
            id: detail
            visible: root.page === "catalogue" && root.showDetail && !root.menuOpen
            Layout.fillHeight: true
            Layout.preferredWidth: root.narrow ? root.width : Math.round(300 * Kit.Theme.scale)
            offline: root.offline
            temporary: root.temporary
            manual: root.manual
            known: !!root.selected && root.known.includes(root.selected.id)
            tool: root.selected
            compact: root.narrow
            learning: root.review
            lookup: root.byId
            onStudy: root.review = !root.review
            onBack: { root.detailOpen = root.review = false; query.forceActiveFocus() }
            onVisit: id => root.visit(id, false)
            onAnswered: id => { if (!root.known.includes(id)) root.known = root.known.concat([id]) }
        }
    }
}
