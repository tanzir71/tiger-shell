import QtQuick
import QtQuick.Window as Windows
import org.kde.layershell 1.0 as LayerShell

Windows.Window {
    id: root
    property bool interactive: true
    property bool escapeCloses: true
    property bool showDownCard: true
    // QuestionWindow.qml holds only its question, so nothing needs covering.
    property bool covers: true
    property int edge: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
    property int gap: 8
    property int leftGap: 0
    property color fill: Theme.surfaceMenu
    property int corner: 10
    color: "transparent"
    visible: false
    width: 372
    height: 400
    flags: Qt.FramelessWindowHint | Qt.Tool
    LayerShell.Window.scope: "tiger-shell"
    LayerShell.Window.anchors: edge
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.margins.top: gap
    LayerShell.Window.margins.left: leftGap
    LayerShell.Window.margins.right: 10
    LayerShell.Window.exclusionZone: 0
    LayerShell.Window.activateOnShow: interactive
    LayerShell.Window.keyboardInteractivity: interactive ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                       : LayerShell.Window.KeyboardInteractivityNone
    function toggle() {
        if (visible) hide()
        else show()
    }
    Rectangle { anchors.fill: parent; color: root.fill; radius: root.corner; z: -1 }
    // One question at a time over the middle of this panel (R27.1): the window behind is covered with 62%
    // surface.window, and the rest of the desk still works. Asking again brings the first one forward.
    // done(id, value, question) hears the answer; see Question.qml for what to ask, finish() and fail().
    property Item question: null
    function ask(spec, done) {
        if (question) {
            if (!visible) show()
            raise()
            requestActivate()
            question.forward()
            return question
        }
        const made = asking.createObject(cover)
        made.set(spec)
        made.answered.connect((id, value) => { if (done) done(id, value, made) })
        made.closed.connect(() => {
            root.question = null
            made.destroy()
        })
        question = made
        return made
    }
    Rectangle {
        id: cover
        anchors.fill: parent
        z: 900
        visible: root.covers && root.question !== null
        color: Qt.alpha(Theme.surfaceWindow, .62)
        radius: root.corner
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
    }
    Component {
        id: asking
        Question {
            anchors.centerIn: parent
            availableHeight: root.height - 12
            availableWidth: root.width - 12
        }
    }
    // The service stopped: one card over the whole panel, as in Window.qml.
    Rectangle {
        anchors.fill: parent
        z: 1000
        visible: root.showDownCard && Theme.serviceDown
        color: root.fill
        radius: root.corner
        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
        Down {
            x: 8
            y: 8
            width: parent.width - 16
            color: Theme.surfaceRaised
        }
    }
    Connections {
        target: desk
        function onBack() {
            if (root.visible && typeof root.refresh === "function") root.refresh()
        }
    }
    Shortcut {
        enabled: root.visible && root.interactive && root.escapeCloses && !root.question
        sequence: "Escape"
        onActivated: root.hide()
    }
}
