pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Quick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: "Toolbox"
    width: Kit.Theme.grow(1180, screen.desktopAvailableWidth - 64)
    height: Math.min(Kit.Theme.grow(654), screen.desktopAvailableHeight - 64)
    minimumWidth: Math.min(350, screen.desktopAvailableWidth - 64)
    minimumHeight: Math.min(290, screen.desktopAvailableHeight - 64)
    escapeCloses: false
    // Keep the results and details together at large text by folding navigation first.
    readonly property real extraScale: Math.max(0, Kit.Theme.scale - 1)
    readonly property bool compact: width < Kit.Theme.menuThreshold
    readonly property bool narrow: width < 1000 + 400 * extraScale
    readonly property bool inlineProgress: narrow || compact
    property bool menuOpen: false
    property bool practiceOpen: false
    property string page: "catalogue"
    property bool detailOpen: false
    property bool learning: true
    property bool review: false
    property string job: ""
    property string pending: ""
    property bool pendingLesson: true
    property var pinned: []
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
    property var progress: ({})
    property var course: []
    property bool showingKnown: false
    property bool confirmingReset: false
    readonly property bool started: Object.keys(progress).length > 0
    readonly property string countLabel: "You know " + known.length + (known.length === 1 ? " tool" : " tools") + (started ? "" : " yet")
    readonly property int nextStep: course.findIndex(s => !s.known)
    readonly property var tracks: jobs.filter(j => j.started).concat(jobs.filter(j => !j.started))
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
    readonly property int rowHeight: Kit.Theme.grow(44) + Kit.Theme.hold(8)
    readonly property bool shortList: height < 415 + 240 * extraScale
    readonly property bool showDetail: !learning && selected !== null && (!narrow || detailOpen)
    readonly property bool showMain: !(narrow && showDetail)

    function refresh() {
        const generation = ++revision
        loading = true
        if (learning) Kit.Theme.call("State", ["learn"], function(data) {
            if (generation === root.revision) root.course = data.steps || []
        })
        Kit.Theme.call("State", ["tools"], function(data) {
            if (generation !== root.revision) return
            root.loading = false
            if (data.ok === false) {
                root.message = data.message
                return
            }
            root.message = data.progressWarning || ""
            const topics = {}
            const lookup = {}
            root.jobs = data.jobs
            root.stopWords = data.stopWords || []
            root.questions = data.asks || []
            root.pinned = data.pinned || []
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
            root.learned(data)
            if (root.pending) root.visit(root.pending, root.pendingLesson)
            else root.search(root.selected?.id || "")
        })
    }
    function learned(data) {
        progress = data.progress || {}
        known = Array.from(data.known || []).sort((a, b) => String(progress[b]?.last).localeCompare(String(progress[a]?.last)))
        featured = data.featured.map(id => byId[id]).filter(Boolean)
    }
    function when(date) {
        if (!date) return ""
        const today = new Date()
        const previous = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1)
        if (date === Qt.formatDate(today, "yyyy-MM-dd")) return "Today"
        if (date === Qt.formatDate(previous, "yyyy-MM-dd")) return "Yesterday"
        const value = new Date(date + "T12:00:00")
        return Qt.formatDate(value, value.getFullYear() === today.getFullYear() ? "d MMMM" : "d MMM yyyy")
    }
    function updateProgress(result) {
        if (!result.ok || result.warning) {
            message = result.warning || result.message
            return
        }
        const change = result.progress
        if (!change) return
        const next = Object.assign({}, progress)
        next[change.id] = change.record
        progress = next
        if (change.new && !known.includes(change.id)) {
            known = [change.id].concat(known)
            if (selected?.id === change.id) detail.congratulate(known.length)
        }
    }
    function resetProgress() {
        if (!confirmingReset) { confirmingReset = true; return }
        confirmingReset = false
        Kit.Theme.act("tools", "reset", {confirmed: true}, function(data) {
            if (!data.ok) { root.message = data.message; return }
            root.browse("", true)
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
    function openLesson(id, lesson = true) {
        pendingLesson = lesson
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
        learning = showingKnown = confirmingReset = false
        pending = ""
        page = "recipes"
        if (!visible) show()
        recipes.openCard(id)
        raise()
        requestActivate()
    }
    property bool fromPaths: false
    function openPaths() {
        page = "paths"
        pending = job = ""
        learning = true
        menuOpen = detailOpen = review = false
    }
    function openPath(gallery = false) {
        fromPaths = gallery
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
        showingKnown = confirmingReset = false
        practiceOpen = false
        page = "catalogue"
        learning = learn
        review = detailOpen = menuOpen = false
        job = id
        resetFilters()
        query.clear()
        search("")
        if (learn && visible) refresh()
        query.forceActiveFocus()
    }
    function visit(id, asLesson) {
        showingKnown = confirmingReset = false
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
        detailOpen = false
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
        if (tool.instead.length) options.push({id: "learn", label: known.includes(tool.id) ? "Ask me again" : "Learn it"})
        options.push({id: "pin", label: pinned.includes(tool.id) ? "Remove from dock" : "Keep in dock", divider: true})
        if (tool.home?.startsWith("https://")) options.push({id: "web", label: "Open its website"})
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
            else if (action === "copy") desk.copy(detail.line)
            else if (action === "learn") root.choose(results.currentIndex, true)
            else if (action === "pin") {
                const id = root.selected.id
                const keep = !root.pinned.includes(id)
                Kit.Theme.act("tools", "pin", {name: id, keep: keep}, function(data) {
                    if (data.ok) root.pinned = data.pinned
                    root.message = data.ok ? (keep ? "Kept in the dock." : "Removed from the dock.") : data.message
                })
            }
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
    } else {
        actions.close()
        menuOpen = false
    }
    onCompactChanged: menuOpen = false
    onSelectedChanged: {
        actions.close()
        if (selected && selected.id !== lastSelection) review = false
        lastSelection = selected?.id || ""
    }
    property string lastSelection: ""
    Quick.Shortcut {
        sequence: "Escape"
        enabled: root.visible
        onActivated: {
            if (root.practiceOpen) root.practiceOpen = false
            else if (root.menuOpen) root.menuOpen = false
            else if (root.confirmingReset) root.confirmingReset = false
            else if (root.showingKnown) root.showingKnown = false
            else if (root.page === "recipes") recipes.back()
            else if (root.page === "path") pathView.back()
            else if (root.page === "paths") pathsView.back()
            else if (root.review) root.review = false
            else if (root.narrow && root.detailOpen) detail.back()
            else if (!query.activeFocus && root.page === "catalogue" && !root.learning) query.forceActiveFocus()
            else if (query.text) root.browse(root.job, false)
            else root.hide()
        }
    }
    Quick.Shortcut {
        sequence: "Ctrl+C"
        enabled: root.visible && results.activeFocus && !!root.selected && detail.ready && !detail.windowApp
        onActivated: desk.copy(detail.line)
    }
    Quick.Shortcut {
        sequence: "Ctrl+F"
        enabled: root.visible
        onActivated: {
            if (root.page === "recipes" && !root.practiceOpen) {
                root.menuOpen = false
                recipes.find()
                return
            }
            root.practiceOpen = false
            root.page = "catalogue"
            root.showingKnown = root.confirmingReset = false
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
    component ProgressLine: Rectangle {
        required property real fraction
        Layout.fillWidth: true
        radius: 2
        implicitHeight: 3
        color: Kit.Theme.lineStrong
        Rectangle {
            width: parent.width * parent.fraction
            height: parent.height
            radius: 2
            color: Kit.Theme.accentBase
        }
    }
    component ResetTools: ColumnLayout {
        Layout.fillWidth: true
        Words {
            Layout.fillWidth: true
            visible: root.confirmingReset
            text: "Clear answers and uses for all tools? Your path progress will stay."
        }
        Flow {
            Layout.fillWidth: true
            Layout.preferredHeight: implicitHeight
            spacing: 4
            Kit.Button {
                kind: root.confirmingReset ? "stop" : "link"
                text: root.confirmingReset ? "Clear progress" : "Start over"
                onClicked: root.resetProgress()
            }
            Kit.Button {
                visible: root.confirmingReset
                text: "Cancel"
                onClicked: root.confirmingReset = false
            }
        }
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
    Practice {
        anchors.fill: parent
        visible: root.practiceOpen
        active: root.visible && root.practiceOpen
        onLeave: root.practiceOpen = false
    }
    Kit.SideMenu {
        id: navigation
        parent: root.contentItem
        compact: root.compact
        width: Math.min(parent.width, Kit.Theme.grow(240))
        visible: root.visible && root.compact && root.menuOpen
        onClosed: root.menuOpen = false
    }
    RowLayout {
        id: columns
        visible: !root.practiceOpen
        anchors.fill: parent
        spacing: 0
        Rectangle {
            id: sidebar
            color: Kit.Theme.surfaceSidebar
            visible: !root.compact
            Layout.fillHeight: true
            Layout.preferredWidth: Kit.Theme.grow(216)
            ColumnLayout {
                parent: root.compact ? navigation.contentItem : sidebar
                visible: root.page !== "recipes" || recipes.choosing
                anchors.fill: parent
                anchors.margins: 8
                anchors.topMargin: 12
                spacing: 1
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Learn"
                    glyph: "book-open"
                    implicitHeight: Kit.Theme.grow(30)
                    selected: root.learning
                    onClicked: root.browse("", true)
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Find a tool"
                    glyph: "magnifying-glass"
                    implicitHeight: Kit.Theme.grow(30)
                    selected: root.page === "catalogue" && !root.learning && !root.job
                    onClicked: root.browse("", false)
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Recipes"
                    selected: root.page === "recipes"
                    hint: root.recipeCount ? String(root.recipeCount) : ""
                    glyph: "cards-three"
                    implicitHeight: Kit.Theme.grow(30)
                    onClicked: root.openRecipe("")
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Practice sites"
                    hint: "2"
                    glyph: "flask"
                    implicitHeight: Kit.Theme.grow(30)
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
                        selected: root.page === "catalogue" && modelData.id === root.job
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
                    visible: root.index.length > 0 && root.height > Kit.Theme.grow(540)
                    color: Kit.Theme.textSecondary
                    text: root.index.length + " tools · Search works offline"
                    font.pixelSize: Kit.Theme.caption
                }
            }
        }
        Recipes {
            id: recipes
            visible: root.page === "recipes"
            active: root.visible && visible
            compact: root.compact
            navHost: root.compact ? navigation.contentItem : sidebar
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            Layout.minimumHeight: 0
            onMenu: root.menuOpen = true
            onDismiss: root.menuOpen = false
            onLeave: root.browse("", true)
        }
        OfflinePaths {
            id: pathsView
            visible: root.page === "paths"
            active: root.visible && visible
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            Layout.minimumHeight: 0
            onWeb: root.openPath(true)
            onLeave: root.browse("", true)
        }
        LearningPath {
            id: pathView
            visible: root.page === "path"
            active: root.visible && root.page === "path"
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            onLeave: root.fromPaths ? root.openPaths() : root.browse("", true)
            onPractice: root.practiceOpen = true
            onNetwork: root.browse("network", false)
        }
        ColumnLayout {
            id: catalogue
            visible: root.page === "catalogue"
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.margins: root.width < 640 ? 16 : root.narrow ? 20 : 24
            spacing: 14
            GridLayout {
                visible: root.learning && !root.showingKnown
                Layout.fillWidth: true
                columns: width > Kit.Theme.grow(455) ? 2 : 1
                Heading { Layout.fillWidth: true; text: "What do you want to do?" }
                Kit.Button { text: "Learning paths"; glyph: "book-open"; onClicked: root.openPaths() }
            }
            RowLayout {
                visible: !root.showingKnown
                Layout.fillWidth: true
                Kit.Button {
                    visible: root.compact
                    text: "Menu"
                    surface: Kit.Theme.surfaceRaised
                    onClicked: root.menuOpen = true
                }
                Kit.Field {
                    id: query
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    Layout.preferredHeight: Math.max(38, Kit.Theme.listHeight - 4)
                    placeholderText: root.topic ? "Find inside " + root.topic.title : "Find a tool"
                    Words {
                        visible: !query.text && query.width > Kit.Theme.grow(380)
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
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: root.learning && root.showingKnown
                spacing: 10
                Kit.Button {
                    kind: "link"
                    text: "Learn"
                    glyph: "arrow-left"
                    onClicked: { root.showingKnown = root.confirmingReset = false }
                }
                Heading { text: root.countLabel }
                Words {
                    Layout.fillWidth: true
                    text: root.started ? "Newest first. Press one to see its line again." : "Answer a tool’s question and use it twice to see it here."
                    color: Kit.Theme.textSecondary
                    font.pixelSize: Kit.Theme.label
                }
                ListView {
                    id: learnedList
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: 0
                    clip: true
                    readonly property var pending: Object.keys(root.progress).filter(id => !root.known.includes(id))
                    model: root.known.concat(pending.length ? ["", ...pending] : [])
                    boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: Kit.ScrollBar {}
                    delegate: C.AbstractButton {
                        id: learnedRow
                        required property string modelData
                        readonly property var row: root.byId[modelData]
                        readonly property var record: root.progress[modelData]
                        readonly property bool complete: root.known.includes(modelData)
                        width: learnedList.width - 6
                        height: Math.max(44, recordLine.implicitHeight + 10)
                        anchors.margins: 0
                        enabled: !!row
                        onClicked: root.visit(modelData, !complete && !record.asked)
                        Keys.onReturnPressed: click()
                        hoverEnabled: true
                        Accessible.name: row ? row.name + ". " + row.does : "Nearly there"
                        background: Rectangle {
                            radius: 6
                            color: learnedRow.visualFocus || learnedRow.hovered ? Kit.Theme.surfaceHover : "transparent"
                        }
                        RowLayout {
                            id: recordLine
                            width: parent.width - 20
                            anchors.centerIn: parent
                            spacing: 10
                            Words {
                                Layout.preferredWidth: learnedRow.row ? Math.min(parent.width * .42, Kit.Theme.grow(114)) : parent.width
                                Layout.minimumWidth: 0
                                text: learnedRow.row?.name || "Nearly there · " + learnedList.pending.length
                                font.weight: Font.Medium
                                elide: Text.ElideMiddle
                                maximumLineCount: 2
                            }
                            Words {
                                visible: !!learnedRow.row && parent.width > Kit.Theme.grow(390)
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                text: learnedRow.complete ? learnedRow.row?.does || "" :
                                      learnedRow.record?.asked ? "Question answered" : "Question still open"
                                color: Kit.Theme.textSecondary
                                font.pixelSize: Kit.Theme.label
                            }
                            Dots { level: learnedRow.row?.level || 0 }
                            Words {
                                visible: !!learnedRow.row
                                Layout.preferredWidth: Kit.Theme.grow(106)
                                Layout.minimumWidth: 0
                                horizontalAlignment: Text.AlignRight
                                font.pixelSize: Kit.Theme.caption
                                color: Kit.Theme.textTertiary
                                text: learnedRow.complete ? root.when(learnedRow.record?.last) :
                                      !learnedRow.record?.asked ? "Answer it" : (learnedRow.record.used || 0) + " of 2 uses"
                            }
                        }
                    }
                }
                ResetTools { visible: root.inlineProgress && root.started }
            }
            Flickable {
                id: home
                visible: root.learning && !root.showingKnown && root.index.length > 0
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
                    Kit.Button {
                        visible: root.inlineProgress
                        text: root.countLabel
                        onClicked: root.showingKnown = true
                    }
                    Rectangle {
                        visible: root.course.length > 0
                        Layout.fillWidth: true
                        implicitHeight: intro.implicitHeight + 30
                        color: Kit.Theme.accentSoft
                        radius: 10
                        GridLayout {
                            id: intro
                            width: parent.width - 30
                            anchors.centerIn: parent
                            columns: width > Kit.Theme.grow(350) ? 2 : 1
                            columnSpacing: 14
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                Words {
                                    Layout.fillWidth: true
                                    color: Kit.Theme.textSecondary
                                    font.pixelSize: Kit.Theme.label
                                    text: root.nextStep < 0 ? "All steps complete" : root.nextStep === 0 ?
                                        "New here? Start with this" : "Carry on · Web apps, step " + (root.nextStep + 1) + " of " + root.course.length
                                }
                                Words {
                                    Layout.fillWidth: true
                                    font.pixelSize: Kit.Theme.section
                                    font.weight: Font.DemiBold
                                    text: root.nextStep > 0 ? root.course[root.nextStep].title :
                                          "Web apps, step by step. " + root.course.length + " steps, about 10 minutes each."
                                }
                                ProgressLine { visible: root.nextStep > 0; fraction: Math.max(0, root.nextStep) / Math.max(1, root.course.length) }
                            }
                            Kit.Button {
                                kind: "primary"
                                text: root.nextStep < 0 ? "See summary" : "Open step " + (root.nextStep + 1)
                                onClicked: root.openPath()
                            }
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Heading {
                            text: !root.featured.length ? "All reviewed lessons complete" : root.started ? "Good next tools for you" : "Good first tools"
                            font.pixelSize: Kit.Theme.section
                        }
                        Row {
                            visible: lessons.width > Kit.Theme.grow(525)
                            spacing: 12
                            Repeater {
                                model: ["Starting", "Working", "Advanced"]
                                delegate: Row {
                                    required property int index
                                    required property string modelData
                                    spacing: 6
                                    Dots { level: index + 1; anchors.verticalCenter: parent.verticalCenter }
                                    Words { text: modelData; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.caption }
                                }
                            }
                        }
                    }
                    GridLayout {
                        id: featuredGrid
                        Layout.fillWidth: true
                        columns: width > Kit.Theme.grow(585) ? 3 : width > Kit.Theme.grow(390) ? 2 : 1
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
                                        readonly property var record: root.progress[card.modelData.id]
                                        text: !record ? "New to you" : record.used ? "Used " + record.used +
                                              (record.used === 1 ? " time" : " times") : "Question answered"
                                        color: record ? Kit.Theme.stateOk : Kit.Theme.textTertiary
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
                visible: root.showMain && !root.learning && root.matches.length > 0 && (!root.shortList || root.grouped)
                Layout.fillWidth: true
                spacing: 2
                Heading {
                    text: root.headline()
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
                Words {
                    visible: !root.shortList && !root.narrow && (root.grouped || !!root.question)
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.textSecondary
                    text: root.grouped ? (root.topic?.question || "") + " " + root.matches.length + " tools, " +
                          root.matches.filter(t => t.installed === true).length + " on this stick." :
                          root.first ? "Start with " + root.first.name + "." : ""
                }
            }
            Flow {
                visible: root.showMain && !root.learning && !!root.job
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
                visible: root.showMain && !root.learning && root.matches.length > 0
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
                visible: root.showMain && results.activeFocus && !!root.selected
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
            Layout.preferredWidth: Kit.Theme.grow(252)
            color: Kit.Theme.surfaceSidebar
            visible: root.page === "catalogue" && root.learning && root.index.length > 0 && !root.inlineProgress
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 10
                Kit.Row {
                    visible: !root.showingKnown
                    Layout.fillWidth: true
                    text: root.countLabel
                    typeSize: Kit.Theme.section
                    inset: 0
                    onClicked: root.showingKnown = true
                }
                Heading { text: "How it counts"; visible: root.showingKnown; font.pixelSize: Kit.Theme.section }
                Words {
                    Layout.fillWidth: true
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.textSecondary
                    text: root.showingKnown ? "Your progress stays on this desk. You can carry it in a loadout." :
                          "A tool counts when you answer its question and use it twice."
                }
                ListView {
                    id: tracks
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: 0
                    Layout.maximumHeight: Kit.Theme.grow(250)
                    visible: !root.showingKnown && root.started
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    model: root.tracks
                    C.ScrollBar.vertical: Kit.ScrollBar {}
                    delegate: ColumnLayout {
                        required property var modelData
                        width: tracks.width - 6
                        height: implicitHeight + 12
                        spacing: 5
                        RowLayout {
                            Layout.fillWidth: true
                            Words {
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                text: modelData.title
                                font.pixelSize: Kit.Theme.label
                            }
                            Words {
                                text: modelData.started ? modelData.known + " of " + modelData.count : "Not started"
                                font.pixelSize: Kit.Theme.caption
                                color: Kit.Theme.textSecondary
                            }
                        }
                        ProgressLine { fraction: modelData.known / Math.max(1, modelData.count) }
                        Item { implicitHeight: 3 }
                    }
                }
                ColumnLayout {
                    visible: !root.started && !root.showingKnown
                    Layout.fillWidth: true
                    spacing: 8
                    Words { text: "How this works"; font.weight: Font.Medium }
                    Repeater {
                        model: ["Pick a job on the left, or say it in the box.", "Read the line. Every part is explained.", "Put it in Terminal. You press Enter."]
                        delegate: RowLayout {
                            required property int index
                            required property string modelData
                            Layout.fillWidth: true
                            Words { text: index + 1; Layout.alignment: Qt.AlignTop; color: Kit.Theme.textTertiary }
                            Words { Layout.fillWidth: true; text: modelData; font.pixelSize: Kit.Theme.label; color: Kit.Theme.textSecondary }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                Words {
                    Layout.fillWidth: true
                    visible: !root.showingKnown && root.height > Kit.Theme.grow(480)
                    text: "Practice sites included"
                    font.weight: Font.Medium
                }
                Words {
                    Layout.fillWidth: true
                    visible: !root.showingKnown && root.height > Kit.Theme.grow(480)
                    text: "Broken on purpose, and kept on this computer. Learn there first."
                    color: Kit.Theme.textSecondary
                    font.pixelSize: Kit.Theme.label
                }
                ResetTools { visible: root.showingKnown && root.started }
            }
        }
        ToolDetail {
            id: detail
            parent: root.narrow ? catalogue : columns
            visible: root.page === "catalogue" && root.showDetail
            Layout.fillWidth: root.narrow
            Layout.fillHeight: true
            Layout.minimumHeight: 0
            Layout.minimumWidth: 0
            Layout.preferredWidth: Math.round(300 + 200 * root.extraScale)
            resultCount: root.matches.length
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
            onAnswered: id => Kit.Theme.act("tools", "answer", {name: id}, root.updateProgress)
            onUsed: result => root.updateProgress(result)
        }
    }
}
