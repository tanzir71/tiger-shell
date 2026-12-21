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
    signal network()
    readonly property bool narrow: width < Kit.Theme.grow(700)
    property bool detail: false
    property int position: 0
    property var path: ({title: "", line: "", steps: []})
    readonly property var step: path.steps[position]
    readonly property int known: path.steps.filter(s => s.known).length
    readonly property bool complete: path.steps.length > 0 && known === path.steps.length
    readonly property bool finished: complete && !reviewing
    property bool reviewing: false
    property bool opening: false
    property string siteMessage: ""
    property string mode: "guided"
    property string message: ""
    property string errorText: ""
    property int revision: 0
    property bool busy: false
    property bool passed: false
    property bool changedFile: false
    readonly property var modes: [
        {id: "guided", title: "Show me", help: "Read a complete example."},
        {id: "gaps", title: "With gaps", help: "Replace each blank with a word."},
        {id: "alone", title: "On your own", help: step?.file ? "Write the command yourself." : "Write a line in your own words."}
    ]

    function refresh() {
        const ticket = ++revision
        reviewing = false
        summary.contentY = 0
        Kit.Theme.call("State", ["learn"], function(data) {
            if (!root.active || ticket !== root.revision) return
            root.errorText = data.ok === false ? data.message : ""
            if (root.errorText) {
                root.path = {title: "", line: "", steps: []}
                return
            }
            root.path = data
            const next = data.steps.findIndex(s => !s.known)
            root.choose(Math.max(0, next), false)
        })
    }
    function back() {
        if (finished) leave()
        else if (narrow && detail) detail = false
        else if (complete && reviewing) reviewing = false
        else leave()
    }
    function reviewPath() {
        reviewing = true
        errorText = ""
        choose(0, false)
        setMode("guided")
        steps.forceActiveFocus()
    }
    function openSite() {
        if (opening || !step) return
        const selected = step.id
        opening = true
        siteMessage = ""
        Kit.Theme.act("practice", "start", {site: "dvwa"}, data => {
            root.opening = false
            if (root.active && selected === root.step?.id) root.siteMessage = data.message
        })
    }
    function choose(index, open) {
        if (busy || !path.steps[index]) return
        position = index
        siteMessage = ""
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
        changedFile = false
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
    function put() {
        if (busy || !passed || !step?.file) return
        const ticket = ++revision
        const restore = changedFile
        busy = true
        Kit.Theme.act("learn", restore ? "restore" : "put", {id: step.id, line: answer.text}, data => {
            root.busy = false
            if (ticket !== root.revision || !root.active) return
            root.changedFile = data.changed === true
            root.message = data.ok && !restore ? "In Terminal. You press Enter." : data.message
        })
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
        visible: root.finished
        spacing: 0
        Flickable {
            id: summary
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            clip: true
            contentWidth: width
            contentHeight: finishBody.implicitHeight + 48
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: finishBody
                x: 24; y: 24
                width: summary.width - 48
                spacing: 12
                Kit.Button { visible: root.narrow; glyph: "arrow-left"; text: "Learn"; onClicked: root.leave() }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    Words { text: root.path.title; font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold }
                    Small { text: "All " + root.known + " steps done, twice each."; color: Kit.Theme.stateOk }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    color: Kit.Theme.accentSoft
                    radius: 12
                    implicitHeight: finishedCard.implicitHeight + 32
                    GridLayout {
                        id: finishedCard
                        x: 16; y: 16
                        width: parent.width - 32
                        columns: width > Kit.Theme.grow(550) ? 2 : 1
                        columnSpacing: 18
                        rowSpacing: 10
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 4
                            Words { text: "You finished this path"; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                            Small { text: "Open Slate to review your notes or write up what you found." }
                        }
                        Flow {
                            Layout.preferredWidth: finishedCard.columns === 2 ? buttons.implicitWidth : finishedCard.width
                            Layout.preferredHeight: implicitHeight
                            id: buttons
                            spacing: 10
                            Kit.Button {
                                text: "Open my notes"
                                onClicked: Kit.Theme.call("Open", ["app:io.github.tanzir71.tigershell.slate", "open"], data => {
                                    if (!data.ok) root.errorText = data.message
                                })
                            }
                            Kit.Button { text: "Next: your network"; kind: "primary"; onClicked: root.network() }
                        }
                    }
                }
                Small { visible: !!root.errorText; text: root.errorText; color: Kit.Theme.stateWarn }
                Small { Layout.topMargin: 4; text: "What you can do now"; color: Kit.Theme.textTertiary }
                Repeater {
                    model: ["Read a browser request and its response", "Compare a menu with the saved site map",
                            "Review form changes, errors and labels", "Write a report someone can act on"]
                    delegate: RowLayout {
                        required property string modelData
                        Layout.fillWidth: true
                        spacing: 8
                        Kit.Icon { name: "check"; tint: Kit.Theme.stateOk }
                        Words { text: parent.modelData }
                    }
                }
                Kit.Button { visible: root.narrow; kind: "link"; text: "Go through again"; onClicked: root.reviewPath() }
            }
        }
        Rectangle {
            visible: !root.narrow
            Layout.fillHeight: true
            Layout.preferredWidth: Kit.Theme.grow(252)
            color: Kit.Theme.surfaceSidebar
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 6
                Words { text: "Keep it fresh"; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                Small { text: "Try a step on your own again in two weeks. Your progress stays here." }
                Item { Layout.fillHeight: true }
                Kit.Button { text: "Go through again"; kind: "link"; onClicked: root.reviewPath() }
            }
        }
    }
    RowLayout {
        anchors.fill: parent
        visible: !root.finished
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
                visible: root.narrow || root.reviewing
                Kit.Button { glyph: "arrow-left"; text: root.reviewing ? "Summary" : "Learn"; onClicked: root.back() }
                Kit.Button { glyph: "flask"; text: "Practice sites"; onClicked: root.practice() }
            }
            Words {
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                text: root.path.title || "Web apps"
            }
            Small { text: root.errorText || root.path.steps.length + " steps. Do a step twice without help and it counts as known." }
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
                C.ScrollBar.vertical: Kit.ScrollBar {}
                Keys.onReturnPressed: root.choose(currentIndex, true)
                Keys.onEnterPressed: root.choose(currentIndex, true)
                delegate: Kit.Row {
                    required property var modelData
                    required property int index
                    width: steps.width
                    height: Kit.Theme.grow(42)
                    enabled: !root.busy
                    text: String(index + 1) + "     " + modelData.title
                    glyph: modelData.known ? "check" : ""
                    selected: index === root.position
                    hint: modelData.tool + (modelData.known ? "   Known" : modelData.times_alone ? "   1 more" : "")
                    Accessible.description: hint
                    corner: 10
                    Kit.Tip { text: modelData.title; visible: parent.hovered || parent.visualFocus }
                    onActiveFocusChanged: if (activeFocus) steps.positionViewAtIndex(index, ListView.Contain)
                    onClicked: root.choose(index, true)
                }
            }
            Small { text: root.path.line }
        }
        Rectangle {
            visible: !!root.step && (!root.narrow || root.detail)
            Layout.fillHeight: true
            Layout.preferredWidth: root.narrow ? root.width : Math.min(root.width * .48, Kit.Theme.grow(316))
            color: Kit.Theme.surfaceSidebar
            Flickable {
                id: lesson
                anchors.fill: parent
                contentWidth: width
                contentHeight: body.implicitHeight + 40
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: Kit.ScrollBar {}
                ColumnLayout {
                    id: body
                    x: 20
                    y: 20
                    width: lesson.width - 40
                    spacing: 8
                    Kit.Button {
                        visible: root.narrow
                        glyph: "arrow-left"
                        text: "All steps"
                        onClicked: root.back()
                    }
                    Small { text: "Step " + (root.position + 1) + ", with " + (root.step?.tool || "") }
                    Words { text: root.step?.title || ""; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                    Words { text: root.step?.goal || "" }
                    Kit.Button {
                        text: "Open the site"
                        glyph: "arrow-up-right"
                        kind: "link"
                        working: root.opening
                        enabled: !root.opening
                        verb: "Opening…"
                        onClicked: root.openSite()
                    }
                    Small { visible: !!root.siteMessage; text: root.siteMessage }
                    Small { text: "How much help"; font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textTertiary }
                    Repeater {
                        model: root.modes
                        delegate: Kit.Row {
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: Kit.Theme.listHeight + 4
                            surface: Kit.Theme.surfaceRaised
                            enabled: !root.busy
                            text: modelData.title
                            detail: modelData.help
                            selected: modelData.id === root.mode
                            glyph: selected ? "check" : ""
                            onClicked: root.setMode(modelData.id)
                        }
                    }
                    Small { text: root.mode === "guided" ? "Example" : "Your line"; font.pixelSize: Kit.Theme.caption }
                    Rectangle {
                        Layout.fillWidth: true
                        visible: root.mode === "guided"
                        color: Kit.Theme.surfaceTerminal
                        radius: 6
                        implicitHeight: example.implicitHeight + 24
                        Words {
                            id: example
                            x: 12
                            y: 12
                            width: parent.width - 24
                            text: root.step?.guided || ""
                            font.family: Kit.Theme.mono
                            font.pixelSize: Kit.Theme.label
                            color: Kit.Theme.codeCommand
                        }
                    }
                    Small { visible: root.mode === "guided"; text: root.step?.next_hint || "" }
                    Kit.Field {
                        id: answer
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        placeholderText: "Your line"
                        font.family: Kit.Theme.mono
                        font.pixelSize: Kit.Theme.label
                        visible: root.mode !== "guided"
                        readOnly: root.busy || root.passed
                        maximumLength: 600
                        onAccepted: root.check()
                        onTextEdited: root.message = ""
                        onActiveFocusChanged: if (activeFocus && visible)
                            lesson.contentY = Math.max(0, lesson.contentHeight - lesson.height)
                    }
                    Small {
                        text: root.message || (root.step?.file ? "Check the command first. Put in Terminal uses the supplied file." : "Toolbox checks words only. Your line stays out of Terminal.")
                        color: root.passed ? Kit.Theme.stateOk : root.message ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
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
                            visible: !!root.step?.file && root.mode !== "guided"
                            enabled: root.passed && !root.busy
                            text: root.changedFile ? "Put back the original" : "Put in Terminal"
                            onClicked: root.put()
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
