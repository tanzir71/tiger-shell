pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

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
    readonly property int pad: Math.round(20 * s)
    signal answered(string id, string value)
    signal closed()
    width: Math.round(372 + (s - 1) * 312)
    implicitHeight: column.implicitHeight + pad + Math.round(18 * s)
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
    ColumnLayout {
        id: column
        x: root.pad
        y: root.pad
        width: root.width - 2 * root.pad
        spacing: 0
        RowLayout {
            Layout.fillWidth: true
            spacing: Math.round(12 * root.s)
            Rectangle {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: Math.round(32 * root.s)
                Layout.preferredHeight: Math.round(32 * root.s)
                radius: Math.round(9 * root.s)
                color: Theme.surfaceHover
                Icon {
                    anchors.centerIn: parent
                    name: root.glyph
                    edge: Math.round(18 * root.s)
                    tint: root.tone === "stop" ? Theme.stateStop : root.tone === "warn" ? Theme.stateWarn : Theme.textSecondary
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                // The title's line is 20 high, the sentence starts 24 below its top.
                spacing: Math.round(4 * root.s)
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
            Layout.topMargin: Math.round(8 * root.s)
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
                edge: Math.round(12 * root.s)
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
                Layout.topMargin: Math.round((index === 0 ? 14 : 6) * root.s)
                Layout.preferredHeight: Math.round(40 * root.s)
                radius: 8
                color: Theme.surfaceHover
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: Math.round(10 * root.s)
                    anchors.rightMargin: Math.round(10 * root.s)
                    spacing: Math.round(12 * root.s)
                    Icon {
                        name: line.modelData.glyph || ""
                        edge: Math.round(16 * root.s)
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
            Layout.topMargin: Math.round(14 * root.s)
            visible: root.field.length > 0
            text: root.field
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.caption
            color: Theme.textTertiary
        }
        Field {
            id: entry
            Layout.topMargin: Math.round(6 * root.s)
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
            Layout.topMargin: Math.round(14 * root.s)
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
        // The actions: one apart on the left, the rest at the right in their order, the main one last.
        Item {
            id: buttons
            Layout.topMargin: Math.round(16 * root.s)
            Layout.fillWidth: true
            Layout.preferredHeight: right.implicitHeight
            Row {
                id: left
                spacing: 6
                Repeater {
                    model: root.actions.filter(a => a.apart).slice(0, 1)
                    delegate: answer
                }
            }
            Row {
                id: right
                anchors.right: parent.right
                spacing: 6
                Repeater {
                    model: root.actions.filter(a => !a.apart).slice(0, 3 - Math.min(1, root.actions.filter(a => a.apart).length))
                    delegate: answer
                }
            }
        }
    }
    Component {
        id: answer
        Button {
            required property var modelData
            readonly property bool isPrimary: modelData.kind === "main"
            implicitHeight: Math.round(28 * root.s)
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
