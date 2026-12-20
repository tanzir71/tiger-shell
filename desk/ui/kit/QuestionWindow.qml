import QtQuick
import org.kde.layershell 1.0 as LayerShell

// A question with nothing of ours in front (R27.2): in the middle of the screen, a third of the way down,
// with no cover over the desk. Only one at a time: asking again brings the first one forward.
Panel {
    id: root
    title: "Question"
    edge: LayerShell.Window.AnchorTop
    gap: Math.max(8, Math.round((screen.height - height) / 3))
    fill: "transparent"
    corner: 14
    escapeCloses: false
    covers: false
    width: (question ? question.width : 372) + 4
    height: (question ? question.height : 120) + 8
    LayerShell.Window.margins.right: 0
    // Put away unanswered, the question goes with the window.
    onVisibleChanged: if (!visible && question) {
        question.visible = false
        question.destroy()
        question = null
    }
    function ask(spec, done) {
        if (question) {
            show()
            requestActivate()
            question.forward()
            return question
        }
        const made = alone.createObject(root.contentItem)
        made.set(spec)
        made.answered.connect((id, value) => { if (done) done(id, value, made) })
        made.closed.connect(() => {
            made.visible = false
            root.question = null
            made.destroy()
            root.hide()
        })
        question = made
        show()
        requestActivate()
        return made
    }
    Component {
        id: alone
        Question { x: 2 }
    }
}
