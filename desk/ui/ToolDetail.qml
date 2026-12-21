pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Dialogs
import QtQuick.Layouts
import "kit" as Kit

Rectangle {
    id: root
    required property var tool
    required property var lookup
    required property bool compact
    required property int resultCount
    required property bool learning
    required property bool offline
    required property bool temporary
    required property string manual
    required property bool known
    property bool busy: false
    property string message: ""
    property string phase: ""
    property string file: ""
    property string answer: ""
    property int attempts: 0
    property bool correct: false
    property bool comparing: false
    property bool more: false
    property var options: []
    property string lastId: ""
    property bool previouslyMissing: false
    property string milestone: ""
    property int ticket: 0
    readonly property bool localReview: !!tool?.review?.topic
    readonly property bool missing: tool?.installed === false && !localReview
    readonly property bool installing: !!tool?.install
    readonly property bool unavailable: installing && offline
    readonly property bool windowApp: !!tool?.window && !missing
    readonly property var other: lookup?.[tool?.instead[0]?.id] || null
    readonly property var alternative: tool?.instead.map(item => lookup[item.id]).find(t => t?.installed === true) || null
    readonly property bool needsFolder: localReview ?
        ["pages", "titles", "images", "pageforms", "extensions", "stack"].includes(tool.review.kind) :
        /\bFOLDER\b/.test(tool?.first || "")
    readonly property bool needsPath: !localReview && (needsFolder || /\bFILE\b/.test(tool?.first || ""))
    readonly property bool choosing: needsPath && !file && !missing
    readonly property bool ready: !unavailable && (installing || (!!tool?.first && (!needsPath || !!file)))
    readonly property bool normal: !learning && !comparing
    readonly property bool actionsAtFoot: compact || localReview || Kit.Theme.scale >= 1.5 || !normal || parts.length > 4
    readonly property bool failed: phase === "error"
    readonly property bool received: phase === "sent" || phase === "install"
    readonly property bool explaining: normal && !received && !failed && !installing && !choosing && !milestone
    readonly property var parts: tool?.parts.filter((part, i) => i !== (tool.first.startsWith("sudo ") ? 1 : 0)) || []
    readonly property string quoted: "'" + file.replace(/'/g, "'\\''") + "'"
    readonly property string line: installing ? tool.install : !tool?.first ? "" :
        localReview ? (file ? tool.first.replace(/--example$/, () => quoted) : tool.first) :
        tool.first.replace(/\b(FILE|FOLDER)\b/g, word => file ? quoted : word.toLowerCase())
    signal study()
    signal back()
    signal visit(string toolId)
    signal answered(string toolId)
    signal used(var result)

    color: compact ? Kit.Theme.surfaceWindow : Kit.Theme.surfaceSidebar
    function focusContent() {
        if (!visible) return
        if (learning && quiz.count) quiz.itemAt(0)?.forceActiveFocus(Qt.TabFocusReason)
        else if (main.visible && main.enabled) main.forceActiveFocus(Qt.TabFocusReason)
        else if (choose.visible) choose.forceActiveFocus(Qt.TabFocusReason)
        else if (studyButton.visible) studyButton.forceActiveFocus(Qt.TabFocusReason)
        else if (manualButton.visible) manualButton.forceActiveFocus(Qt.TabFocusReason)
    }
    function reset() {
        scroll.contentY = 0
        milestone = ""
        message = answer = phase = ""
        attempts = 0
        correct = more = comparing = false
        cheer.stop()
        resetTimer.stop()
        const pair = other && learning ? [tool, other] : []
        options = Math.random() < .5 ? pair : pair.reverse()
    }
    function congratulate(count) {
        milestone = "You know " + tool.name + " now. That makes " + count + "."
        cheer.restart()
    }
    Timer { id: cheer; interval: 6000; onTriggered: root.milestone = "" }
    onToolChanged: {
        const current = tool?.id || ""
        if (lastId !== current) {
            lastId = current
            ++ticket
            busy = false
            file = ""
            reset()
        } else if (previouslyMissing && tool?.installed === true) {
            reset()
            phase = "installed"
            message = "On this stick now"
            resetTimer.restart()
        }
        previouslyMissing = tool?.installed === false
    }
    onLearningChanged: reset()
    Timer {
        id: resetTimer
        interval: 6000
        onTriggered: root.message = root.phase = ""
    }
    function primary() {
        if (busy || !ready) return
        const request = ++ticket
        const install = installing
        busy = true
        milestone = ""
        cheer.stop()
        resetTimer.stop()
        function done(result) {
            if (result.ok && !install) root.used(result)
            if (request !== root.ticket) return
            root.busy = false
            scroll.contentY = 0
            if (!result.ok) {
                root.phase = "error"
                root.message = result.message
                return
            }
            // A new milestone keeps the lesson button available while the tick is visible.
            if (root.windowApp || root.milestone) {
                root.phase = root.message = ""
                return
            }
            root.phase = install ? "install" : "sent"
            root.message = install ? "In Terminal. Press Enter there to install." : "In Terminal. You press Enter."
            if (!install) resetTimer.restart()
        }
        if (windowApp) Kit.Theme.act("tools", "open", {name: tool.id}, done)
        else Kit.Theme.call("Put", [line], done)
    }
    function pick(url) {
        const value = String(url)
        if (!value.startsWith("file:///")) return
        let path
        try { path = decodeURIComponent(value.slice(7)) } catch (_) { return }
        if (/[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]/.test(path)) return
        file = path
        phase = message = ""
    }
    FileDialog { id: picker; onAccepted: root.pick(selectedFile) }
    FolderDialog { id: folder; onAccepted: root.pick(selectedFolder) }
    DropArea {
        anchors.fill: parent
        enabled: root.normal && (root.needsPath || root.localReview) && !root.needsFolder && !root.missing && !root.busy
        onEntered: drag => { drag.accepted = drag.hasUrls && drag.urls.length === 1 }
        onDropped: drop => { if (drop.urls.length === 1) root.pick(drop.urls[0]) }
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        wrapMode: Text.Wrap
        color: Kit.Theme.textPrimary
    }
    component Hint: Words { color: Kit.Theme.textSecondary }
    component Action: Kit.Button {
        Layout.maximumWidth: content.width
        onActiveFocusChanged: if (activeFocus && !(root.actionsAtFoot && parent === actions)) scroll.reveal(this)
    }
    component Level: Row {
        required property int value
        id: level
        spacing: 4
        visible: value > 0
        Repeater {
            model: 3
            delegate: Rectangle {
                required property int index
                width: 5; height: 5; radius: 3
                color: index < level.value ? Kit.Theme.accentBase : Kit.Theme.lineStrong
            }
        }
    }
    Item {
        id: foot
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: root.compact ? 0 : 20
        height: root.actionsAtFoot ? actions.implicitHeight : 0
    }
    Flickable {
        id: scroll
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: foot.top
        anchors.margins: root.compact ? 0 : 20
        anchors.bottomMargin: foot.height ? 10 : 0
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
            height: Math.max(scroll.height, implicitHeight)
            spacing: 10
            Action {
                visible: root.compact
                text: root.resultCount + (root.resultCount === 1 ? " tool" : " tools")
                Accessible.name: "Back to results"
                glyph: "arrow-left"
                onClicked: root.back()
            }
            RowLayout {
                Layout.fillWidth: true
                Words {
                    id: title
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                    maximumLineCount: 2
                    elide: Text.ElideMiddle
                    text: (root.tool?.name || "") + (root.comparing ? " or " + (root.other?.name || "") : "")
                    HoverHandler { id: hover }
                    Kit.Tip { text: title.text; visible: hover.hovered && title.truncated }
                }
                Level { value: root.comparing ? 0 : root.tool?.level || 0 }
            }
            Hint { text: root.comparing ? "They do the same job." : root.localReview ? root.tool.parts[2][1] : root.tool?.does || ""; Layout.topMargin: -6 }
            RowLayout {
                visible: !!root.milestone
                Layout.fillWidth: true
                spacing: 6
                Kit.Icon { name: "check"; tint: Kit.Theme.stateOk }
                Words { text: root.milestone; color: Kit.Theme.stateOk }
            }
            Words {
                visible: root.learning && !!root.other
                font.pixelSize: Kit.Theme.body
                font.weight: Font.DemiBold
                text: "Which one is " + (root.other?.name || "") + "?"
            }
            Repeater {
                id: quiz
                model: root.options
                delegate: C.AbstractButton {
                    id: option
                    required property var modelData
                    readonly property bool isAnswer: modelData.id === root.other?.id
                    readonly property bool marked: (root.correct || root.attempts >= 2) ? isAnswer : root.attempts > 0 && !isAnswer
                    Layout.fillWidth: true
                    implicitHeight: optionText.implicitHeight + 20
                    focusPolicy: Qt.StrongFocus
                    hoverEnabled: true
                    Accessible.name: modelData.does
                    onActiveFocusChanged: if (activeFocus) scroll.reveal(option)
                    Keys.onReturnPressed: click()
                    onClicked: {
                        if (root.correct || root.attempts >= 2) return
                        if (isAnswer) {
                            root.correct = true
                            root.answer = "Right. " + root.tool.instead[0].why
                            root.answered(root.tool.id)
                        } else {
                            ++root.attempts
                            root.answer = root.attempts < 2 ? "That is " + modelData.name + ". Try the other one." :
                                "The highlighted answer describes " + root.other.name + ". Try it again later."
                        }
                        Qt.callLater(scroll.reveal, feedback)
                    }
                    background: Rectangle {
                        radius: 6
                        color: option.marked ? Qt.alpha(option.isAnswer ? Kit.Theme.stateOk : Kit.Theme.stateStop, .14) :
                            option.visualFocus || option.hovered ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
                    }
                    contentItem: Words { id: optionText; text: option.modelData.does }
                    rightPadding: marked ? 34 : 10
                    Kit.Icon {
                        visible: option.marked
                        anchors.right: parent.right
                        anchors.rightMargin: 10
                        anchors.verticalCenter: parent.verticalCenter
                        name: option.isAnswer ? "check" : "x"
                        tint: option.isAnswer ? Kit.Theme.stateOk : Kit.Theme.stateStop
                    }
                    padding: 10
                }
            }
            Words {
                id: feedback
                visible: !!text
                text: root.answer
                color: root.correct ? Kit.Theme.stateOk : Kit.Theme.textSecondary
            }
            Repeater {
                model: root.comparing && root.other ? [root.tool, root.other] : []
                delegate: Rectangle {
                    id: comparison
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true
                    implicitHeight: card.implicitHeight + 24
                    color: Kit.Theme.surfaceRaised
                    radius: 10
                    ColumnLayout {
                        id: card
                        width: parent.width - 24
                        anchors.centerIn: parent
                        spacing: 7
                        RowLayout {
                            Words { text: comparison.modelData.name; font.weight: Font.Medium }
                            Level { value: comparison.modelData.level }
                        }
                        Hint {
                            text: (comparison.index ? root.tool : root.other)?.instead.find(
                                o => o.id === comparison.modelData.id)?.why || comparison.modelData.does
                        }
                        Action {
                            text: "Use " + comparison.modelData.name
                            surface: Kit.Theme.surfaceHover
                            onClicked: { root.comparing = false; root.visit(comparison.modelData.id) }
                        }
                    }
                }
            }
            RowLayout {
                visible: root.normal && root.installing && !root.received
                Layout.fillWidth: true
                Kit.Icon { name: root.temporary ? "eye-slash" : "info"; tint: Kit.Theme.stateWarn }
                Hint {
                    color: Kit.Theme.stateWarn
                    text: root.offline ? "Not on this stick, and there is no internet." :
                          root.temporary ? "You started in Leave no trace. It will be gone when you shut down." : "Not on this stick"
                }
            }
            Hint {
                visible: root.normal && root.localReview && !root.received && !root.failed
                text: root.file ? "Tiger Shell reads only your selection. Use files you may review." :
                      "Tiger Shell uses sample data. No connection or installation needed."
            }
            Hint {
                visible: root.normal && !root.tool?.first
                text: root.tool?.parent ? "You don’t start this one yourself. " + root.lookup[root.tool.parent].name + " uses it." :
                      "No example line yet. Read the manual to learn more."
            }
            Words {
                visible: root.normal && root.phase === "installed"
                text: root.message
                color: Kit.Theme.stateOk
            }
            Kit.Command {
                visible: root.normal && !!line && !root.windowApp && !root.unavailable && root.phase !== "install"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                line: root.line
                enabled: root.ready
                onActiveFocusChanged: if (activeFocus) scroll.reveal(this)
            }
            Words {
                visible: root.normal && !!root.message && root.phase !== "installed"
                text: root.message
                color: root.failed ? Kit.Theme.stateWarn : Kit.Theme.stateOk
            }
            Hint {
                visible: root.normal && root.phase === "install"
                text: "This page changes when it is ready."
            }
            Hint {
                visible: root.normal && root.installing && !root.unavailable && !root.received && !root.failed
                text: "Needs internet and administrator approval."
            }
            Rectangle {
                visible: root.normal && (root.needsPath || root.localReview) && !root.missing && !root.received && !root.failed
                enabled: !root.busy
                Layout.fillWidth: true
                implicitHeight: selection.implicitHeight + 16
                radius: 10
                color: Kit.Theme.surfaceRaised
                RowLayout {
                    id: selection
                    width: parent.width - 24
                    anchors.centerIn: parent
                    Hint {
                        text: root.file ? root.file.split("/").pop() : root.localReview ? "Example" :
                              root.needsFolder ? "Which folder?" : "Which file?"
                        Kit.Tip { text: root.file; visible: !!root.file && pathHover.hovered }
                        HoverHandler { id: pathHover }
                        wrapMode: Text.NoWrap
                        elide: Text.ElideMiddle
                    }
                    Action {
                        id: choose
                        surface: Kit.Theme.surfaceHover
                        text: root.needsFolder ? "Choose a folder" : "Choose a file"
                        onClicked: root.needsFolder ? folder.open() : picker.open()
                    }
                }
            }
            Action {
                visible: root.localReview && !!root.file && root.explaining
                enabled: !root.busy
                kind: "link"
                text: "Use the example again"
                onClicked: { root.file = ""; root.message = root.phase = "" }
            }
            Repeater {
                model: root.explaining ? root.parts.slice(0, root.more ? root.parts.length : 4) : []
                delegate: RowLayout {
                    id: part
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 9
                    Words {
                        Layout.fillWidth: false
                        Layout.preferredWidth: Math.min(content.width * .43, Math.max(40, implicitWidth))
                        font.family: Kit.Theme.mono
                        text: part.modelData[0] === "--example" && root.file ? "Path" : part.modelData[0]
                        color: text.startsWith("-") ? Kit.Theme.codeFlag : Kit.Theme.codeValue
                        Layout.alignment: Qt.AlignTop
                    }
                    Hint { text: part.modelData[0] === "--example" && root.file ?
                                 (root.needsFolder ? "Read the selected project folder." : "Read the selected file.") :
                                 part.modelData[1] }
                }
            }
            Action {
                id: partToggle
                visible: root.explaining && root.parts.length > 4
                kind: "link"
                leftPadding: 0
                rightPadding: arrow.edge + 6
                text: root.more ? "Show fewer parts" :
                      root.parts.length === 5 ? "1 more part" : (root.parts.length - 4) + " more parts"
                onClicked: {
                    root.more = !root.more
                    Qt.callLater(() => scroll.reveal(partToggle))
                }
                Kit.Icon {
                    id: arrow
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    name: "caret-down"
                    rotation: root.more ? 180 : 0
                    edge: Kit.Theme.grow(12)
                    tint: partToggle.ink
                }
            }
            Hint {
                visible: root.explaining && !root.windowApp && !root.missing && !!root.tool?.limit
                text: root.tool?.limit || ""
            }
            RowLayout {
                visible: root.normal && root.windowApp && !root.received
                Layout.fillWidth: true
                Kit.Icon { name: "lock-simple"; tint: Kit.Theme.textSecondary }
                Hint { text: root.tool?.id === "wireshark" ? "Capture may need admin" : "Opens in its own window." }
            }
            Item { Layout.fillHeight: true; visible: root.actionsAtFoot }
            // Keep the layout's coordinates on this slot when the buttons move to the foot.
            Item {
                id: inlineActions
                visible: !root.actionsAtFoot
                Layout.fillWidth: true
                Layout.preferredHeight: actions.implicitHeight
            }
            Flow {
                id: actions
                parent: root.actionsAtFoot ? foot : inlineActions
                anchors.fill: parent
                spacing: 6
                Action {
                    id: main
                    visible: root.normal && !!root.tool?.first && !root.unavailable && !root.received
                    enabled: !root.busy && root.ready
                    kind: "primary"
                    working: root.busy
                    verb: "Opening…"
                    text: root.failed ? "Try again" : root.installing ? "Put install line in Terminal" :
                          root.windowApp ? "Open " + root.tool.name : "Put in Terminal"
                    onClicked: root.primary()
                }
                Action {
                    visible: root.normal && root.failed && !!root.line && !root.windowApp
                    text: "Copy instead"
                    onClicked: { desk.copy(root.line); root.message = "Copied"; root.phase = "copied"; resetTimer.restart() }
                }
                Action {
                    visible: root.normal && root.unavailable && !!root.alternative
                    text: "Use " + (root.alternative?.name || "") + " instead"
                    kind: "primary"
                    onClicked: root.visit(root.alternative.id)
                }
                Action {
                    visible: root.normal && root.unavailable
                    text: "Open Wi-Fi"
                    onClicked: Kit.Theme.call("Toggle", ["connections"])
                }
                Action {
                    id: manualButton
                    visible: root.normal && !root.tool?.first && !root.tool?.parent && !!root.manual
                    text: "Open the manual"
                    onClicked: Qt.openUrlExternally(root.manual)
                }
                Action {
                    visible: root.normal && !!root.tool?.parent
                    text: "Go to " + (root.lookup?.[root.tool?.parent]?.name || "")
                    onClicked: root.visit(root.tool.parent)
                }
                Action {
                    id: studyButton
                    visible: !root.comparing && (root.learning ? !root.correct || !root.ready || root.installing :
                        (!!root.other && !!root.tool?.first && !root.received && !root.failed && !root.missing && !root.tool?.parent))
                    text: root.learning ? "Back to the tool" : root.known ? "Ask me again" : "Learn it"
                    onClicked: { root.study(); Qt.callLater(root.focusContent) }
                }
                Action {
                    visible: root.learning && root.correct && root.ready && !root.installing
                    kind: "primary"
                    text: root.windowApp ? "Open " + root.tool.name : "Put in Terminal"
                    onClicked: { root.study(); root.primary() }
                }
                Action {
                    visible: root.learning && root.correct && !!root.other
                    text: "Next tool"
                    onClicked: root.visit(root.other.id)
                }
                Action {
                    visible: root.comparing || root.phase === "install"
                    text: "Back to the tool"
                    onClicked: root.reset()
                }
            }
            Item { Layout.fillHeight: true; visible: !root.actionsAtFoot }
            Hint {
                visible: root.normal && root.phase === "sent"
                text: "Use Alt Tab to return from Terminal."
            }
            ColumnLayout {
                visible: root.normal && !root.choosing && !!root.tool?.first && !root.received && !root.failed &&
                         !!root.other && !root.tool?.parent && (!partToggle.visible || root.more)
                Layout.fillWidth: true
                spacing: 3
                Hint { text: root.missing ? "For the same job" : "After this"; font.pixelSize: Kit.Theme.caption }
                RowLayout {
                    Layout.fillWidth: true
                    Action {
                        text: root.other?.name || ""
                        kind: "link"
                        onClicked: { root.comparing = true; scroll.contentY = 0 }
                    }
                    Hint { text: root.tool?.instead[0]?.why || "" }
                }
            }
        }
    }
}
