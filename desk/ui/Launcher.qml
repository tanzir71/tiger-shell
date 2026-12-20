pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Quick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Launcher"
    width: Math.min(880, screen.width - 32)
    height: Math.min(520, screen.height - 110)
    edge: LayerShell.Window.AnchorTop
    gap: Math.max(8, Math.min(116, (screen.height - height) / 2 - 34))
    escapeCloses: false
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    property var results: []
    readonly property var selected: results[list.currentIndex] || null
    property int generation: 0
    property int displayed: -1
    property string status: ""
    property string deliveryError: ""
    property bool busy: false
    readonly property real split: Math.round(width * 430 / 880)
    function tryQuestion() {
        query.text = "what is on my network"
        show()
        requestActivate()
        query.forceActiveFocus()
    }
    onVisibleChanged: {
        if (visible) {
            status = ""
            deliveryError = ""
            query.forceActiveFocus()
            search()
        }
    }
    function search() {
        const current = ++generation
        if (!query.text.trim()) {
            results = []
            status = ""
            return
        }
        Kit.Theme.call("Find", [query.text], function(data) {
            if (current !== root.generation) return
            // A list from the bus arrives as a sequence, which Array.isArray does not count as an array.
            root.results = data && typeof data.length === "number" && typeof data !== "string" ? Array.from(data) : []
            root.displayed = current
            root.status = data.message || (root.results.length ? "" : "No matches. Try a shorter phrase.")
            list.currentIndex = root.results.length ? 0 : -1
            list.positionViewAtBeginning()
        })
    }
    function use(action) {
        if (!selected || busy || displayed !== generation) return
        deliveryError = ""
        busy = true
        const id = selected.id
        if (action === "put") hide()
        Kit.Theme.call("Open", [id, action], function(data) {
            root.busy = false
            if (data.ok) {
                root.hide()
                query.clear()
            } else {
                if (!root.visible) root.show()
                root.deliveryError = data.message
                query.forceActiveFocus()
            }
        })
    }
    function move(direction) {
        if (!results.length) return
        list.currentIndex = (list.currentIndex + direction + results.length) % results.length
        list.positionViewAtIndex(list.currentIndex, ListView.Contain)
    }
    function focusAction(index) {
        const button = actions.itemAt(index)
        if (button) button.forceActiveFocus(Qt.TabFocusReason)
        else query.forceActiveFocus(Qt.TabFocusReason)
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && area === "find") root.search()
        }
    }
    Quick.Shortcut {
        sequence: "Escape"
        enabled: root.visible
        onActivated: {
            if (query.text) {
                query.clear()
                query.forceActiveFocus()
            } else root.hide()
        }
    }

    component Words: Text {
        textFormat: Text.PlainText
        color: Kit.Theme.textSecondary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        wrapMode: Text.Wrap
    }
    RowLayout {
        id: header
        x: 18
        width: parent.width - 36
        height: Math.max(56, Kit.Theme.title + 26)
        spacing: 10
        Kit.Icon { name: "magnifying-glass"; tint: Kit.Theme.textSecondary; edge: 20 }
        Kit.Field {
            id: query
            Layout.fillWidth: true
            placeholderText: "Find an app, setting, tool or note"
            maximumLength: 256
            font.pixelSize: Kit.Theme.section
            font.weight: Font.Medium
            leftPadding: 0
            focus: true
            background: null
            onTextChanged: { root.deliveryError = ""; root.search() }
            onAccepted: if (root.selected) root.use(root.selected.actions[0].id)
            Keys.onDownPressed: root.move(1)
            Keys.onUpPressed: root.move(-1)
            Keys.onTabPressed: root.focusAction(0)
            Keys.onBacktabPressed: root.focusAction(actions.count - 1)
        }
        Kit.Key { text: "Esc" }
    }
    Rectangle { width: parent.width; height: 1; y: header.height; color: Kit.Theme.lineHairline }
    Item {
        id: body
        anchors.top: header.bottom
        anchors.bottom: footer.top
        width: parent.width
        visible: root.results.length > 0

        ListView {
            id: list
            x: 8
            y: 4
            width: root.split - 16
            height: parent.height - 8
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: root.results
            onCurrentIndexChanged: preview.contentY = 0
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: Column {
                id: result
                required property int index
                required property var modelData
                width: list.width
                Words {
                    x: 10
                    // 1.3 leaves 4 more above each group after the first.
                    topPadding: result.index === 0 ? 0 : 4
                    height: visible ? Kit.Theme.rowHeight + 4 + topPadding : 0
                    visible: result.index < 2 || root.results[result.index - 1]?.kind !== result.modelData.kind
                    text: result.index === 0 ? "Best match" : result.modelData.kind + "s"
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
                    verticalAlignment: Text.AlignVCenter
                }
                Kit.Row {
                    width: parent.width
                    glyph: result.modelData.icon
                    tile: true
                    text: result.modelData.title
                    detail: result.modelData.text
                    previewed: true
                    hint: result.modelData.kind
                    selected: list.currentIndex === result.index
                    focusPolicy: Qt.NoFocus
                    onClicked: list.currentIndex = result.index
                    onDoubleClicked: root.use(result.modelData.actions[0].id)
                }
            }
        }
        Rectangle { x: root.split; width: 1; height: parent.height; color: Kit.Theme.lineHairline }
        Flickable {
            id: preview
            x: root.split + 22
            y: 18
            width: parent.width - x - 18
            height: parent.height - 36
            clip: true
            contentHeight: details.implicitHeight
            contentWidth: width
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            Column {
                id: details
                width: parent.width - 6
                spacing: 12
                Words {
                    width: parent.width
                    color: Kit.Theme.textPrimary
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                    text: root.selected?.title || ""
                }
                Words {
                    width: parent.width
                    font.pixelSize: Kit.Theme.body
                    text: root.selected?.text || ""
                }
                Kit.Command {
                    width: parent.width
                    visible: line.length > 0
                    line: root.selected?.preview.command || ""
                }
                Repeater {
                    model: root.selected?.preview.explain || []
                    delegate: RowLayout {
                        required property var modelData
                        width: details.width
                        Words {
                            Layout.preferredWidth: 104
                            font.family: Kit.Theme.mono
                            color: text.startsWith("-") ? Kit.Theme.codeFlag : Kit.Theme.codeValue
                            text: parent.modelData[0]
                        }
                        Words { Layout.fillWidth: true; text: parent.modelData[1] }
                    }
                }
                Words {
                    width: parent.width
                    visible: !!root.selected?.preview.reads
                    text: "Reads: " + (root.selected?.preview.reads || "")
                }
                Words {
                    width: parent.width
                    visible: !!root.selected?.preview.command
                    text: [root.selected?.preview.changes === "Nothing" ? "Only looks" :
                           "Changes: " + root.selected?.preview.changes, root.selected?.preview.time,
                           root.selected?.preview.admin ? "Needs approval" : "No admin"].filter(Boolean).join("    ")
                }
                Flow {
                    width: parent.width
                    spacing: 8
                    Repeater {
                        id: actions
                        model: root.selected?.actions || []
                        delegate: Kit.Button {
                            required property var modelData
                            required property int index
                            text: modelData.title
                            kind: index === 0 ? "primary" : "quiet"
                            onClicked: root.use(modelData.id)
                            Keys.onTabPressed: root.focusAction(index + 1)
                            Keys.onBacktabPressed: root.focusAction(index - 1)
                            onActiveFocusChanged: if (activeFocus)
                                preview.contentY = Math.max(0, preview.contentHeight - preview.height)
                        }
                    }
                }
            }
        }
    }
    Column {
        width: parent.width - 64
        anchors.centerIn: parent
        spacing: 12
        visible: !body.visible
        Words {
            text: root.status || "What would you like to do?"
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            color: Kit.Theme.textPrimary
            font.pixelSize: Kit.Theme.section
        }
        Words {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: "Try “turn off the mic”, “recover deleted photos” or the name of a note."
        }
    }
    Rectangle {
        id: footer
        anchors.bottom: parent.bottom
        width: parent.width
        height: Math.max(36, tip.implicitHeight + 14)
        color: "transparent"
        Rectangle { height: 1; width: parent.width; color: Kit.Theme.lineHairline }
        Words {
            id: tip
            x: 18
            width: parent.width - 36
            anchors.verticalCenter: parent.verticalCenter
            text: root.deliveryError || (body.visible && root.status ? root.status :
                  "Arrows choose a result. Tab moves through actions. You press Enter in Terminal.")
        }
    }
}
