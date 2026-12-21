import QtQuick as Q

Q.Window {
    id: root
    property bool escapeCloses: true
    color: Theme.surfaceWindow
    visible: false
    width: Math.min(880, screen.desktopAvailableWidth)
    height: Math.min(520, screen.desktopAvailableHeight)
    function toggle() {
        if (visible) hide()
        else {
            show()
            raise()
            requestActivate()
        }
    }
    onClosing: function(event) {
        event.accepted = false
        hide()
    }
    // One question at a time over the middle of this window (R27.1): the window behind is covered with 62%
    // surface.window, and the rest of the desk still works. Asking again brings the first one forward.
    // done(id, value, question) hears the answer; see Question.qml for what to ask, finish() and fail().
    property Q.Item question: null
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
    Q.Rectangle {
        id: cover
        anchors.fill: parent
        z: 900
        visible: root.question !== null
        color: Qt.alpha(Theme.surfaceWindow, .62)
        Q.MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
    }
    Q.Component {
        id: asking
        Question {
            anchors.centerIn: parent
            availableHeight: root.height - 12
            availableWidth: root.width - 12
        }
    }
    // The service stopped: one card over the whole window, until it is back and the window has asked again.
    Q.Rectangle {
        anchors.fill: parent
        z: 1000
        visible: Theme.serviceDown
        color: root.color
        Q.MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.AllButtons
            onWheel: wheel => wheel.accepted = true
        }
        Down {
            x: 14
            y: 14
            width: parent.width - 28
        }
    }
    Q.Connections {
        target: desk
        function onBack() {
            if (root.visible && typeof root.refresh === "function") root.refresh()
        }
    }
    Q.Shortcut {
        enabled: root.visible && root.escapeCloses && !root.question
        sequence: "Escape"
        onActivated: root.hide()
    }
}
