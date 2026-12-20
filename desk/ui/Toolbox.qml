pragma ComponentBehavior: Bound

import QtQuick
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
    readonly property var selected: matches[results.currentIndex] || null
    readonly property var first: matches[0] || null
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
    function search(keep) {
        const words = query.text.trim().toLowerCase().split(/\s+/).filter(Boolean)
        const rows = []
        for (const item of index) {
            const tool = item.tool
            if (job && !tool.jobs.includes(job)) continue
            if (!words.every(w => item.text.includes(w))) continue
            const score = words.reduce((n, w) => n + (item.name.startsWith(w) ? 2 : item.name.includes(w) ? 1 : 0), 0)
            rows.push({tool: tool, name: item.name, score: score,
                       level: job && tool.start === job ? 0 : tool.level || 4})
        }
        rows.sort((a, b) => b.score - a.score || a.level - b.level ||
                  (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))
        matches = rows.map(item => item.tool)
        results.currentIndex = matches.length ? Math.max(0, matches.findIndex(tool => tool.id === keep)) : -1
        if (results.currentIndex > 0) results.positionViewAtIndex(results.currentIndex, ListView.Contain)
        else results.positionViewAtBeginning()
    }
    function browse(id, learn) {
        practiceOpen = false
        page = "catalogue"
        learning = learn
        review = detailOpen = menuOpen = false
        job = id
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
        query.text = tool.name
        search(id)
        choose(results.currentIndex, asLesson)
    }
    function choose(i, asLesson) {
        if (!matches[i]) return
        results.currentIndex = i
        detailOpen = true
        review = asLesson
        if (narrow || review) Qt.callLater(detail.focusContent)
    }
    function move(step) {
        if (!matches.length) return
        learning = review = false
        results.currentIndex = (results.currentIndex + step + matches.length) % matches.length
        results.positionViewAtIndex(results.currentIndex, ListView.Contain)
    }
    function headline() {
        const n = matches.length
        // No matches show Kit.Empty instead of a heading.
        if (!n) return ""
        if (!job && !query.text.trim()) return "All " + n + " tools"
        if (n === 1) return "One match: " + first.name
        const number = ["", "", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"][n] || String(n)
        return number + " tools do this." + (first.first && first.installed !== false ? " Start with " + first.name + "." : "")
    }
    onVisibleChanged: if (visible) {
        refresh()
        if (page === "catalogue") query.forceActiveFocus()
    }
    onCompactChanged: menuOpen = false
    onSelectedChanged: if (selected) review = false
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
            Layout.preferredWidth: root.compact ? root.width : Math.round(214 * Kit.Theme.scale)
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
                    text: "Recipe cards"
                    glyph: "cards-three"
                    implicitHeight: Kit.Theme.rowHeight + 4
                    onClicked: root.openRecipe("")
                }
                Kit.Row {
                    Layout.fillWidth: true
                    text: "Practice sites"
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
                        height: Kit.Theme.rowHeight + 3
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
                    Layout.preferredHeight: Math.max(42, Kit.Theme.listHeight)
                    placeholderText: "Try “photo” or “wireless devices”"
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
            Kit.Empty {
                visible: !!root.message && !root.index.length && !root.loading
                Layout.fillWidth: true
                Layout.topMargin: 40
                failed: true
                title: "The tool list did not load"
                text: root.message + " Your tools are still installed."
                action: "Try again"
                onActed: root.refresh()
            }
            Flickable {
                id: home
                visible: root.learning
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
                    Kit.Wait {
                        Layout.fillWidth: true
                        running: root.waiting
                        doing: "Looking up the tools"
                        tiles: 3
                        tileHeight: 86
                        columns: featuredGrid.columns
                        blocker: "The desk service may be busy with a long job. Its log says what it is doing."
                        fix: "Ask again"
                        onFixed: root.refresh()
                    }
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
            Heading { text: root.headline(); visible: !root.learning && root.matches.length > 0 }
            Words {
                Layout.fillWidth: true
                visible: !root.learning && root.matches.length > 0
                color: Kit.Theme.textSecondary
                text: root.job ? root.jobs.find(j => j.id === root.job)?.question || "" :
                      query.text.trim() ? "Best matches first" : "Easiest first"
            }
            Kit.Wait {
                Layout.fillWidth: true
                running: root.waiting && !root.learning
                doing: "Looking up the tools"
                tiles: 4
                tileHeight: 58
                blocker: "The desk service may be busy with a long job. Its log says what it is doing."
                fix: "Ask again"
                onFixed: root.refresh()
            }
            Kit.Empty {
                visible: !root.learning && !root.matches.length && root.index.length > 0
                Layout.fillWidth: true
                Layout.topMargin: 40
                glyph: "magnifying-glass"
                title: query.text.trim() ? "Nothing matches “" + query.text.trim() + "”" : "No tools for this job"
                text: query.text.trim() ? "Use fewer words, or a word for what you want to do." : "Choose a different job, or search all the tools."
                action: query.text.trim() ? "Clear the search" : "Search all the tools"
                onActed: root.browse(query.text.trim() ? root.job : "", false)
            }
            ListView {
                id: results
                visible: !root.learning && root.matches.length > 0
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.matches
                spacing: 8
                keyNavigationEnabled: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: Kit.ScrollBar {}
                delegate: C.AbstractButton {
                    id: row
                    required property int index
                    required property var modelData
                    readonly property var other: modelData.instead[0]
                    width: results.width
                    height: Math.max(58, summary.implicitHeight + 16)
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    Accessible.name: modelData.name + ". " + modelData.does + " " + modelData.difficulty
                    background: Rectangle {
                        radius: 10
                        color: row.visualFocus || row.index === results.currentIndex ? Kit.Theme.accentSoft :
                               row.hovered ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                    }
                    onClicked: root.choose(index, false)
                    Keys.onReturnPressed: click()
                    onActiveFocusChanged: if (activeFocus) {
                        results.currentIndex = index
                        results.positionViewAtIndex(index, ListView.Contain)
                    }
                    // Three columns as 2.6: the name, what it does well over its catch, then its level.
                    RowLayout {
                        id: summary
                        width: row.width - 28
                        x: 14
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 14
                        Words {
                            Layout.preferredWidth: Math.round(86 * Kit.Theme.scale)
                            text: row.modelData.name
                            font.weight: Font.Medium
                            elide: Text.ElideRight
                            wrapMode: Text.NoWrap
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Words {
                                Layout.fillWidth: true
                                text: row.modelData.does
                                // One line as 2.6; a second at larger text sizes instead of cutting words.
                                maximumLineCount: 2
                                elide: Text.ElideRight
                                wrapMode: Text.Wrap
                            }
                            Words {
                                Layout.fillWidth: true
                                color: Kit.Theme.textSecondary
                                font.pixelSize: Kit.Theme.label
                                text: row.modelData.limit || (row.other ? row.other.name + ": " + row.other.why : "")
                                visible: !!text
                                elide: Text.ElideRight
                                wrapMode: Text.NoWrap
                            }
                        }
                        Dots { level: row.modelData.level }
                        Words {
                            text: row.modelData.installed === false ? "Missing" :
                                  row.index === 0 && row.modelData.first ? "Start here" : row.modelData.difficulty
                            color: row.modelData.installed === false ? Kit.Theme.stateWarn :
                                   row.index === 0 && row.modelData.first ? Kit.Theme.accentBase : Kit.Theme.textTertiary
                            font.pixelSize: Kit.Theme.label
                            wrapMode: Text.NoWrap
                            visible: summary.width > 360 * Kit.Theme.scale
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 250 * Kit.Theme.scale
            color: Kit.Theme.surfaceSidebar
            visible: root.page === "catalogue" && root.learning && !root.compact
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
            Layout.preferredWidth: root.narrow ? root.width : Math.round(290 * Kit.Theme.scale)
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
