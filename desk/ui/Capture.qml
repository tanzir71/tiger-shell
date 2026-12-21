pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Capture"
    fill: selectingScreen ? "#8003080f" : Kit.Theme.islandSurface
    corner: selectingScreen ? 0 : countdown ? 14 : 12
    edge: LayerShell.Window.AnchorBottom
    LayerShell.Window.margins.bottom: selectingScreen ? 0 : 90
    LayerShell.Window.margins.right: 0
    width: selectingScreen ? screen.width : countdown ? 64 : Math.min(screen.width - 24,
        recording ? recordingRow.implicitWidth + 18 : controls.implicitWidth + 16)
    height: selectingScreen ? screen.height : countdown ? 64 :
        (recording ? Math.round(26 * factor) + 12 : controls.implicitHeight + 14)
        + (feedback.visible ? feedback.implicitHeight + 8 : 0)

    property bool busy: false
    property bool video: false
    property bool pointer: true
    property bool selectingScreen: false
    property var outputs: Qt.application.screens
    property string target: "area"
    property string message: ""
    property string pending: ""
    property var options: ({})
    property int countdown: 0
    property int elapsed: -1
    property real bytes: 0
    property bool ownRecording: false
    property bool stopping: false
    escapeCloses: !countdown
    Shortcut {
        enabled: root.visible && root.countdown > 0
        sequence: "Escape"
        onActivated: {
            root.hide()
            Kit.Theme.act("capture", "cancelDelay", {}, null)
        }
    }
    property int serial: 0
    readonly property bool recording: elapsed >= 0
    readonly property color muted: "#a9aaaf"
    readonly property real factor: Math.max(1, Math.min(Kit.Theme.scale, (screen.width - 24) / 568))
    readonly property int label: Math.round(12 * factor)
    readonly property int row: Math.round(30 * factor)
    readonly property var choices: [area, windowShot, screenShot, photo, movie, video ? pointerChoice : readText]

    function refresh() {
        const ticket = ++serial
        Kit.Theme.call("State", ["capture"], data => {
            if (ticket !== root.serial) return
            if (data.ok === false) { root.message = data.message; return }
            const wasRecording = root.recording
            root.busy = !!data.busy
            root.elapsed = data.busy && data.mode === "record" && typeof data.elapsed === "number" ? data.elapsed : -1
            root.bytes = data.bytes || 0
            if (!data.busy) {
                if (wasRecording && root.visible) root.hide()
                root.stopping = root.ownRecording = false
            } else if (root.recording && root.ownRecording && data.target === "window" && !root.visible) {
                // A recording of one window excludes this panel. Do not cover a region or screen.
                root.show()
            } else if (!root.recording && root.visible) {
                root.message = "Finish the current capture in Spectacle."
            }
        })
    }
    function focusChoice(offset) {
        const i = choices.findIndex(item => item.activeFocus)
        const index = (Math.max(0, i) + offset + choices.length) % choices.length
        if (index < 3) target = choices[index].key
        choices[index].forceActiveFocus(Qt.TabFocusReason)
    }
    function pick(name, modifiers) {
        if (busy || pending || countdown) return
        selectingScreen = false
        if (name === "pointer") { pointer = !pointer; return }
        if (name === "photo" || name === "video") {
            const next = name === "video"
            if (video !== next && !(modifiers & Qt.ShiftModifier)) { video = next; message = ""; return }
            video = next
        } else if (name !== "text") {
            target = name
        }
        if (name === "text") { take("text", {}, false); return }
        if (video) { take("record", {target: target, pointer: pointer}, false); return }
        const delayed = !!(modifiers & Qt.ShiftModifier)
        if (target === "screen" && outputs.length > 1) {
            selectingScreen = true
            screenGrid.delay = delayed
            screenGrid.focusIndex = 0
            screenGrid.forceActiveFocus()
            return
        }
        take(target, {}, delayed)
    }
    function chooseDisplay(index) {
        if (!selectingScreen || index < 0 || index >= Math.min(8, outputs.length)) return
        const display = outputs[index]
        selectingScreen = false
        take("screen", {output: display.name, index: index}, screenGrid.delay)
    }
    function take(mode, args, delayed) {
        message = ""
        pending = mode
        options = args
        if (delayed) {
            countdown = 3
            waitThree.restart()
        } else dispatch()
    }
    function dispatch() {
        countdown = 0
        hide()
        afterHide.restart()
    }
    Timer {
        id: waitThree
        interval: 1000
        repeat: true
        onTriggered: {
            if (root.countdown > 1) --root.countdown
            else { waitThree.stop(); root.dispatch() }
        }
    }
    Timer {
        id: afterHide
        interval: 160
        onTriggered: {
            const mode = root.pending
            root.pending = ""
            if (!mode) return
            root.ownRecording = mode === "record"
            Kit.Theme.act("capture", mode, root.options, data => {
                if (data.ok === false) {
                    root.ownRecording = false
                    root.show()
                    root.message = data.message
                }
            })
        }
    }
    Timer {
        interval: 1000
        running: root.visible && root.recording
        repeat: true
        onTriggered: root.refresh()
    }
    Component.onCompleted: refresh()
    onVisibleChanged: {
        if (visible) {
            message = ""
            refresh()
            if (!recording) Qt.callLater(() => {
                if (root.visible && !root.selectingScreen && !root.recording) root.choices.find(c => c.key === root.target)?.forceActiveFocus()
            })
        } else {
            selectingScreen = false
            if (countdown) { waitThree.stop(); pending = ""; countdown = 0 }
            if (recording) ownRecording = false
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "capture") root.refresh()
        }
    }

    component Choice: C.AbstractButton {
        id: choice
        required property string key
        required property string glyph
        property bool selected: root.target === key
        implicitWidth: labelRow.implicitWidth + Math.round(22 * root.factor)
        implicitHeight: root.row
        enabled: !root.busy
        hoverEnabled: true
        padding: 0
        focusPolicy: Qt.StrongFocus
        Accessible.checked: selected
        Keys.onLeftPressed: root.focusChoice(-1)
        Keys.onRightPressed: root.focusChoice(1)
        Keys.onReturnPressed: event => root.pick(key, event.modifiers)
        Keys.onEnterPressed: event => root.pick(key, event.modifiers)
        Keys.onSpacePressed: event => root.pick(key, event.modifiers)
        onClicked: root.pick(key, 0)
        background: Rectangle {
            color: choice.selected ? "#24ffffff" : choice.hovered || mouse.containsMouse ? "#14ffffff" : "transparent"
            radius: 6
            border.width: choice.visualFocus && !choice.selected ? 1 : 0
            border.color: root.muted
        }
        contentItem: Item {
            Row {
                id: labelRow
                anchors.centerIn: parent
                spacing: Math.round(7 * root.factor)
                Kit.Icon {
                    anchors.verticalCenter: parent.verticalCenter
                    edge: Math.min(20, Math.round(15 * root.factor))
                    name: choice.glyph
                    tint: caption.color
                }
                Text {
                    id: caption
                    anchors.verticalCenter: parent.verticalCenter
                    font.family: Kit.Theme.family
                    font.pixelSize: root.label
                    color: choice.selected ? Kit.Theme.islandInk : root.muted
                    text: choice.text
                }
            }
        }
        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            onClicked: event => root.pick(choice.key, event.modifiers)
        }
    }
    component Segment: Rectangle {
        id: segment
        default property alias buttons: inner.data
        implicitWidth: inner.implicitWidth + 6
        implicitHeight: root.row + 6
        radius: 8
        color: "#12ffffff"
        Row { id: inner; anchors.centerIn: parent; spacing: 2 }
    }
    RowLayout {
        id: controls
        visible: !root.countdown && !root.recording
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.selectingScreen ? root.height - height - 27 : 7
        spacing: 10
        Segment {
            Choice { id: area; key: "area"; text: "Area"; glyph: "crop" }
            Choice { id: windowShot; key: "window"; text: "Window"; glyph: "terminal-window" }
            Choice { id: screenShot; key: "screen"; text: "Screen"; glyph: "monitor" }
        }
        Segment {
            Choice { id: photo; key: "photo"; text: "Photo"; glyph: "camera"; selected: !root.video }
            Choice { id: movie; key: "video"; text: "Video"; glyph: "play"; selected: root.video }
        }
        Rectangle { implicitWidth: 1; implicitHeight: 20; color: "#24ffffff" }
        Choice {
            id: readText
            visible: !root.video
            key: "text"
            text: "Read text"
            glyph: "text-aa"
            implicitWidth: Math.round(109 * root.factor)
        }
        Choice {
            id: pointerChoice
            visible: root.video
            key: "pointer"
            text: root.pointer ? "Pointer on" : "Pointer off"
            glyph: "mouse"
            selected: root.pointer
        }
    }
    Rectangle {
        visible: root.selectingScreen
        z: -1
        x: controls.x - 8
        y: controls.y - 7
        width: controls.width + 16
        height: controls.height + 14
        color: Kit.Theme.islandSurface
        radius: 12
    }
    Grid {
        id: screenGrid
        visible: root.selectingScreen
        property int focusIndex: 0
        property bool delay: false
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(8, (root.height - height - 102) / 2)
        spacing: 16
        columns: Math.max(1, Math.floor((root.width - 12) / 216))
        Keys.onLeftPressed: focusIndex = Math.max(0, focusIndex - 1)
        Keys.onRightPressed: focusIndex = Math.min(root.outputs.length - 1, 7, focusIndex + 1)
        Keys.onReturnPressed: root.chooseDisplay(focusIndex)
        Keys.onPressed: event => {
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_8) {
                event.accepted = true
                root.chooseDisplay(event.key - Qt.Key_1)
            }
        }
        Repeater {
            model: root.selectingScreen ? Math.min(8, root.outputs.length) : 0
            delegate: Rectangle {
                id: displayCard
                required property int index
                property var output: root.outputs[index]
                width: 200
                height: 118
                radius: 10
                color: screenGrid.focusIndex === index ? "#38ffffff" : "#17ffffff"
                Column {
                    anchors.centerIn: parent
                    spacing: 2
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        font.family: Kit.Theme.family
                        font.pixelSize: Kit.Theme.title
                        font.weight: Font.DemiBold
                        color: "white"
                        text: displayCard.index + 1
                    }
                    Text {
                        width: 184
                        font.family: Kit.Theme.family
                        font.pixelSize: root.label
                        color: "white"
                        textFormat: Text.PlainText
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        text: /^(eDP|LVDS)/i.test(displayCard.output?.name || "") ? "This laptop" :
                            (displayCard.output?.model || displayCard.output?.name || "")
                    }
                }
                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    onEntered: screenGrid.focusIndex = displayCard.index
                    onClicked: root.chooseDisplay(displayCard.index)
                }
            }
        }
    }
    Text {
        visible: root.countdown > 0
        anchors.centerIn: parent
        font.family: Kit.Theme.family
        font.pixelSize: 28
        font.weight: Font.DemiBold
        color: Kit.Theme.islandInk
        text: root.countdown
    }
    RowLayout {
        id: recordingRow
        visible: root.recording
        anchors.horizontalCenter: parent.horizontalCenter
        y: 6
        spacing: 10
        C.AbstractButton {
            id: stopButton
            implicitWidth: Math.round(26 * root.factor)
            implicitHeight: implicitWidth
            Accessible.name: "Stop recording"
            enabled: !root.stopping
            Keys.onReturnPressed: click()
            background: Rectangle {
                color: Kit.Theme.stateRecord
                radius: height / 2
                border.width: stopButton.visualFocus ? 1 : 0
                border.color: "white"
                Rectangle { width: 9; height: 9; radius: 2; anchors.centerIn: parent; color: "white" }
            }
            onClicked: {
                root.stopping = true
                Kit.Theme.act("capture", "stop", {}, result => {
                    root.message = result.message || ""
                    if (!result.ok) root.stopping = false
                })
            }
        }
        Text {
            font.family: Kit.Theme.mono
            font.pixelSize: root.label
            color: Kit.Theme.islandInk
            text: Math.floor(root.elapsed / 60) + ":" + String(root.elapsed % 60).padStart(2, "0")
        }
        Rectangle { implicitWidth: 1; implicitHeight: 16; color: "#24ffffff" }
        Text {
            font.family: Kit.Theme.family
            font.pixelSize: root.label
            color: root.muted
            text: Kit.Theme.formatSize(root.bytes) + ", Mic off"
        }
    }
    Text {
        id: feedback
        visible: !!text && !root.countdown
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 7
        anchors.horizontalCenter: parent.horizontalCenter
        width: root.width - 20
        font.family: Kit.Theme.family
        font.pixelSize: root.label
        color: Kit.Theme.islandInk
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        text: root.message
    }
}
