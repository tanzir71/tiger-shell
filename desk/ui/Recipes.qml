pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: root
    required property bool active
    signal leave()
    readonly property bool narrow: width < 760 * Kit.Theme.scale
    property bool choosing: false
    property bool busy: false
    property int requestId: 0
    property int previewId: 0
    property string wanted: ""
    property string choice: ""
    property string line: ""
    property string message: ""
    property var network: ({name: "", mine: false, token: ""})
    property var cards: []
    property var menu: []
    readonly property var card: cards.find(c => c.id === choice)
    readonly property string field: card ? Object.keys(card.needs).find(k => k !== "interface" && k !== "me") || "" : ""
    readonly property bool needsInput: !!field

    function back() {
        if (narrow && !choosing) choosing = true
        else leave()
    }
    function openCard(id) {
        wanted = id || "is-this-download-genuine"
        choosing = narrow && !id
        if (active) refresh()
    }
    function refresh() {
        const ticket = ++requestId
        Kit.Theme.call("State", ["recipes"], function(data) {
            if (ticket !== root.requestId || !root.active) return
            if (data.ok === false) {
                root.cards = root.menu = []
                root.network = {name: "", mine: false, token: ""}
                root.message = data.message
                root.line = ""
                return
            }
            const rows = []
            const icons = ["network", "file-text", "hard-drives", "book-open", "flask"]
            data.groups.forEach(function(group, i) {
                const members = data.cards.filter(c => c.group === group)
                if (!members.length) return
                rows.push({title: group})
                members.forEach(c => rows.push({id: c.id, title: c.title, glyph: icons[i]}))
            })
            const requested = root.wanted || root.choice
            const found = data.cards.find(c => c.id === requested)
            const reset = root.wanted || !found || (found.mine_only && data.network.token !== root.network.token)
            root.network = data.network
            root.cards = data.cards
            root.menu = rows
            root.wanted = ""
            if (reset) {
                root.selectCard(found ? requested : "is-this-download-genuine")
                if (requested && !found) root.message = "This card is no longer available on the current connection."
            }
        })
    }
    function selectCard(id) {
        choice = id
        message = ""
        input.clear()
        details.contentY = 0
        const i = menu.findIndex(r => r.id === id)
        if (i >= 0) browser.positionViewAtIndex(i, ListView.Contain)
        preview()
        if (needsInput && !choosing) input.forceActiveFocus()
    }
    function preview() {
        delay.stop()
        line = ""
        const ticket = ++previewId
        if (!card || (needsInput && !input.text)) return
        Kit.Theme.act("recipes", "preview", {id: choice, token: network.token, value: input.text}, function(data) {
            if (ticket !== root.previewId || !root.active) return
            if (data.ok) root.line = data.line
            else root.message = data.message
        })
    }
    function act(action) {
        if (busy) return
        busy = true
        const ticket = previewId
        const args = action === "mark" ? {mine: !network.mine, token: network.token} :
                     {id: choice, value: input.text, token: network.token, line: line}
        Kit.Theme.act("recipes", action, args, function(data) {
            root.busy = false
            if (!root.active) return
            if (ticket === root.previewId) root.message = data.message
            if (action === "mark" || !data.ok) root.refresh()
        })
    }
    Timer { id: delay; interval: 230; onTriggered: root.preview() }
    onActiveChanged: {
        if (active) refresh()
        else {
            ++requestId
            ++previewId
            delay.stop()
            input.clear()
            wanted = choice
            line = choice = message = ""
            menu = cards = []
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.active && (area === "recipes" || area === "practice")) root.refresh()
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
    RowLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            visible: !root.narrow || root.choosing
            Layout.fillHeight: true
            Layout.preferredWidth: root.narrow ? root.width : 264 * Kit.Theme.scale
            color: Kit.Theme.surfaceSidebar
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 10
                Kit.Row {
                    Layout.fillWidth: true
                    glyph: "arrow-left"
                    text: "Toolbox"
                    implicitHeight: Kit.Theme.rowHeight + 6
                    onClicked: root.leave()
                }
                ListView {
                    id: browser
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: root.menu
                    boundsBehavior: Flickable.StopAtBounds
                    C.ScrollBar.vertical: Kit.ScrollBar {}
                    delegate: Kit.Row {
                        required property var modelData
                        required property int index
                        width: browser.width
                        height: Kit.Theme.rowHeight + (enabled ? 5 : 12)
                        text: modelData.title
                        enabled: !!modelData.id
                        typeSize: enabled ? Kit.Theme.label : Kit.Theme.caption
                        selected: modelData.id === root.choice
                        glyph: modelData.glyph || ""
                        Kit.Tip { text: modelData.title; visible: parent.hovered || parent.visualFocus }
                        onActiveFocusChanged: if (activeFocus) browser.positionViewAtIndex(index, ListView.Contain)
                        onClicked: { root.choosing = false; root.selectCard(modelData.id) }
                    }
                }
                Words { visible: !root.menu.length; text: root.message }
                Kit.Button {
                    Layout.fillWidth: true
                    text: "Network permission"
                    glyph: "shield-check"
                    onClicked: {
                        root.choosing = false
                        details.contentY = 0
                        permission.forceActiveFocus()
                    }
                }
            }
        }
        Flickable {
            id: details
            visible: !root.narrow || !root.choosing
            Layout.fillHeight: true
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            clip: true
            contentWidth: width
            contentHeight: body.implicitHeight + 2 * body.y
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: body
                x: root.narrow ? 16 : 30
                y: x
                width: details.width - 2 * x
                spacing: 14
                Kit.Button {
                    visible: root.narrow
                    text: "Recipe cards"
                    glyph: "arrow-left"
                    onClicked: root.choosing = true
                }
                Words {
                    text: root.card?.title || "Recipe cards"
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                }
                Words { text: root.card?.asks || ""; color: Kit.Theme.textSecondary }
                Rectangle {
                    Layout.fillWidth: true
                    radius: 6
                    color: Kit.Theme.surfaceRaised
                    implicitHeight: scope.implicitHeight + 20
                    RowLayout {
                        id: scope
                        x: 12
                        y: 10
                        width: parent.width - 24
                        spacing: 12
                        Kit.Icon { name: "shield-check"; tint: root.network.mine ? Kit.Theme.stateOk : Kit.Theme.textSecondary }
                        ColumnLayout {
                            Layout.fillWidth: true
                            Words {
                                text: root.network.token ? root.network.name + " · " + root.network.interface :
                                      "Connect to one Wi-Fi or wired network to see network cards."
                                font.pixelSize: Kit.Theme.label
                                font.weight: Font.DemiBold
                            }
                            Words {
                                id: statement
                                visible: !!root.network.token
                                text: "I own this network, or have written permission to test it."
                                color: Kit.Theme.textSecondary
                                font.pixelSize: Kit.Theme.label
                            }
                        }
                        Kit.Switch {
                            id: permission
                            visible: !!root.network.token
                            working: root.busy
                            checked: root.network.mine
                            Accessible.name: statement.text
                            onAsked: root.act("mark")
                        }
                    }
                }
                Words { visible: root.needsInput; text: root.card?.needs[root.field] || "" }
                Kit.Field {
                    id: input
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    visible: root.needsInput
                    maximumLength: 4096
                    placeholderText: root.field === "card" ? "Card name" : "Paste the full path here"
                    Accessible.name: root.card?.needs[root.field] || ""
                    onTextEdited: {
                        ++root.previewId
                        root.line = root.message = ""
                        delay.restart()
                    }
                    onAccepted: root.preview()
                }
                Kit.Command {
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    visible: !!root.card
                    enabled: false
                    line: root.line || root.card?.command || ""
                }
                Repeater {
                    model: root.card?.parts || []
                    delegate: GridLayout {
                        id: part
                        required property var modelData
                        Layout.fillWidth: true
                        columns: width > 475 * Kit.Theme.scale ? 2 : 1
                        rowSpacing: 5
                        columnSpacing: 18
                        Words {
                            Layout.preferredWidth: 168 * Kit.Theme.scale
                            Layout.fillWidth: part.columns === 1
                            text: part.modelData[0]
                            font.family: Kit.Theme.mono
                            color: Kit.Theme.codeFlag
                        }
                        Words { text: part.modelData[1] }
                    }
                }
                Words {
                    color: Kit.Theme.stateWarn
                    font.pixelSize: Kit.Theme.label
                    text: root.card ? "Touches: " + root.card.touches + (root.card.admin ? " · Needs administrator permission" : "") : ""
                }
                Words {
                    text: root.card ? "Changes: " + root.card.changes + " · " + root.card.time : ""
                    color: Kit.Theme.textSecondary
                    font.pixelSize: Kit.Theme.label
                }
                Words {
                    text: root.card?.undo || ""
                    color: Kit.Theme.textSecondary
                    font.pixelSize: Kit.Theme.label
                }
                RowLayout {
                    Layout.fillWidth: true
                    enabled: !!root.line && !root.busy
                    Kit.Button { text: "Copy"; onClicked: root.act("copy") }
                    Kit.Button { text: "Put in Terminal"; kind: "primary"; onClicked: root.act("put") }
                }
                Words {
                    text: root.message || "Read the line in Terminal. You decide when to press Enter."
                    color: root.message ? Kit.Theme.accentBase : Kit.Theme.textSecondary
                    font.pixelSize: Kit.Theme.label
                }
                Words { visible: !!root.card?.next.length; text: "Try next"; font.weight: Font.DemiBold }
                Repeater {
                    model: root.card?.next || []
                    delegate: Kit.Row {
                        required property string modelData
                        Layout.fillWidth: true
                        implicitHeight: Kit.Theme.rowHeight + 4
                        glyph: "caret-right"
                        text: root.cards.find(c => c.id === modelData)?.title || ""
                        onClicked: root.selectCard(modelData)
                    }
                }
            }
        }
    }
}
