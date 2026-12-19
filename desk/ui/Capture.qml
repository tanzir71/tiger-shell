pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Capture"
    edge: LayerShell.Window.AnchorBottom
    LayerShell.Window.margins.bottom: 16
    width: Math.min(controls.implicitWidth + 20, screen.width - 24)
    height: controls.implicitHeight + 20 + (feedback.visible ? feedback.implicitHeight + 8 : 0)
    property var modes: []
    property string message: ""
    property bool busy: false
    property string pending: ""
    property int selected: 0
    readonly property var icons: ({area: "crop", window: "terminal-window", screen: "monitor",
                                   record: "camera", text: "text-aa"})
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
    function focusMode(index) {
        if (!buttons.count) return
        selected = (index + buttons.count) % buttons.count
        buttons.itemAt(selected)?.forceActiveFocus(Qt.TabFocusReason)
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
    GridLayout {
        id: controls
        anchors.horizontalCenter: parent.horizontalCenter
        y: 10
        columns: screen.width < 680 * Kit.Theme.scale ? (screen.width < 440 * Kit.Theme.scale ? 2 : 3) : 6
        columnSpacing: 4
        rowSpacing: 6
        Repeater {
            id: buttons
            model: root.modes
            delegate: Kit.Button {
                required property var modelData
                required property int index
                text: modelData.title
                glyph: root.icons[modelData.id]
                enabled: !root.busy
                kind: activeFocus ? "primary" : "quiet"
                onActiveFocusChanged: if (activeFocus) root.selected = index
                onClicked: root.choose(modelData.id)
                Keys.onLeftPressed: root.focusMode(index - 1)
                Keys.onRightPressed: root.focusMode(index + 1)
            }
        }
        Kit.Button {
            glyph: "x"
            Accessible.name: "Close Capture"
            onClicked: root.hide()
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
