pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C

// The one question window (R27): 372 wide, corner 14, at most three actions. Window.qml and Panel.qml
// put it over the middle of their window behind a 62% cover (ask()); QuestionWindow.qml shows it with
// nothing in front. The first action is the cautious one and takes Escape; the main one takes Enter.
//
// actions: [{id, title, kind: "main" | "stop" | "", verb: "Putting back…", apart: bool}]
// An action with a verb waits in place: the window calls finish() or fail() when the work is done.
Rectangle {
    id: root
    property string glyph: "question"
    // "" grey, "stop" for something that can't be undone, "warn" for something that went wrong.
    property string tone: ""
    property string title: ""
    property string text: ""
    // More to read, closed at first: a short list under a link.
    property string factsTitle: "More"
    property var facts: []
    property bool factsOpen: false
    // Things the answer touches: [{glyph, title, text}].
    property var rows: []
    // The caption of a field that must say match before the main action works.
    property string field: ""
    property string match: ""
    property var actions: []
    property bool escapeCloses: false
    property real progress: -1
    // The answer being carried out, and after a second one line on what is happening.
    property string working: ""
    property string doing: ""
    property bool late: false
    readonly property string typed: entry.text
    readonly property bool unlocked: !match || typed === match
    readonly property real s: Theme.scale
    readonly property int pad: Theme.hold(20)
    signal answered(string id, string value)
    signal closed()
    property real availableHeight: Screen.height - 92
    property real availableWidth: Screen.width - 64
    width: Math.min(Theme.popupWidth, availableWidth)
    readonly property int requestedHeight: column.implicitHeight + pad + buttons.height + 34
    implicitHeight: Math.min(availableHeight, requestedHeight)
    radius: 14
    color: Theme.surfaceMenu
    Accessible.role: Accessible.Dialog
    Accessible.name: title
    Accessible.description: text
    function answer(id) {
        const chosen = actions.find(a => a.id === id)
        if (!chosen || working) return
        if (chosen.kind === "main" && !unlocked) return
        if (chosen.verb) {
            working = id
            late = false
            clock.restart()
        }
        answered(id, typed)
        if (!chosen.verb) closed()
    }
    // What to ask, as one object with the names of the properties above.
    function set(spec) {
        for (const key of ["glyph", "tone", "title", "text", "factsTitle", "facts", "factsOpen", "rows", "field",
                           "match", "actions", "doing", "progress", "escapeCloses"])
            if (spec[key] !== undefined) root[key] = spec[key]
    }
    function finish() {
        working = ""
        closed()
    }
    // It did not work: the same window says what went wrong, with a way on.
    function fail(what) {
        working = ""
        glyph = "warning"
        tone = "warn"
        title = what.title || "That did not work"
        text = what.text || ""
        facts = []
        rows = []
        field = match = ""
        actions = what.actions || [{id: "close", title: "Close"}]
    }
    // Asked again while open: come forward, and show where to answer.
    function forward() {
        if (entry.visible) entry.forceActiveFocus()
        else root.forceActiveFocus()
    }
    Component.onCompleted: Qt.callLater(forward)
    Timer { id: clock; interval: 1000; onTriggered: root.late = true }
    readonly property string main: (actions.find(a => a.kind === "main") || {}).id || ""
    readonly property string cautious: actions.length ? actions[0].id : ""
    Keys.onReturnPressed: answer(main)
    Keys.onEnterPressed: answer(main)
    Keys.onEscapePressed: if (escapeCloses && !working) closed(); else answer(cautious)
    // A small shadow under the card, as the menus have.
    Rectangle {
        z: -1
        x: -1
        y: 4
        width: parent.width + 2
        height: parent.height
        radius: 15
        color: Qt.alpha("black", .16)
    }
    Flickable {
        id: body
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        height: Math.max(0, buttons.y - y - 16)
        contentHeight: column.implicitHeight
        clip: contentHeight > height
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: ScrollBar {}
    }
    ColumnLayout {
        id: column
        parent: body.contentItem
        width: body.width
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.hold(12)
            Rectangle {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: Math.round(32 * root.s)
                Layout.preferredHeight: Math.round(32 * root.s)
                radius: Theme.hold(9)
                color: Theme.surfaceHover
                Icon {
                    anchors.centerIn: parent
                    name: root.glyph
                    edge: Theme.grow(18, 20)
                    tint: root.tone === "stop" ? Theme.stateStop : root.tone === "warn" ? Theme.stateWarn : Theme.textSecondary
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                // The title's line is 20 high, the sentence starts 24 below its top.
                spacing: Theme.hold(4)
                Text {
                    Layout.fillWidth: true
                    text: root.title
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.family: Theme.family
                    font.pixelSize: Theme.section
                    font.weight: Font.DemiBold
                    color: Theme.textPrimary
                }
                Text {
                    Layout.fillWidth: true
                    visible: text.length > 0
                    text: root.working && root.late && root.doing ? root.doing : root.text
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.family: Theme.family
                    font.pixelSize: Theme.label
                    color: Theme.textSecondary
                }
            }
        }
        // More to read: closed at first, it opens downwards and the answers move with it.
        Button {
            Layout.topMargin: Theme.hold(8)
            Layout.leftMargin: -6
            visible: root.facts.length > 0 && !root.working
            kind: "link"
            text: root.factsTitle
            Accessible.description: root.factsOpen ? "Open" : "Closed"
            onClicked: root.factsOpen = !root.factsOpen
            Icon {
                x: parent.width
                anchors.verticalCenter: parent.verticalCenter
                // Down while open, as R27.5; to the right while closed.
                name: root.factsOpen ? "caret-down" : "caret-right"
                edge: Theme.grow(12, 20)
                tint: Theme.accentBase
            }
        }
        Column {
            Layout.fillWidth: true
            visible: root.factsOpen && root.facts.length > 0 && !root.working
            Repeater {
                model: root.facts
                Text {
                    required property string modelData
                    width: parent.width
                    text: modelData
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                    font.family: Theme.family
                    font.pixelSize: Theme.label
                    color: Theme.textSecondary
                }
            }
        }
        Repeater {
            model: root.rows
            Rectangle {
                id: line
                required property var modelData
                required property int index
                Layout.fillWidth: true
                Layout.topMargin: Theme.hold(index === 0 ? 14 : 6)
                Layout.preferredHeight: Math.round(40 * root.s)
                radius: 8
                color: Theme.surfaceHover
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Theme.hold(10)
                    anchors.rightMargin: Theme.hold(10)
                    spacing: Theme.hold(12)
                    Icon {
                        name: line.modelData.glyph || ""
                        edge: Theme.grow(16, 20)
                        tint: Theme.textSecondary
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Text {
                            Layout.fillWidth: true
                            text: line.modelData.title
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            font.family: Theme.family
                            font.pixelSize: Theme.label
                            font.weight: Font.Medium
                            color: Theme.textPrimary
                        }
                        Text {
                            Layout.fillWidth: true
                            visible: text.length > 0
                            text: line.modelData.text || ""
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            font.family: Theme.family
                            font.pixelSize: Theme.caption
                            color: Theme.textSecondary
                        }
                    }
                }
            }
        }
        Text {
            Layout.topMargin: Theme.hold(14)
            visible: root.field.length > 0
            text: root.field
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.caption
            color: Theme.textTertiary
        }
        Field {
            id: entry
            onActiveFocusChanged: if (activeFocus) Qt.callLater(() => {
                if (entry && entry.activeFocus && body.contentHeight > body.height)
                    body.contentY = Math.max(0, entry.y + entry.height - body.height)
            })
            Layout.topMargin: Theme.hold(6)
            Layout.fillWidth: true
            visible: root.field.length > 0
            enabled: !root.working
            background: Rectangle {
                radius: 6
                color: Theme.surfaceHover
            }
            Accessible.name: root.field
            // The rest of the name, faint, after what is typed so far (R27.1).
            Text {
                x: entry.leftPadding + entry.contentWidth + 4
                anchors.verticalCenter: parent.verticalCenter
                visible: root.match.length > 0 && entry.text.length > 0 && entry.text !== root.match &&
                         root.match.startsWith(entry.text)
                text: root.match.slice(entry.text.length)
                textFormat: Text.PlainText
                font: entry.font
                color: Theme.textTertiary
            }
            Keys.onReturnPressed: root.answer(root.main)
            Keys.onEnterPressed: root.answer(root.main)
            Keys.onEscapePressed: root.answer(root.cautious)
        }
        Rectangle {
            visible: root.progress >= 0
            Layout.fillWidth: true
            Layout.topMargin: Theme.hold(14)
            Layout.preferredHeight: Math.round(4 * root.s)
            radius: height / 2
            color: Theme.lineStrong
            Rectangle {
                width: parent.width * Math.max(0, Math.min(1, root.progress))
                height: parent.height
                radius: parent.radius
                color: Theme.accentBase
            }
        }
    }
    // Keep the answers reachable while the question scrolls.
    Item {
        id: buttons
        objectName: "questionActions"
        x: root.pad
        y: root.height - height - 18
        width: body.width
        height: right.implicitHeight + (stacked ? left.implicitHeight + 6 : 0)
        readonly property bool stacked: left.width > 0 && left.width + right.width + 6 > width
        Row {
            id: left
            spacing: 6
            Repeater {
                model: root.actions.filter(a => a.apart).slice(0, 1)
                delegate: answer
            }
        }
        Flow {
            id: right
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            // Flow's implicit width reflects wrapping. Measure the unwrapped row independently.
            readonly property real naturalWidth: children.reduce((total, item) =>
                item.implicitWidth ? total + (total ? spacing : 0) + item.implicitWidth : total, 0)
            width: Math.min(naturalWidth, buttons.width)
            spacing: 6
            Repeater {
                model: root.actions.filter(a => !a.apart).slice(0, 3 - Math.min(1, root.actions.filter(a => a.apart).length))
                delegate: answer
            }
        }
    }
    Component {
        id: answer
        Button {
            required property var modelData
            readonly property bool isPrimary: modelData.kind === "main"
            kind: modelData.kind === "main" ? "primary" : modelData.kind === "stop" ? "stop" : "quiet"
            surface: enabled ? Theme.surfaceHover : Theme.surfaceRaised
            text: modelData.title
            verb: modelData.verb || ""
            working: root.working === modelData.id
            // The answer being carried out keeps its colour and says its verb; the others wait.
            enabled: root.working ? working : !isPrimary || root.unlocked
            onClicked: root.answer(modelData.id)
        }
    }
}
