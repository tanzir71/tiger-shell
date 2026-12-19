pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Capture"
    fill: Kit.Theme.surfaceTerminal
    corner: 14
    edge: LayerShell.Window.AnchorBottom
    LayerShell.Window.margins.bottom: 46
    width: Math.min(controls.implicitWidth + 18, screen.width - 24)
    height: controls.implicitHeight + 18 + (feedback.visible ? feedback.implicitHeight + 8 : 0)
    property var modes: []
    property string message: ""
    property bool busy: false
    property string pending: ""
    property int selected: 0
    readonly property var icons: ({area: "crop", window: "terminal-window", screen: "monitor",
                                   record: "play", text: "text-aa"})
    function refresh() {
        Kit.Theme.call("State", ["capture"], function(data) {
            if (data.ok === false) {
                root.message = data.message
                return
            }
            root.busy = data.busy
            root.modes = data.modes
            root.message = data.busy ? (data.mode === "record"
                ? "Use the Spectacle icon in the bar to stop recording." : "Finish the current capture first.") : ""
            if (root.visible && !root.busy) Qt.callLater(root.focusMode, root.selected)
        })
    }
    readonly property var shots: modes.filter(m => ["area", "window", "screen"].includes(m.id))
    readonly property var others: modes.filter(m => !["area", "window", "screen"].includes(m.id))
    function buttonAt(index) {
        return index < shotButtons.count ? shotButtons.itemAt(index) : otherButtons.itemAt(index - shotButtons.count)?.button
    }
    function focusMode(index) {
        const count = shotButtons.count + otherButtons.count
        if (!count) return
        selected = (index + count) % count
        buttonAt(selected)?.forceActiveFocus(Qt.TabFocusReason)
    }
    function choose(mode) {
        if (busy || pending) return
        pending = mode
        hide()
        afterHide.start()
    }
    // Give the compositor a frame to remove the picker before taking a screenshot.
    Timer {
        id: afterHide
        interval: 160
        onTriggered: {
            const mode = root.pending
            root.pending = ""
            Kit.Theme.act("capture", mode, {}, function(data) {
                if (!data.ok) {
                    root.show()
                    root.message = data.message
                }
            })
        }
    }
    Component.onCompleted: refresh()
    onVisibleChanged: if (visible) refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "capture" && root.visible) root.refresh()
        }
    }
    // As 4.2: the three shots in one segmented group, then Record and Read text after hairlines.
    // The chosen mode is a neutral segment; Escape closes.
    component Choice: Kit.Button {
        required property var modelData
        property int place: 0
        text: modelData.title
        glyph: root.icons[modelData.id]
        kind: "segment"
        checked: root.selected === place
        enabled: !root.busy
        onActiveFocusChanged: if (activeFocus) root.selected = place
        onClicked: root.choose(modelData.id)
        Keys.onLeftPressed: root.focusMode(place - 1)
        Keys.onRightPressed: root.focusMode(place + 1)
    }
    RowLayout {
        id: controls
        anchors.horizontalCenter: parent.horizontalCenter
        y: 9
        spacing: 0
        Rectangle {
            color: Kit.Theme.surfaceSidebar
            radius: 8
            implicitWidth: shotRow.implicitWidth + 8
            implicitHeight: 36
            Row {
                id: shotRow
                anchors.centerIn: parent
                spacing: 0
                Repeater {
                    id: shotButtons
                    model: root.shots
                    delegate: Choice {
                        required property int index
                        place: index
                    }
                }
            }
        }
        Repeater {
            id: otherButtons
            model: root.others
            delegate: RowLayout {
                id: other
                required property var modelData
                required property int index
                property alias button: mode
                spacing: 0
                Rectangle {
                    color: Kit.Theme.lineHairline
                    implicitWidth: 1
                    implicitHeight: 22
                    Layout.leftMargin: 13
                    Layout.rightMargin: 13
                }
                Choice {
                    id: mode
                    modelData: other.modelData
                    place: shotButtons.count + other.index
                }
            }
        }
    }
    Text {
        id: feedback
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 10
        anchors.horizontalCenter: parent.horizontalCenter
        width: root.width - 20
        text: root.message
        visible: !!text
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
    }
}
