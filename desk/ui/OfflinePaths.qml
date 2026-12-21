pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: root
    required property bool active
    signal leave()
    signal web()
    property var courses: []
    property int selected: 0
    property int position: -1
    property bool finished: false
    property int revision: 0
    property bool guided: true
    property bool busy: false
    property bool passed: false
    property bool placed: false
    property bool changedFile: false
    property bool showing: false
    property string preview: ""
    property string location: ""
    property alias finding: answer.text
    property string message: ""
    property string errorText: ""
    readonly property bool narrow: width < Kit.Theme.grow(774)
    readonly property var course: courses[selected]
    readonly property var step: course?.steps[position]
    readonly property int count: course ? done(course) : 0
    readonly property int next: course ? course.steps.findIndex(s => !s.done) : -1
    readonly property bool gallery: !step && !finished

    function done(item) { return item.steps.filter(s => s.done).length }
    function refresh() {
        const ticket = ++revision
        errorText = ""
        reset()
        Kit.Theme.call("State", ["learn"], data => {
            if (!root.active || ticket !== root.revision) return
            if (!data.steps || !data.offline) {
                root.courses = []
                root.errorText = data.message || "Check the installed paths."
                return
            }
            const first = {title: "Web apps", summary: "From a first look at a site to a report",
                           steps: data.steps.map(s => Object.assign({}, s, {done: s.known}))}
            root.courses = [first].concat(data.offline)
        })
    }
    function reset() {
        position = -1
        finished = false
        busy = passed = placed = changedFile = showing = false
        preview = location = message = ""
        answer.clear()
        gap.clear()
        page.contentY = 0
    }
    function back() {
        if (gallery) leave()
        else {
            ++revision
            reset()
        }
    }
    function open(index) {
        selected = index
        if (index === 0) { web(); return }
        guided = true
        if (next === -1) {
            reset()
            finished = true
        } else choose(next)
    }
    function choose(index) {
        if (!course?.steps[index]) return
        ++revision
        reset()
        position = index
        request("sample")
    }
    function request(action) {
        if (busy || !step) return
        const ticket = ++revision
        busy = true
        message = ""
        const args = {path: course.id, id: step.id}
        if (action === "answer") args.answer = answer.text
        if (action === "put") args.gap = gap.text
        Kit.Theme.act("learn", action, args, data => {
            if (ticket !== root.revision || !root.active) return
            root.busy = false
            root.placed = action === "put" && !!data.ok
            root.changedFile = !!data.changed
            if (data.changed) {
                root.preview = root.location = ""
                root.showing = root.passed = false
            } else if (action === "sample" || action === "restore") {
                root.location = data.location || ""
                root.preview = data.preview || ""
                root.message = data.ok ? "" : data.message
                if (action === "restore") {
                    answer.clear()
                    gap.clear()
                }
            } else {
                root.message = root.placed ? "Press Enter in Terminal, then come back with your finding." : data.message || ""
                root.passed = action === "answer" && !!data.correct
                if (root.passed) {
                    const items = root.courses.slice()
                    const steps = root.course.steps.slice()
                    steps[root.position] = Object.assign({}, root.step, {done: true})
                    items[root.selected] = Object.assign({}, root.course, {steps: steps})
                    root.courses = items
                }
            }
            if (action !== "sample" || root.changedFile) Qt.callLater(root.reveal)
        })
    }
    function reveal() { page.contentY = Math.max(0, page.contentHeight - page.height) }
    function advance() {
        if (next < 0) {
            reset()
            finished = true
        } else choose(next)
    }
    onActiveChanged: {
        if (active) refresh()
        else { ++revision; reset() }
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    component Small: Words {
        color: Kit.Theme.textSecondary
        font.pixelSize: Kit.Theme.label
    }
    component Rule: Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: Kit.Theme.lineHairline
    }
    component Aside: ColumnLayout {
        spacing: 12
        Words {
            text: root.gallery ? root.course?.title || "" : "How much help?"
            font.pixelSize: root.gallery ? Kit.Theme.section : Kit.Theme.label
            font.weight: Font.DemiBold
        }
        Small {
            visible: root.gallery
            text: root.next >= 0 ? "You have " + root.count + " of " + root.course.steps.length +
                  " steps. Next up is “" + root.course.steps[root.next].title + "”." : "Every step is complete."
        }
        Kit.Button {
            visible: root.gallery
            text: root.next < 0 ? "Review path" : "Open step " + (root.next + 1)
            kind: "primary"
            onClicked: root.open(root.selected)
        }
        ColumnLayout {
            visible: !root.gallery
            spacing: 6
            Repeater {
                model: ["Fill the gaps", "On my own"]
                Kit.Row {
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    implicitHeight: Kit.Theme.grow(46)
                    text: modelData
                    typeSize: Kit.Theme.label
                    detail: index ? "Only the goal" : root.step?.help || ""
                    selected: root.guided === (index === 0)
                    surface: Kit.Theme.surfaceRaised
                    onClicked: {
                        root.guided = index === 0
                        root.showing = !root.guided
                        if (!root.passed) root.message = ""
                    }
                }
            }
        }
        Rule {}
        Words {
            text: root.gallery ? "You will use" : "Why this matters"
            font.pixelSize: Kit.Theme.label
            font.weight: Font.Medium
        }
        Small { visible: !root.gallery; text: root.step?.reason || "" }
        ColumnLayout {
            visible: root.gallery
            spacing: 6
            Repeater {
                model: root.course ? root.course.steps.map(s => s.tool).filter((t, i, a) => a.indexOf(t) === i) : []
                Small { required property string modelData; text: modelData }
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        Flickable {
            id: page
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            contentWidth: width
            contentHeight: body.implicitHeight + 44
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: body
                x: page.width < 500 ? 14 : 24
                y: 22
                width: page.width - 2 * x
                spacing: 15
                RowLayout {
                    visible: !root.finished
                    Words {
                        text: root.gallery ? "Learning paths" : root.course?.title || ""
                        font.pixelSize: Kit.Theme.title
                        font.weight: Font.DemiBold
                    }
                    Small {
                        visible: !root.gallery
                        Layout.fillWidth: false
                        text: root.count + " of " + (root.course?.steps.length || 0)
                    }
                }
                Small { visible: !!root.errorText; text: root.errorText; color: Kit.Theme.stateWarn }
                Small {
                    visible: root.gallery
                    Layout.topMargin: -13
                    text: "Each one is a small story with real tools. Files to work on are on the stick."
                }
                GridLayout {
                    visible: root.gallery
                    Layout.fillWidth: true
                    columns: body.width >= Kit.Theme.grow(590) ? 2 : 1
                    rowSpacing: 10
                    columnSpacing: 10
                    uniformCellWidths: true
                    Repeater {
                        model: root.courses
                        C.AbstractButton {
                            id: tile
                            required property var modelData
                            required property int index
                            readonly property int done: root.done(modelData)
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            implicitHeight: Math.max(Kit.Theme.grow(118), tileText.implicitHeight + 26)
                            padding: 14
                            leftPadding: 16
                            rightPadding: 16
                            focusPolicy: Qt.StrongFocus
                            hoverEnabled: true
                            Accessible.name: modelData.title + ", " + modelData.summary
                            Keys.onReturnPressed: click()
                            onClicked: {
                                root.selected = index
                                if (root.narrow) root.open(index)
                            }
                            background: Rectangle {
                                color: root.selected === tile.index || tile.hovered ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                                radius: 12
                                border.width: tile.visualFocus ? 2 : 0
                                border.color: Kit.Theme.accentBase
                            }
                            contentItem: ColumnLayout {
                                id: tileText
                                spacing: 4
                                RowLayout {
                                    Words {
                                        text: tile.modelData.title
                                        font.weight: Font.DemiBold
                                        font.pixelSize: Kit.Theme.section
                                    }
                                    Small {
                                        Layout.fillWidth: false
                                        text: tile.index ? "Offline" : "Practice site"
                                        color: tile.index ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                                        font.pixelSize: Kit.Theme.caption
                                    }
                                }
                                Small { text: tile.modelData.summary }
                                Item { Layout.fillHeight: true }
                                Rectangle {
                                    visible: tile.done > 0
                                    Layout.fillWidth: true
                                    implicitHeight: 3
                                    color: Kit.Theme.lineStrong
                                    radius: 2
                                    Rectangle {
                                        width: parent.width * tile.done / tile.modelData.steps.length
                                        height: parent.height
                                        radius: 2
                                        color: Kit.Theme.accentBase
                                    }
                                }
                                Small {
                                    font.pixelSize: Kit.Theme.caption
                                    text: tile.done ? tile.done + " of " + tile.modelData.steps.length + " steps" :
                                          tile.index ? "6 steps, about 48 minutes" : "8 steps, about 80 minutes"
                                }
                            }
                        }
                    }
                }
                Small {
                    visible: root.gallery
                    text: "Offline paths need no network and touch nothing but their own copy of the files."
                    color: Kit.Theme.textTertiary
                }
                ColumnLayout {
                    visible: !!root.step
                    spacing: 2
                    Repeater {
                        model: root.step ? root.course.steps : []
                        C.AbstractButton {
                            id: row
                            required property int index
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            padding: 12
                            implicitHeight: Math.max(Kit.Theme.grow(42), contentItem.implicitHeight + 10)
                            focusPolicy: Qt.StrongFocus
                            Accessible.name: modelData.title + (modelData.done ? ", complete" : "")
                            Keys.onReturnPressed: click()
                            onClicked: root.choose(index)
                            background: Rectangle {
                                radius: 8
                                color: row.index === root.position || row.hovered ? Kit.Theme.surfaceHover : "transparent"
                                border.width: row.visualFocus ? 2 : 0
                                border.color: Kit.Theme.accentBase
                            }
                            contentItem: RowLayout {
                                spacing: 12
                                Small {
                                    Layout.fillWidth: false
                                    Layout.preferredWidth: 16
                                    text: row.index + 1
                                    color: row.index === root.position ? Kit.Theme.accentBase : Kit.Theme.textSecondary
                                }
                                Words { text: row.modelData.title }
                                Small {
                                    Layout.fillWidth: false
                                    visible: body.width > 350
                                    text: row.modelData.tool
                                    color: Kit.Theme.textTertiary
                                    font.pixelSize: Kit.Theme.caption
                                    Layout.rightMargin: 46
                                }
                                Kit.Icon { name: "check"; opacity: row.modelData.done ? 1 : 0; tint: Kit.Theme.stateOk }
                            }
                        }
                    }
                }
                Rule { visible: !!root.step }
                Aside { visible: root.narrow && !!root.step; Layout.fillWidth: true; Layout.minimumWidth: 0 }
                ColumnLayout {
                    visible: !!root.step
                    spacing: 4
                    Words { text: root.step?.goal || "" }
                    Small { visible: root.guided; text: root.step?.help || "" }
                }
                Rectangle {
                    visible: !!root.step && !root.changedFile
                    Layout.fillWidth: true
                    implicitHeight: fileInfo.implicitHeight + 18
                    color: Kit.Theme.surfaceRaised
                    radius: 10
                    RowLayout {
                        id: fileInfo
                        width: parent.width - 24
                        anchors.centerIn: parent
                        spacing: 10
                        Kit.Icon { name: "file-text"; tint: Kit.Theme.textSecondary }
                        ColumnLayout {
                            spacing: 2
                            Small { text: root.step?.file || ""; color: Kit.Theme.textPrimary; font.weight: Font.Medium }
                            Small { text: "Made for this path. The records are invented."; font.pixelSize: Kit.Theme.caption }
                        }
                        Kit.Button {
                            text: root.showing ? "Hide" : "Show it"
                            enabled: !!root.location
                            surface: Kit.Theme.surfaceHover
                            onClicked: root.showing = !root.showing
                        }
                    }
                }
                TextEdit {
                    visible: root.showing && !!root.location
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    readOnly: true
                    selectByMouse: true
                    textFormat: TextEdit.PlainText
                    wrapMode: TextEdit.Wrap
                    text: root.location + "\n\n" + root.preview
                    font.family: Kit.Theme.mono
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.textSecondary
                }
                GridLayout {
                    visible: root.changedFile
                    columns: body.width > Kit.Theme.grow(430) ? 3 : 1
                    columnSpacing: 12
                    Kit.Icon { name: "warning"; tint: Kit.Theme.stateWarn }
                    ColumnLayout {
                        Words { text: (root.step?.file || "") + " is missing or changed" }
                        Small { text: "The answers would not fit any more." }
                    }
                    Kit.Button {
                        text: "Put back the original"
                        kind: "primary"
                        enabled: !root.busy
                        onClicked: root.request("restore")
                    }
                }
                GridLayout {
                    visible: !!root.location && root.guided
                    Layout.fillWidth: true
                    columns: body.width > Kit.Theme.grow(484) ? 2 : 1
                    columnSpacing: 8
                    Rectangle {
                        Layout.fillWidth: true
                        color: Kit.Theme.surfaceTerminal
                        implicitHeight: command.implicitHeight + 14
                        radius: 8
                        GridLayout {
                            id: command
                            width: parent.width - 24
                            anchors.centerIn: parent
                            columns: width > Kit.Theme.grow(330) ? 4 : 1
                            columnSpacing: 0
                            Small {
                                Layout.fillWidth: false
                                text: root.step?.gaps.split("____")[0] || ""
                                font.family: Kit.Theme.mono
                                color: Kit.Theme.codeCommand
                            }
                            Kit.Field {
                                id: gap
                                Layout.preferredWidth: Kit.Theme.grow(112)
                                maximumLength: 100
                                font.family: Kit.Theme.mono
                                Accessible.name: root.step?.help || ""
                                onAccepted: if (text.trim()) root.request("put")
                            }
                            Small {
                                Layout.fillWidth: false
                                text: root.step?.gaps.split("____")[1] || ""
                                font.family: Kit.Theme.mono
                                color: Kit.Theme.codeValue
                            }
                            Item { Layout.fillWidth: true }
                        }
                    }
                    Kit.Button {
                        text: "Put in Terminal"
                        kind: "primary"
                        enabled: !root.busy
                        onClicked: root.request("put")
                    }
                }
                ColumnLayout {
                    visible: !!root.location
                    spacing: 8
                    Small { text: root.step?.question || ""; font.weight: Font.Medium; color: Kit.Theme.textPrimary }
                    RowLayout {
                        Kit.Field {
                            id: answer
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            placeholderText: "Your finding"
                            maximumLength: 120
                            Accessible.name: root.step?.question || ""
                            onAccepted: if (text.trim()) root.request("answer")
                            onTextEdited: { root.message = ""; root.passed = false }
                            readOnly: root.busy
                        }
                        Kit.Button {
                            text: "Check"
                            enabled: !root.busy
                            onClicked: root.request("answer")
                        }
                    }
                }
                RowLayout {
                    visible: !!root.message
                    Kit.Icon { name: root.passed || root.placed ? "check" : "warning"; tint: root.passed || root.placed ? Kit.Theme.stateOk : Kit.Theme.stateWarn }
                    Small { text: root.message; color: root.passed || root.placed ? Kit.Theme.stateOk : Kit.Theme.stateWarn }
                }
                Kit.Button {
                    visible: root.passed
                    Layout.alignment: Qt.AlignRight
                    kind: "primary"
                    text: root.next < 0 ? "Finish path" : "Next · " + root.course.steps[root.next].title
                    onClicked: root.advance()
                }
                ColumnLayout {
                    visible: root.finished
                    spacing: 14
                    RowLayout {
                        Kit.Icon { name: "check"; tint: Kit.Theme.stateOk }
                        Words { text: "You finished " + (root.course?.title || ""); font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                    }
                    Small { text: root.course?.outcome || "" }
                    GridLayout {
                        columns: body.width > Kit.Theme.grow(380) ? 2 : 1
                        Kit.Button { text: "Review this path"; onClicked: root.choose(0) }
                        Kit.Button {
                            kind: "primary"
                            text: root.selected + 1 < root.courses.length ? "Next path · " + root.courses[root.selected + 1].title : "All paths"
                            onClicked: root.selected + 1 < root.courses.length ? root.open(root.selected + 1) : root.back()
                        }
                    }
                }
                Kit.Button { text: root.gallery ? "Back to Learn" : "All paths"; kind: "link"; onClicked: root.back() }
            }
        }
        Rectangle {
            visible: !root.narrow && !root.finished && !!root.course
            Layout.fillHeight: true
            Layout.preferredWidth: Kit.Theme.grow(252)
            color: Kit.Theme.surfaceSidebar
            Flickable {
                anchors.fill: parent
                clip: true
                contentWidth: width
                contentHeight: side.implicitHeight + 44
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: Kit.ScrollBar {}
                Aside { id: side; x: 20; y: 22; width: parent.width - 40 }
            }
        }
    }
}
