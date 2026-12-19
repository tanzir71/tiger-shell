pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: root
    required property bool active
    signal leave()
    signal practice()
    readonly property bool narrow: width < 700 * Kit.Theme.scale
    property bool detail: false
    property int position: 0
    property var path: ({title: "", line: "", steps: []})
    readonly property var step: path.steps[position]
    readonly property int known: path.steps.filter(s => s.known).length
    property string mode: "guided"
    property string message: ""
    property string errorText: ""
    property int revision: 0
    property bool busy: false
    property bool passed: false
    readonly property var modes: [
        {id: "guided", title: "Guided", help: "Read a complete example."},
        {id: "gaps", title: "With gaps", help: "Replace each blank with a word."},
        {id: "alone", title: "On your own", help: "Write a line in your own words."}
    ]

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["learn"], function(data) {
            if (!root.active || ticket !== root.revision) return
            root.errorText = data.ok === false ? data.message : ""
            if (root.errorText) return
            root.path = data
            const next = data.steps.findIndex(s => !s.known)
            root.choose(Math.max(0, next), false)
        })
    }
    function back() {
        if (narrow && detail) detail = false
        else leave()
    }
    function choose(index, open) {
        if (busy || !path.steps[index]) return
        position = index
        detail = open
        steps.currentIndex = index
        steps.positionViewAtIndex(index, ListView.Contain)
        setMode(step.times_alone ? "alone" : "guided")
        lesson.contentY = 0
    }
    function setMode(id) {
        if (busy) return
        mode = id
        passed = false
        message = ""
        answer.text = mode === "gaps" ? step.gaps : ""
        if (mode !== "guided" && (!narrow || detail)) {
            answer.forceActiveFocus()
            selectBlank()
        }
    }
    function selectBlank() {
        const at = answer.text.indexOf("____")
        if (mode === "gaps" && at >= 0) answer.select(at, at + 4)
    }
    function check() {
        if (!step || busy || mode === "guided" || !answer.text.trim() || passed) return
        const ticket = ++revision
        busy = true
        Kit.Theme.act("learn", "check", {id: step.id, mode: mode, line: answer.text}, function(data) {
            root.busy = false
            if (!root.active || ticket !== root.revision) return
            root.message = data.message
            root.passed = !!data.correct
            if (data.path) root.path = data.path
            if (!root.passed) {
                answer.forceActiveFocus()
                root.selectBlank()
            }
            Qt.callLater(function() {
                lesson.contentY = Math.max(0, lesson.contentHeight - lesson.height)
            })
        })
    }
    onActiveChanged: {
        if (active) refresh()
        else {
            ++revision
            answer.clear()
            detail = false
        }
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
    RowLayout {
        anchors.fill: parent
        spacing: 0
        ColumnLayout {
            visible: !root.narrow || !root.detail
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.margins: root.narrow ? 14 : 24
            spacing: 12
            Flow {
                Layout.fillWidth: true
                Layout.preferredHeight: implicitHeight
                spacing: 6
                Kit.Button { glyph: "arrow-left"; text: "Learn"; onClicked: root.leave() }
                Kit.Button { glyph: "flask"; text: "Practice sites"; onClicked: root.practice() }
            }
            Words {
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                text: root.path.title || "Web apps"
            }
            Words { text: root.errorText || root.path.line; color: Kit.Theme.textSecondary }
            Kit.Button { visible: !!root.errorText; text: "Try again"; onClicked: root.refresh() }
            ListView {
                id: steps
                Layout.fillHeight: true
                Layout.fillWidth: true
                Layout.minimumHeight: 0
                clip: true
                spacing: 3
                model: root.path.steps
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar {}
                Keys.onReturnPressed: root.choose(currentIndex, true)
                Keys.onEnterPressed: root.choose(currentIndex, true)
                delegate: Kit.Row {
                    required property var modelData
                    required property int index
                    width: steps.width
                    height: Kit.Theme.listHeight + 6
                    enabled: !root.busy
                    text: (modelData.known ? "" : String(index + 1) + ". ") + modelData.title
                    glyph: modelData.known ? "check" : ""
                    selected: index === root.position
                    detail: modelData.tool
                    hint: modelData.known ? "Known" : Math.min(2, modelData.times_alone) + "/2"
                    Accessible.description: detail + " · " + hint
                    C.ToolTip.visible: hovered || visualFocus
                    C.ToolTip.text: modelData.title
                    onActiveFocusChanged: if (activeFocus) steps.positionViewAtIndex(index, ListView.Contain)
                    onClicked: root.choose(index, true)
                }
            }
            Small { text: root.known + " of 8 known. Finish a step twice on your own to mark it known." }
        }
        Rectangle {
            visible: !!root.step && (!root.narrow || root.detail)
            Layout.fillHeight: true
            Layout.preferredWidth: root.narrow ? root.width : Math.min(root.width * .51, 405 * Kit.Theme.scale)
            color: Kit.Theme.surfaceSidebar
            Flickable {
                id: lesson
                anchors.fill: parent
                contentWidth: width
                contentHeight: body.implicitHeight + 40
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar {}
                ColumnLayout {
                    id: body
                    x: 20
                    y: 20
                    width: lesson.width - 40
                    spacing: 12
                    Kit.Button {
                        visible: root.narrow
                        glyph: "arrow-left"
                        text: "All steps"
                        onClicked: root.back()
                    }
                    Small { text: "Step " + (root.position + 1) + " · " + (root.step?.tool || "") }
                    Words { text: root.step?.title || ""; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                    Words { text: root.step?.goal || "" }
                    Small { text: root.step?.where || ""; font.family: Kit.Theme.mono }
                    Kit.Button { visible: root.narrow; glyph: "flask"; text: "Practice sites"; onClicked: root.practice() }
                    Repeater {
                        model: root.modes
                        delegate: Kit.Row {
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: Kit.Theme.listHeight + 6
                            surface: Kit.Theme.surfaceRaised
                            enabled: !root.busy
                            text: modelData.title
                            detail: modelData.help
                            selected: modelData.id === root.mode
                            glyph: selected ? "check" : ""
                            onClicked: root.setMode(modelData.id)
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        visible: root.mode !== "alone"
                        color: Kit.Theme.surfaceTerminal
                        radius: 6
                        implicitHeight: example.implicitHeight + 24
                        Words {
                            id: example
                            x: 12
                            y: 12
                            width: parent.width - 24
                            text: root.mode === "guided" ? root.step?.guided || "" : root.step?.gaps || ""
                            font.family: Kit.Theme.mono
                            font.pixelSize: Kit.Theme.label
                            color: Kit.Theme.codeCommand
                        }
                    }
                    Small { visible: root.mode !== "alone"; text: root.step?.next_hint || "" }
                    Kit.Field {
                        id: answer
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        placeholderText: "Your line"
                        visible: root.mode !== "guided"
                        readOnly: root.busy || root.passed
                        maximumLength: 600
                        onAccepted: root.check()
                        onTextEdited: root.message = ""
                        onActiveFocusChanged: if (activeFocus && visible)
                            lesson.contentY = Math.max(0, lesson.contentHeight - lesson.height)
                    }
                    Small {
                        text: root.message || "Toolbox checks words only. Your line stays out of Terminal."
                        color: root.passed ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                    }
                    Flow {
                        Layout.fillWidth: true
                        Layout.preferredHeight: implicitHeight
                        spacing: 6
                        Kit.Button {
                            text: root.mode === "guided" ? "Try with gaps" : root.passed ?
                                  (root.mode === "gaps" ? "Try on your own" : "Try again") : "Check my line"
                            enabled: !root.busy && (root.mode === "guided" || !!answer.text.trim())
                            kind: "primary"
                            onClicked: {
                                if (root.mode === "guided") root.setMode("gaps")
                                else if (root.passed) root.setMode("alone")
                                else root.check()
                            }
                        }
                        Kit.Button {
                            visible: root.mode === "gaps" && !root.passed && answer.text.includes("____")
                            text: "Next gap"
                            onClicked: { answer.forceActiveFocus(); root.selectBlank() }
                        }
                        Kit.Button {
                            enabled: !root.busy
                            text: root.position === root.path.steps.length - 1 ? "Back to Learn" : "Next step"
                            onClicked: {
                                if (root.position + 1 < root.path.steps.length) root.choose(root.position + 1, true)
                                else root.leave()
                            }
                        }
                    }
                }
            }
        }
    }
}
