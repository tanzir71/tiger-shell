pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Window as Windows
import QtQuick.Controls.Basic as C
import QtQml as Qml
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Windows.Window {
    id: root
    title: "SayDraft"
    visible: false
    flags: Qt.FramelessWindowHint | Qt.Tool
    color: "transparent"
    width: content.implicitWidth + 22
    height: Math.max(38, Kit.Theme.rowHeight + 12)
    LayerShell.Window.scope: "tiger-speech"
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.margins.bottom: 28
    LayerShell.Window.exclusionZone: 0
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityExclusive
    LayerShell.Window.activateOnShow: true

    property string clip: ""
    property string phase: "idle"
    property var levels: []
    property int seconds: 0
    property int generation: 0
    property bool announced: false
    property bool phone: false
    function report(action) {
        if (clip) Kit.Theme.act("speech", action, {id: clip})
    }
    function refresh() {
        const serial = ++generation
        Kit.Theme.call("State", ["speech"], function(data) {
            if (serial !== root.generation) return
            root.phase = data.phase || "idle"
            root.phone = !!data.phone
            if (root.clip !== data.id) root.announced = false
            root.clip = data.id || ""
            if (!["starting", "listening", "writing"].includes(root.phase)) {
                root.hide()
                if (root.phase === "returning" && !ack.running) ack.start()
                return
            }
            root.seconds = data.seconds
            root.levels = data.levels
            if (!root.visible) {
                root.show()
                pill.forceActiveFocus()
            }
        })
    }
    Component.onCompleted: refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "speech") root.refresh()
        }
    }
    onFrameSwapped: {
        if (visible && !announced) {
            announced = true
            report("visible")
        }
    }
    onClosing: event => {
        event.accepted = false
        report("cancel")
    }
    Timer {
        interval: 1000
        repeat: true
        running: root.visible && root.announced && root.phase === "listening"
        onTriggered: root.report("visible")
    }
    Timer {
        id: ack
        interval: 100
        onTriggered: if (!root.visible && root.phase === "returning") root.report("hidden")
    }
    Rectangle {
        id: pill
        anchors.fill: parent
        color: Kit.Theme.surfaceTerminal
        radius: height / 2
        focus: true
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Escape) {
                event.accepted = true
                root.report("cancel")
            }
        }
        Row {
            id: content
            anchors.verticalCenter: parent.verticalCenter
            x: 6
            spacing: 11
            C.Button {
                width: root.height - 12
                height: width
                padding: 0
                focusPolicy: Qt.NoFocus
                Accessible.name: "Discard recording"
                onClicked: root.report("cancel")
                background: Rectangle { color: Kit.Theme.stateStop; radius: width / 2 }
                contentItem: Item {
                    Rectangle {
                        anchors.centerIn: parent
                        width: 8
                        height: 8
                        radius: 1
                        color: Kit.Theme.surfaceWindow
                    }
                }
            }
            Row {
                spacing: 2
                anchors.verticalCenter: parent.verticalCenter
                height: 20
                Repeater {
                    model: 18
                    delegate: Rectangle {
                        required property int index
                        width: 2
                        anchors.verticalCenter: parent.verticalCenter
                        height: 3 + Math.round(17 * Math.sqrt(root.levels[index] || 0))
                        radius: 1
                        color: Kit.Theme.textPrimary
                    }
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                font.family: Kit.Theme.mono
                font.pixelSize: Kit.Theme.caption
                color: Kit.Theme.textSecondary
                text: root.phone ? "Phone" : "0" + Math.floor(root.seconds / 60) + ":" + String(root.seconds % 60).padStart(2, "0")
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 1
                height: 14
                color: Kit.Theme.lineStrong
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                width: Math.ceil(88 * Kit.Theme.scale)
                color: Kit.Theme.textPrimary
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.label
                text: root.phase === "writing" ? "Writing…" : root.phase === "starting" ? "Starting…" : "Listening"
            }
        }
    }
}
