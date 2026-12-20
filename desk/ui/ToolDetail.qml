pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Rectangle {
    id: root
    required property var tool
    required property var lookup
    required property bool compact
    required property bool learning
    property bool busy: false
    property string message: ""
    property string answer: ""
    property var options: []
    signal study()
    signal back()
    signal visit(string toolId)
    signal answered(string toolId)
    color: Kit.Theme.surfaceSidebar
    function focusContent() {
        if (!visible) return
        if (learning && quiz.count) quiz.itemAt(0)?.forceActiveFocus(Qt.TabFocusReason)
        else studyButton.forceActiveFocus(Qt.TabFocusReason)
    }
    function reset() {
        scroll.contentY = 0
        message = answer = ""
        const other = lookup?.[tool?.instead[0]?.id]
        options = other && learning ? (Math.random() < 0.5 ? [tool, other] : [other, tool]) : []
    }
    function put(line) {
        if (busy || !line) return
        const id = tool.id
        busy = true
        message = "Opening Terminal…"
        Kit.Theme.call("Put", [line], function(data) {
            root.busy = false
            if (root.tool?.id === id) {
                root.message = data.ok ? "Ready in Terminal. You press Enter." : data.message
                Qt.callLater(() => scroll.reveal(receipt))
            }
        })
    }
    onToolChanged: reset()
    onLearningChanged: reset()
    component Words: Text {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        wrapMode: Text.Wrap
        color: Kit.Theme.textPrimary
    }
    component Hint: Words {
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
    }
    component Action: Kit.Button {
        Layout.maximumWidth: content.width
        onActiveFocusChanged: if (activeFocus) scroll.reveal(this)
    }
    Flickable {
        id: scroll
        anchors.fill: parent
        anchors.margins: 18
        clip: true
        contentWidth: width
        contentHeight: content.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        function reveal(item) {
            const top = item.mapToItem(content, 0, 0).y
            if (top < contentY) contentY = Math.max(0, top - 6)
            else if (top + item.height > contentY + height)
                contentY = Math.max(0, Math.min(contentHeight - height, top + item.height - height + 6))
        }
        ColumnLayout {
            id: content
            width: scroll.width
            spacing: 10
            Action {
                visible: root.compact
                text: "Back to results"
                glyph: "arrow-left"
                onClicked: root.back()
            }
            Words {
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                text: root.tool?.name || ""
            }
            Hint {
                text: (root.tool?.difficulty || "") + (root.tool?.installed === false ? " · Missing from this system"
                    : root.tool?.installed === true ? " · Installed" : " · Installation unknown")
            }
            Words { text: root.tool?.does || "" }
            Hint { visible: !!text; text: root.tool?.limit || "" }
            Action {
                id: studyButton
                text: root.learning ? "Close question" : "Learn it"
                glyph: "book-open"
                kind: "primary"
                onClicked: {
                    root.study()
                    if (root.learning) Qt.callLater(root.focusContent)
                }
            }
            Words {
                visible: root.learning
                font.weight: Font.DemiBold
                text: "Which description fits " + (root.tool?.instead[0]?.name || "") + "?"
            }
            Repeater {
                id: quiz
                model: root.options
                delegate: C.AbstractButton {
                    id: option
                    required property var modelData
                    Layout.fillWidth: true
                    implicitHeight: optionText.implicitHeight + 20
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    Accessible.name: modelData.does
                    onActiveFocusChanged: if (activeFocus) scroll.reveal(option)
                    Keys.onReturnPressed: click()
                    onClicked: {
                        const right = modelData.id === root.tool.instead[0].id
                        root.answer = right ? "Correct. " + root.tool.instead[0].why
                                            : "That describes " + root.tool.name + ". Try the other answer."
                        if (right) root.answered(root.tool.id)
                        Qt.callLater(scroll.reveal, feedback)
                    }
                    background: Rectangle {
                        radius: 6
                        color: option.visualFocus || option.hovered ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
                    }
                    contentItem: Words {
                        id: optionText
                        text: option.modelData.does
                        font.pixelSize: Kit.Theme.label
                    }
                    padding: 10
                }
            }
            Words { id: feedback; visible: !!text; text: root.answer }
            Words {
                visible: !!root.tool?.install
                text: "Install the package"
                font.weight: Font.DemiBold
            }
            Hint {
                visible: !!root.tool?.install
                text: "Needs an internet connection, space and administrator approval."
            }
            Kit.Command {
                visible: !!line
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                line: root.tool?.install || ""
                onActiveFocusChanged: if (activeFocus) scroll.reveal(this)
            }
            Words {
                visible: !!root.tool?.first
                text: "First command"
                font.weight: Font.DemiBold
                Layout.topMargin: 6
            }
            Kit.Command {
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                visible: !!line
                line: root.tool?.first || ""
                onActiveFocusChanged: if (activeFocus) scroll.reveal(this)
            }
            Repeater {
                model: root.tool?.parts || []
                delegate: ColumnLayout {
                    required property var modelData
                    id: part
                    Layout.fillWidth: true
                    spacing: 3
                    Words {
                        font.family: Kit.Theme.mono
                        font.pixelSize: Kit.Theme.label
                        color: Kit.Theme.accentBase
                        text: part.modelData[0]
                    }
                    Hint { text: part.modelData[1] }
                }
            }
            Action {
                visible: !!root.tool?.first
                enabled: !root.busy
                text: root.tool?.install ? "Put install line in Terminal" : "Put in Terminal"
                glyph: "terminal-window"
                onClicked: root.put(root.tool.install || root.tool.first)
            }
            Hint {
                id: receipt
                color: root.message ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                text: root.message || (root.tool?.first ? "The line stays editable until you press Enter."
                                                        : "This entry has a description and comparison only.")
            }
            Words {
                Layout.topMargin: 12
                font.weight: Font.DemiBold
                text: "After this"
            }
            Repeater {
                model: root.tool?.instead || []
                delegate: ColumnLayout {
                    id: comparison
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 5
                    Action {
                        text: comparison.modelData.name
                        glyph: "arrow-right"
                        onClicked: root.visit(comparison.modelData.id)
                    }
                    Hint { text: comparison.modelData.why }
                }
            }
        }
    }
}
