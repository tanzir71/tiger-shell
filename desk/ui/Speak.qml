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
    width: Math.max(pill.width, extra.visible ? extra.width : 0)
    height: pill.height + (extra.visible ? extra.height + 8 : 0)
    LayerShell.Window.scope: "tiger-speech"
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.margins.bottom: 90
    LayerShell.Window.exclusionZone: 0
    LayerShell.Window.keyboardInteractivity: recording ? LayerShell.Window.KeyboardInteractivityExclusive
        : phase === "written" ? LayerShell.Window.KeyboardInteractivityNone : LayerShell.Window.KeyboardInteractivityOnDemand
    LayerShell.Window.activateOnShow: recording

    property string clip: ""
    property string phase: "idle"
    property var levels: []
    property int seconds: 0
    property int generation: 0
    property bool announced: false
    property bool choosing: false
    property var sources: []
    property bool linked: false
    property string sourceId: ""
    property string app: ""
    property string words: ""
    property string failure: ""
    readonly property var sourceInfo: sources.find(s => s.id === sourceId) || ({})
    readonly property var handset: sources.find(s => s.icon === "device-mobile")
    readonly property bool recording: phase === "starting" || phase === "listening"
    readonly property bool nearLimit: seconds >= 105
    readonly property bool result: phase === "changed" || phase === "written"
    readonly property bool bangla: /[\u0980-\u09ff]/.test(words)
    readonly property color muted: "#a9aaaf"
    readonly property real factor: Kit.Theme.scale
    readonly property int rowSize: Math.round(26 * factor)
    readonly property int maxWidth: Math.min(screen.width - 64, Math.round(600 * factor))

    function report(action, source = "") {
        if (!clip) return
        const id = clip
        Kit.Theme.act("speech", action, {id, source}, function(reply) {
            if (root.clip !== id) return
            if (action === "result" && root.result) root.words = reply.words || ""
            if (reply.ok === false && !["visible", "hidden", "cancel"].includes(action))
                root.failure = reply.message || "Try again."
        })
    }
    function refresh() {
        const serial = ++generation
        Kit.Theme.call("State", ["speech"], function(data) {
            if (serial !== root.generation) return
            const next = data.phase || "idle"
            const fresh = root.clip !== data.id
            if (fresh || root.phase !== next) {
                root.choosing = false
                root.words = ""
                root.failure = ""
            }
            if (fresh) root.announced = false
            root.clip = data.id || ""
            root.phase = next
            if (!root.recording && !root.result && !["writing", "silent", "missing"].includes(next)) {
                root.hide()
                if (next === "returning") ack.restart()
                return
            }
            root.app = data.app || "The app"
            root.sources = data.sources || []
            root.linked = data.link === true
            root.sourceId = data.source || ""
            root.seconds = data.seconds || 0
            root.levels = data.levels || []
            if (root.result && !root.words) root.report("result")
            if (!root.visible) root.show()
            if (root.recording && !root.choosing) pill.forceActiveFocus()
        })
    }
    Component.onCompleted: refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "speech" || area === "phone") root.refresh()
        }
        function onDownChanged() {
            if (desk.down) {
                ++root.generation
                root.hide()
                root.clip = root.words = ""
            }
        }
    }
    onFrameSwapped: {
        if (visible && !announced && recording) {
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
    Shortcut {
        enabled: root.visible
        sequence: "Escape"
        onActivated: {
            if (root.choosing) root.choosing = false
            else root.report("cancel")
        }
    }
    component Label: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.islandInk
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    component SymbolIcon: Kit.Icon {
        edge: Math.round(14 * root.factor)
        tint: root.muted
        anchors.verticalCenter: parent.verticalCenter
    }
    component Choice: C.Button {
        padding: 0
        height: root.rowSize
        background: Rectangle {
            radius: 5
            color: parent.hovered || parent.visualFocus ? Kit.Theme.islandChosen : "transparent"
        }
    }
    Rectangle {
        id: extra
        visible: root.choosing || !!root.words || !!root.failure
        anchors.horizontalCenter: parent.horizontalCenter
        color: Kit.Theme.islandSurface
        radius: root.choosing ? 10 : 12
        width: root.choosing ? Math.round(210 * root.factor)
            : Math.min(root.maxWidth, language.width + transcript.implicitWidth + 40)
        height: root.choosing ? options.height + 10 : Math.max(root.rowSize + 8, transcript.height + 16)
        ListView {
            id: options
            visible: root.choosing
            x: 5
            y: 5
            width: parent.width - 10
            height: Math.min(6, count) * root.rowSize
            clip: true
            model: root.sources
            delegate: Choice {
                id: option
                required property var modelData
                width: options.width
                Accessible.name: modelData.name
                Accessible.checked: modelData.id === root.sourceId
                onClicked: {
                    root.choosing = false
                    root.report("source", modelData.id)
                }
                contentItem: Row {
                    spacing: 8
                    leftPadding: 8
                    SymbolIcon {
                        name: "check"
                        tint: Kit.Theme.accentBase
                        opacity: option.modelData.id === root.sourceId ? 1 : 0
                    }
                    SymbolIcon { name: option.modelData.icon }
                    Label {
                        height: parent.height
                        width: parent.width - x - 8
                        text: option.modelData.name
                    }
                }
            }
        }
        Label {
            id: language
            visible: !root.choosing && !root.failure
            x: 14
            y: 8
            height: root.rowSize - 8
            font.family: Kit.Theme.mono
            font.pixelSize: Kit.Theme.caption
            color: Kit.Theme.islandMuted
            text: root.failure ? "" : root.bangla ? "Bangla" : "English"
        }
        Label {
            id: transcript
            visible: !root.choosing
            x: root.failure ? 14 : 26 + language.width
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(1, parent.width - x - 14)
            wrapMode: Text.Wrap
            maximumLineCount: 5
            font.family: root.bangla ? "Noto Sans Bengali" : Kit.Theme.family
            font.pixelSize: Kit.Theme.body
            text: root.failure || root.words
        }
    }
    Rectangle {
        id: pill
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        color: Kit.Theme.islandSurface
        radius: 12
        height: root.rowSize + 12
        width: root.recording ? live.implicitWidth + (root.phase === "starting" || root.nearLimit ? 20 : 16)
                              : status.implicitWidth + (action.visible ? 30 : 34)
        focus: true
        Row {
            id: live
            anchors.verticalCenter: parent.verticalCenter
            visible: root.recording
            x: 6
            spacing: 10
            Choice {
                width: root.rowSize
                Accessible.name: "Stop and write"
                onClicked: root.report("stop")
                background: Rectangle { color: Kit.Theme.stateRecord; radius: width / 2 }
                contentItem: Item {
                    Rectangle {
                        anchors.centerIn: parent
                        width: Math.round(9 * root.factor)
                        height: width
                        radius: 2
                        color: "white"
                    }
                }
            }
            Row {
                spacing: 2
                height: root.rowSize
                Repeater {
                    model: 16
                    delegate: Rectangle {
                        required property int index
                        width: 2
                        anchors.verticalCenter: parent.verticalCenter
                        height: 2 + Math.round(16 * Math.sqrt(root.levels[index] || 0))
                        radius: 1
                        color: root.phase === "starting" ? Kit.Theme.islandMuted : Kit.Theme.islandInk
                    }
                }
            }
            Label {
                height: root.rowSize
                font.family: root.phase === "starting" ? Kit.Theme.family : Kit.Theme.mono
                color: root.nearLimit ? Kit.Theme.stateWarn : root.muted
                text: root.phase === "starting" ? "Starting…" :
                    Math.floor(root.seconds / 60) + ":" + String(root.seconds % 60).padStart(2, "0")
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                visible: root.phase === "listening"
                width: 1
                height: 14
                color: Kit.Theme.islandChosen
            }
            Label {
                visible: root.phase === "listening" && root.nearLimit
                height: root.rowSize
                text: (120 - root.seconds) + (root.seconds === 119 ? " second left" : " seconds left")
            }
            Choice {
                visible: root.phase === "listening" && !root.nearLimit
                Accessible.name: "Choose microphone. " + sourceName.text
                onClicked: root.choosing = !root.choosing
                contentItem: Row {
                    spacing: 6
                    SymbolIcon { name: root.sourceInfo.icon || "microphone" }
                    Label {
                        id: sourceName
                        height: root.rowSize
                        width: Math.min(Math.ceil(implicitWidth), Math.round(130 * root.factor))
                        text: root.sourceInfo.name || "This laptop"
                    }
                    SymbolIcon { name: "caret-down"; edge: 10 }
                }
            }
        }
        Row {
            id: status
            visible: !root.recording
            anchors.verticalCenter: parent.verticalCenter
            x: 20
            spacing: 10
            SymbolIcon {
                visible: root.phase !== "writing"
                name: root.phase === "written" ? "check" : root.phase === "changed" ? "warning" : "microphone-slash"
                tint: root.phase === "written" ? Kit.Theme.stateOk : Kit.Theme.stateWarn
            }
            Label {
                height: root.rowSize
                width: Math.min(Math.ceil(implicitWidth), Math.max(100, root.maxWidth - 220))
                color: root.phase === "writing" ? root.muted : Kit.Theme.islandInk
                text: root.phase === "writing" ? "Writing…" : root.phase === "written" ? "In " + root.app
                    : root.phase === "changed" ? root.app + " is not in front any more"
                    : root.phase === "silent" ? "Nothing heard from " + (root.sourceInfo.name || "the microphone")
                    : "No microphone here"
            }
            Choice {
                id: action
                visible: root.phase === "changed" || (root.phase === "missing" && root.linked)
                         || (root.phase === "silent" && (root.linked || root.sources.length > 0))
                Accessible.name: link.text
                onClicked: {
                    if (root.phase === "changed") root.report("copy")
                    else if (root.phase === "missing" && root.handset) root.report("source", root.handset.id)
                    else if (root.phase === "missing" || !root.sources.length) root.report("phone")
                    else root.choosing = !root.choosing
                }
                contentItem: Label {
                    id: link
                    color: Kit.Theme.accentBase
                    text: root.phase === "changed" ? "Copy the words" : root.phase === "silent" ? "Change" : "Use the phone"
                }
            }
            Choice {
                visible: root.result && !!root.words
                Accessible.name: "Keep in notes"
                onClicked: root.report("keep")
                contentItem: Label { text: "Keep in notes"; color: Kit.Theme.accentBase }
            }
        }
    }
}
