pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: root
    required property bool compact
    required property var card
    required property var cards
    required property var network
    required property bool practice
    signal menu()
    signal back()
    signal visit(string id)
    signal refresh()
    property string previousNetwork: ""
    property string line: ""
    property string suggestion: ""
    property string message: ""
    property string status: ""
    property string action: ""
    property string identity: ""
    property string runReason: ""
    property var result: ({})
    readonly property string phase: result.phase || ""
    readonly property bool reviewing: !!phase
    readonly property bool runnable: card?.runHere === true && !runReason
    readonly property string terminalReason: runReason || (card?.admin ?
        "This needs administrator access. Run it yourself in Terminal." :
        card?.changes !== "Nothing" ? "This one changes something, so you run it yourself in Terminal." :
        "This recipe needs your input in Terminal.")
    property int revision: 0
    property real bytes: -1
    readonly property string key: card?.id || ""
    readonly property string field: Object.keys(card?.needs || {}).find(k => ["file", "folder", "card"].includes(k)) || ""
    readonly property string source: card?.needs?.site ? "site" : card?.needs?.device ? "device" : ""
    readonly property string value: selector.example ? "--example" : input.text
    readonly property bool local: field === "file" || field === "folder"
    readonly property bool scoped: !!card?.mine_only
    readonly property bool locked: scoped && (!network.mine || !!card?.locked || !!previousNetwork)
    readonly property bool unavailable: card?.group === "Practice" && !practice && !source
    readonly property bool ready: !!line && !locked && !unavailable
    readonly property bool busy: !!action
    readonly property bool tight: height < Kit.Theme.grow(390)
    readonly property bool tiny: height < Kit.Theme.grow(245)
    readonly property string description: card?.asks || ""
    readonly property string summary: tight && description.includes(". ") ?
                                      description.slice(0, description.indexOf(". ") + 1) : description
    readonly property bool folded: scoped && tiny && !locked && !showPermission
    property bool showPermission: false
    readonly property int gap: width < 480 ? 14 : tight ? 24 : 28
    readonly property var options: network.options || []
    readonly property string reason: unavailable ? "The local practice service is not installed." :
        previousNetwork ? "Review the new connection first." :
        locked ? (!network.token ? options.length > 1 ? "Choose one network." : "Connect to a network." : "Check permission first.") :
        source && selector.reason ? selector.reason :
        field && !value ? (field === "card" ? "Enter the card name." : "Choose a " + field + " first.") :
        !line ? (message && local ? "Choose a readable " + field + "." : message || "Checking the line…") : ""
    readonly property string preview: locked ? "Waiting for network permission" :
        line || (card?.command || "").replace(/\{([a-z]+)\}/g, "$1")

    function reset() {
        ++revision
        release()
        delay.stop()
        restore.stop()
        identity = runReason = line = suggestion = message = status = ""
        bytes = -1
    }
    function change(value) {
        input.text = value
        check()
    }
    function choose() {
        if (field === "folder") folder.open()
        else picker.open()
    }
    function pick(url) {
        const path = desk.localPath(url)
        if (path && !/[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]/.test(path)) change(path)
        else {
            reset()
            message = "Choose a local path without line breaks."
        }
    }
    function check() {
        reset()
        const ticket = revision
        if (!visible || !card || locked || unavailable || (source && selector.reason) || (field && !value)) return
        Kit.Theme.act("recipes", "preview", parameters(), data => {
            if (ticket !== root.revision || !root.visible) return
            if (data.ok) {
                root.line = data.line
                root.identity = data.identity || ""
                root.runReason = data.runReason || ""
                root.bytes = data.size ?? -1
            } else {
                root.message = data.message
                root.suggestion = data.suggestion || ""
            }
        })
    }
    function parameters() {
        return {id: key, token: network.token || "", value, site: selector.site, device: selector.device, line, identity}
    }
    function release() {
        poll.stop()
        if (result.job) Kit.Theme.act("recipes", "stop", {job: result.job}, () => {})
        result = {}
    }
    function review() {
        details.contentY = 0
        check()
    }
    function runAction(verb) {
        const start = verb === "run"
        if (start && (busy || !runnable || !ready)) return
        if (start) {
            ++revision
            delay.stop()
            restore.stop()
            release()
            status = message = ""
            action = verb
            details.contentY = 0
        }
        const ticket = revision
        Kit.Theme.act("recipes", verb, start ? parameters() : {job: result.job, phase}, data => {
            if (start) root.action = ""
            if (ticket !== root.revision || !root.visible) {
                if (start && data.job) Kit.Theme.act("recipes", "stop", {job: data.job}, () => {})
                return
            }
            if (!data.ok) {
                if (root.scoped && !root.local) {
                    root.release()
                    root.result = {phase: "error", summary: "Check the connection and your permission, then try again.",
                                   lines: [data.message]}
                    root.refresh()
                    return
                }
                root.review()
                root.status = "error"
                root.message = data.message
                root.refresh()
                return
            }
            if (!data.unchanged) root.result = data
            poll.restart()
        })
    }
    function saveResult(verb) {
        if (busy || phase !== "done") return
        const ticket = revision
        action = verb
        Kit.Theme.act("recipes", verb, {job: result.job}, data => {
            root.action = ""
            if (ticket !== root.revision || !root.visible) return
            root.message = data.message || (data.ok ? "Kept in notes" : "Could not keep this result.")
            root.status = data.ok ? verb : "error"
            restore.restart()
        })
    }
    function loadChoices() {
        if (reviewing) review()
        if (source) Qt.callLater(selector.load)
    }
    function act(verb, id) {
        const scope = verb === "mark" || verb === "select"
        if (busy || (!scope && !ready)) return
        const args = verb === "mark" ? {token: network.token, mine: !network.mine} :
                     verb === "select" ? {id: id} :
                     parameters()
        action = verb
        restore.stop()
        const ticket = revision
        Kit.Theme.act("recipes", verb, args, data => {
            root.action = ""
            if (scope || !data.ok) root.refresh()
            if (ticket !== root.revision || !root.visible) return
            if (scope) {
                if (!data.ok) root.message = data.message
                return
            }
            if (!data.ok) {
                const half = (data.message || "").includes("half-typed")
                root.status = half ? "retry" : "error"
                root.message = half ? "Finish or clear the line in Terminal first." : data.message
                root.suggestion = data.suggestion || ""
                if (data.suggestion || data.message?.startsWith("No file there") || data.message?.startsWith("That is a folder"))
                    root.line = ""
            } else {
                root.status = verb
                root.message = verb === "put" ? "In Terminal. You press Enter." : "Copied"
                restore.restart()
            }
        })
    }
    onKeyChanged: {
        previousNetwork = ""
        showPermission = false
        input.clear()
        details.contentY = 0
        reset()
        Qt.callLater(check)
    }
    readonly property string permission: scoped ? [network.token, network.mine, card?.locked, previousNetwork].join("/") : ""
    onPermissionChanged: {
        reset()
        Qt.callLater(check)
    }
    onVisibleChanged: {
        if (visible) Qt.callLater(check)
        else reset()
    }
    Qml.Connections {
        target: root.Window.window
        function onVisibleChanged() {
            if (!root.Window.window.visible) root.reset()
            else if (root.visible) Qt.callLater(root.check)
        }
    }
    Timer { id: poll; interval: root.phase === "running" ? 250 : 10000; onTriggered: root.runAction("poll") }
    Timer { id: delay; interval: 230; onTriggered: root.check() }
    Timer { id: restore; interval: root.status === "put" ? 6000 : 1600; onTriggered: root.message = root.status = "" }
    FileDialog { id: picker; onAccepted: root.pick(selectedFile) }
    FolderDialog { id: folder; onAccepted: root.pick(selectedFolder) }
    DropArea {
        anchors.fill: parent
        enabled: root.local && !root.reviewing
        onEntered: drag => { drag.accepted = drag.hasUrls && drag.urls.length === 1 }
        onDropped: drop => { if (drop.urls.length === 1) root.pick(drop.urls[0]) }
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
    component Hint: Words {
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
    }
    Flickable {
        id: details
        anchors.fill: parent
        anchors.bottomMargin: foot.height
        contentWidth: width
        contentHeight: body.implicitHeight + body.y + 12
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ColumnLayout {
            id: body
            x: root.gap
            y: root.compact ? 16 : 22
            width: details.width - 2 * x
            spacing: 16
            RowLayout {
                Layout.fillWidth: true
                visible: root.compact
                Kit.Button { text: "Menu"; onClicked: root.menu() }
                Kit.Button { text: "Recipes"; glyph: "arrow-left"; kind: "link"; onClicked: root.back() }
                Hint { text: root.card?.group || ""; visible: body.width > 450 }
            }
            ColumnLayout {
                spacing: 4
                Layout.fillWidth: true
                Words {
                    text: root.card?.title || ""
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                }
                Hint {
                    text: root.summary
                    font.pixelSize: Kit.Theme.body
                    lineHeightMode: Text.FixedHeight
                    lineHeight: Kit.Theme.grow(18)
                }
            }
            Rectangle {
                visible: !root.reviewing && root.scoped && !root.folded
                Layout.fillWidth: true
                radius: 10
                color: Kit.Theme.surfaceRaised
                implicitHeight: scope.implicitHeight + 18
                GridLayout {
                    id: scope
                    x: 12; y: 9
                    width: parent.width - 24
                    columnSpacing: 12
                    columns: width < Kit.Theme.grow(430) ? 1 : 2
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Kit.Icon {
                            name: root.previousNetwork ? "warning" : root.network.mine ? "shield-check" : "network"
                            tint: root.previousNetwork ? Kit.Theme.stateWarn : root.network.mine ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Words {
                                font.weight: Font.Medium
                                color: root.previousNetwork ? Kit.Theme.stateWarn : Kit.Theme.textPrimary
                                text: root.previousNetwork ? (root.network.name ? "You are on " + root.network.name + " now" : "Your connection changed") :
                                    !root.network.token ? root.options.length ? "Which network?" : "No network yet" :
                                    root.network.mine ? root.network.name + " is yours" : "Is " + root.network.name + " yours?"
                            }
                            Hint {
                                id: statement
                                text: root.previousNetwork ? "This recipe was for " + root.previousNetwork + "." :
                                    !root.network.token ? root.options.length ? "Choose one connection for this recipe." :
                                    "Join one first. Then this recipe fills itself in." :
                                    root.network.mine ? "Marked for this connection on " + root.network.interface + "." :
                                    "Turn this on if you own it, or have written permission to test it."
                            }
                        }
                    }
                    Flow {
                        Layout.fillWidth: scope.columns === 1
                        Layout.preferredWidth: !root.network.token && root.options.length && !root.previousNetwork ?
                                               scope.width * .45 : Math.min(scope.width * .5, controls.implicitWidth)
                        Layout.minimumWidth: !root.network.token && root.options.length && !root.previousNetwork ?
                                             scope.width * .45 : 0
                        Layout.preferredHeight: implicitHeight
                        id: controls
                        spacing: 6
                        Kit.Button {
                            visible: !!root.previousNetwork
                            text: "Review connection"
                            onClicked: root.previousNetwork = ""
                        }
                        Kit.Button {
                            visible: !root.previousNetwork && !root.network.token && !root.options.length
                            text: "Open Connections"
                            surface: Kit.Theme.surfaceHover
                            onClicked: Kit.Theme.call("Toggle", ["connections"])
                        }
                        Repeater {
                            model: root.previousNetwork || root.network.token ? [] : root.options
                            delegate: Kit.Button {
                                required property var modelData
                                text: modelData.name
                                surface: Kit.Theme.surfaceHover
                                enabled: !root.busy
                                Accessible.description: modelData.interface
                                onClicked: root.act("select", modelData.id)
                            }
                        }
                        Kit.Button {
                            visible: !root.previousNetwork && !!root.network.token && root.options.length > 1
                            text: "Change"
                            kind: "link"
                            onClicked: devices.popup(this, 0, height)
                        }
                        Kit.Switch {
                            visible: !root.previousNetwork && !!root.network.token
                            working: root.busy
                            checked: !!root.network.mine
                            Accessible.name: "I own this network, or have written permission to test it."
                            onAsked: root.act("mark")
                        }
                    }
                }
            }
            RecipeScope {
                id: selector
                Layout.fillWidth: true
                reviewing: root.reviewing
                visible: !reviewing && !!root.source && !root.locked
                field: root.source
                recipe: root.key
                onChanged: { root.reset(); delay.restart() }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: !root.reviewing && !!root.field && !selector.example && !(root.local && root.ready && root.tiny)
                Hint { color: Kit.Theme.textPrimary; font.weight: Font.Medium; text: root.card?.needs?.[root.field] || "" }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Kit.Field {
                        id: input
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        maximumLength: 4096
                        placeholderText: root.local ? "Drop a " + root.field + " here, or choose one" : "Card name"
                        Accessible.name: root.card?.needs?.[root.field] || ""
                        leftPadding: 32
                        Kit.Icon {
                            x: 9
                            anchors.verticalCenter: parent.verticalCenter
                            name: root.local ? "file-text" : "network"
                            tint: Kit.Theme.textSecondary
                        }
                        onTextEdited: { root.reset(); delay.restart() }
                        onAccepted: root.check()
                    }
                    Kit.Button {
                        visible: root.local
                        text: root.suggestion ? "Use it" : root.line ? "Change" : "Choose…"
                        onClicked: root.suggestion ? root.change(root.suggestion) : root.choose()
                    }
                }
                Hint {
                    visible: !!root.message && !root.line && !root.status
                    text: root.message
                    color: Kit.Theme.stateWarn
                }
            }
            Rectangle {
                Layout.fillWidth: true
                radius: 8
                color: Kit.Theme.surfaceTerminal
                implicitHeight: Math.max(54, words.implicitHeight + 20)
                Accessible.role: Accessible.StaticText
                Accessible.name: root.preview
                Flow {
                    id: words
                    x: 32
                    width: parent.width - 48
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 0
                    Repeater {
                        model: root.preview.match(/(?:[^\s"'\\]+|\\.|"(?:\\.|[^"\\])*"|'[^']*')+|./g)?.filter(w => w.trim()) || []
                        delegate: C.AbstractButton {
                            id: part
                            required property int index
                            required property string modelData
                            readonly property bool file: root.local && root.ready && !selector.example &&
                                (root.card?.command || "").split(" ")[index] === "{" + root.field + "}"
                            readonly property bool device: root.scoped && root.ready && modelData === root.network.interface
                            readonly property bool interactive: !root.reviewing && (file || (device && root.options.length > 1))
                            enabled: interactive || token.implicitWidth > width
                            hoverEnabled: true
                            focusPolicy: interactive ? Qt.StrongFocus : Qt.NoFocus
                            implicitHeight: Kit.Theme.body + 12
                            implicitWidth: Math.min(words.width, token.implicitWidth + (interactive ? 24 : 0) + 8)
                            rightInset: interactive ? 6 : 0
                            Accessible.name: modelData
                            background: Rectangle {
                                radius: 5
                                color: part.interactive ? part.hovered || part.visualFocus ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised : "transparent"
                            }
                            transform: Translate { x: part.y === 0 ? -16 : 0 }
                            contentItem: Item {
                                Flickable {
                                    width: Math.max(0, parent.width - (part.interactive ? 20 : 0))
                                    height: parent.height
                                    clip: true
                                    contentWidth: token.implicitWidth
                                    contentHeight: height
                                    interactive: contentWidth > width
                                    boundsBehavior: Flickable.StopAtBounds
                                    C.ScrollBar.horizontal: Kit.ScrollBar {}
                                    Text {
                                        id: token
                                        text: part.modelData
                                        textFormat: Text.PlainText
                                        font.family: Kit.Theme.mono
                                        font.pixelSize: Kit.Theme.body
                                        color: !root.ready ? Kit.Theme.textSecondary :
                                               part.index === 0 ? Kit.Theme.codeCommand :
                                               part.modelData.startsWith("-") ? Kit.Theme.codeFlag : Kit.Theme.codeValue
                                        anchors.verticalCenter: parent.verticalCenter
                                    }
                                }
                                Kit.Icon {
                                    name: "caret-down"
                                    visible: part.interactive
                                    tint: Kit.Theme.textSecondary
                                    edge: 12
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.right: parent.right
                                    anchors.rightMargin: 8
                                }
                            }
                            Kit.Tip { text: part.modelData; visible: token.implicitWidth > part.width && (part.hovered || part.visualFocus) }
                            onClicked: {
                                if (!interactive) return
                                if (file) root.choose()
                                else if (device) devices.popup(part, 0, height)
                            }
                        }
                    }
                }
                Kit.ActionMenu {
                    id: devices
                    paper: Kit.Theme.surfaceMenu
                    ink: Kit.Theme.textPrimary
                    muted: Kit.Theme.textTertiary
                    accent: Kit.Theme.accentBase
                    onAccent: Kit.Theme.accentOn
                    textScale: Kit.Theme.scale
                    actions: root.options.map(n => ({id: n.id, label: n.name, hint: n.interface}))
                    onChosen: id => root.act("select", id)
                }
            }
            RecipeResult {
                Layout.fillWidth: true
                visible: root.reviewing
                result: root.result
                listeners: root.key === "what-is-listening"
            }
            Kit.Button {
                visible: root.reviewing && root.phase !== "running" && (!!root.source || root.local)
                text: "Review inputs"
                onClicked: root.review()
            }
            Kit.Button {
                visible: !root.reviewing && root.folded
                text: "Review network permission"
                onClicked: { root.showPermission = true; details.contentY = 0 }
            }
            Hint {
                visible: !root.reviewing && root.description.length > root.summary.length
                text: root.description.slice(root.summary.length).trim()
            }
            ColumnLayout {
                Layout.fillWidth: true
                visible: !root.reviewing && !root.locked
                spacing: 0
                Repeater {
                    model: root.card?.parts || []
                    delegate: ColumnLayout {
                        id: explanation
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        spacing: 0
                        Rectangle { Layout.fillWidth: true; implicitHeight: 1; visible: explanation.index > 0; color: Kit.Theme.lineHairline }
                        RowLayout {
                            Layout.topMargin: 10
                            Layout.bottomMargin: 10
                            Layout.fillWidth: true
                            spacing: 16
                            Words {
                                Layout.alignment: Qt.AlignTop
                                Layout.fillWidth: false
                                Layout.preferredWidth: Math.min(Kit.Theme.grow(138), body.width * .32)
                                color: explanation.index === 0 ? Kit.Theme.codeCommand :
                                       text.startsWith("-") ? Kit.Theme.codeFlag : Kit.Theme.codeValue
                                text: explanation.modelData[0].replace(/\{([a-z]+)\}/g, (_, key) =>
                                    key === "interface" ? root.network.interface || key :
                                    key === "site" ? selector.site || key : key === "device" ? selector.device || key :
                                    key === "network" ? root.network.name || key :
                                    key === root.field && selector.example ? "Example" :
                                    key === root.field && input.text ? input.text.split("/").pop() : key)
                                font.family: Kit.Theme.mono
                                font.pixelSize: Kit.Theme.label
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4
                                Words { text: explanation.modelData[1] }
                                Hint {
                                    visible: root.local && root.bytes >= 0 && explanation.modelData[0].includes("{" + root.field + "}")
                                    text: Kit.Theme.formatSize(root.bytes)
                                }
                            }
                        }
                    }
                }
            }
            Hint {
                visible: !root.reviewing && !root.locked && !!root.card?.undo
                text: (root.card?.changes === "Nothing" ? "" : (root.card?.changes || "") + ". ") + (root.card?.undo || "")
            }
            Flow {
                visible: !root.reviewing && !!root.card?.next?.length
                Layout.fillWidth: true
                Layout.preferredHeight: implicitHeight
                spacing: 6
                Hint { text: "After this"; topPadding: 6 }
                Repeater {
                    model: root.card?.next || []
                    delegate: Kit.Button {
                        required property string modelData
                        text: root.cards.find(c => c.id === modelData)?.title || ""
                        kind: "link"
                        onClicked: root.visit(modelData)
                    }
                }
            }
        }
    }
    component Fact: Row {
        required property string text
        required property string glyph
        property color ink: Kit.Theme.textSecondary
        spacing: 5
        Kit.Icon { name: parent.glyph; tint: parent.ink; edge: Kit.Theme.label + 2; anchors.verticalCenter: parent.verticalCenter }
        Hint { text: parent.text; color: parent.ink }
    }
    Rectangle {
        id: foot
        anchors.bottom: parent.bottom
        width: parent.width
        height: actions.implicitHeight + (root.tight ? 30 : 36) +
                (terminalHint.visible ? terminalHint.implicitHeight + 16 : 0)
        color: Kit.Theme.surfaceWindow
        Rectangle { width: parent.width; height: 1; color: Kit.Theme.lineHairline; visible: details.contentHeight > details.height && !root.tight }
        GridLayout {
            id: actions
            x: root.gap
            width: parent.width - x * 2
            y: root.tight ? 8 : 18
            columns: width < Kit.Theme.grow(480) ? 1 : 2
            rowSpacing: 8
            columnSpacing: 12
            Flow {
                visible: !root.reviewing && !root.status && !root.reason
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                Layout.preferredHeight: implicitHeight
                spacing: 14
                Fact {
                    readonly property bool readOnly: root.card?.changes === "Nothing"
                    text: readOnly ? "Only looks" : root.key === "strip-hidden-details" ? "Writes a new file" : "Makes changes"
                    glyph: readOnly ? "shield-check" : "file-text"
                    ink: readOnly ? Kit.Theme.stateOk : Kit.Theme.stateWarn
                }
                Fact { text: root.card?.time || ""; glyph: "clock" }
                Fact {
                    visible: !!root.card?.admin || (root.runnable && actions.width >= Kit.Theme.grow(578))
                    text: root.card?.admin ? "Asks for admin" : "Nothing to undo"
                    glyph: root.card?.admin ? "lock-simple" : "arrow-u-up-left"
                }
            }
            RowLayout {
                visible: !root.reviewing && (!!root.status || !!root.reason)
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                Kit.Icon {
                    name: root.status === "put" || root.status === "copy" ? "check" : "warning"
                    tint: notice.color
                }
                Hint {
                    id: notice
                    text: root.status ? root.message : root.reason
                    color: root.status === "put" || root.status === "copy" ? Kit.Theme.stateOk :
                           root.message || root.previousNetwork ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                    maximumLineCount: 3
                    elide: Text.ElideRight
                    Kit.Tip { text: notice.text; visible: notice.truncated && over.hovered }
                    HoverHandler { id: over }
                }
            }
            Hint {
                visible: root.reviewing
                font.pixelSize: root.phase === "done" && !root.status ? Kit.Theme.grow(11) : Kit.Theme.label
                color: root.status === "error" ? Kit.Theme.stateWarn : root.status ? Kit.Theme.stateOk : Kit.Theme.textTertiary
                text: root.status ? root.message :
                    root.phase === "running" ? "You can close this window. It stops." :
                    root.phase === "denied" ? "Review the line before using Terminal." :
                    root.phase === "done" ? root.result.when + ", in " + root.result.seconds + " s" : ""
            }
            GridLayout {
                Layout.alignment: Qt.AlignRight
                columns: actions.width < Kit.Theme.grow(286) ? 2 : 3
                columnSpacing: 6
                Kit.Button {
                    visible: !root.reviewing || root.phase === "denied"
                    enabled: root.ready && !root.busy
                    text: "Copy"
                    Accessible.description: root.reason
                    onClicked: root.act("copy")
                }
                Kit.Button {
                    visible: !root.reviewing || root.phase === "denied"
                    enabled: root.ready && !root.busy
                    kind: root.runnable && !root.reviewing ? "quiet" : "primary"
                    working: root.action === "put"
                    verb: "Opening…"
                    text: root.status === "retry" ? "Try again" : "Put in Terminal"
                    Accessible.description: root.reason
                    onClicked: root.act("put")
                }
                Kit.Button {
                    visible: !root.reviewing && root.runnable
                    enabled: root.ready && !root.busy
                    text: "Run here"
                    kind: "primary"
                    Accessible.description: root.reason
                    onClicked: root.runAction("run")
                }
                Kit.Button {
                    visible: root.phase === "running"
                    text: "Stop"
                    onClicked: root.review()
                }
                Kit.Button {
                    visible: root.phase === "error" && root.scoped
                    text: "Open Connections"
                    onClicked: Kit.Theme.call("Toggle", ["connections"])
                }
                Kit.Button {
                    visible: root.phase === "done"
                    enabled: !root.busy
                    text: "Copy result"
                    onClicked: root.saveResult("copyResult")
                }
                Kit.Button {
                    visible: root.phase === "done"
                    enabled: !root.busy
                    text: "Keep in notes"
                    onClicked: root.saveResult("keep")
                }
                Kit.Button {
                    visible: root.phase === "done" || root.phase === "error"
                    enabled: !root.busy
                    text: "Run again"
                    onClicked: root.runAction("run")
                }
            }
        }
        Hint {
            id: terminalHint
            x: root.gap
            y: actions.y + actions.height + 16
            width: actions.width
            visible: !!root.card && !root.reviewing && !root.locked && !root.runnable
            text: root.terminalReason
            color: Kit.Theme.textTertiary
        }
    }
}
