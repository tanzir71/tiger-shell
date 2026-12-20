import QtQuick
import QtQml as Qml
import "kit" as Kit

Kit.QuestionWindow {
    id: root
    property var details: ({})
    property int serial: 0
    property bool submitting: false

    onVisibleChanged: if (!visible) ++serial
    function button(id, title, kind) {
        return {id: id, title: title, kind: kind || "", verb: title}
    }
    function spec(d) {
        const stay = button("stay", "Stay")
        const busy = d.busy || []
        const jobs = busy.length
        switch (d.mode) {
        case "busy":
            return {glyph: "clock", tone: "warn", rows: busy,
                    title: !jobs ? "Everything is finished" : jobs === 1 ? "1 thing is not finished" : jobs + " things are not finished",
                    text: jobs === 1 ? "Leaving now stops it." : jobs ? "Leaving now stops them." : "You can leave now.",
                    actions: jobs ? [stay, button("anyway", "Leave now", "stop"), button("wait", "Wait, then leave", "main")]
                                  : [stay, button("wait", "Leave now", "main")]}
        case "wait":
            return {glyph: "clock", title: "Leaving when these are done",
                    text: busy.map(row => row.title + ", " + row.text + (row.text.endsWith("%") ? "." : "")).join("\n") || "Checking again…",
                    progress: jobs === 1 && busy[0].progress !== undefined ? busy[0].progress / 100 : -1,
                    actions: [button("stay", "Stay", "main")]}
        case "app":
            return {glyph: "note-pencil", tone: "warn", title: d.app + " is waiting for you", text: d.text,
                    actions: [stay, button("anyway", "Close anyway", "stop"), button("show", "Show " + d.app, "main")]}
        case "drive":
            return {glyph: "hard-drives", tone: "warn", title: "“" + d.drive + "” can’t be taken out yet", text: d.text,
                    actions: [button("stay", "Leave it"), button("show", "Show " + d.app, "main")]}
        case "battery":
            return {glyph: "battery-low", tone: "stop", title: "Saving and shutting down",
                    text: "The battery is at " + d.level + "%. This happens in " + d.remaining + (d.remaining === 1 ? " second." : " seconds."),
                    actions: [button("stay", "I plugged it in"), button("anyway", "Do it now", "main")]}
        case "choose":
            return {glyph: "power", title: "Leave the desk?", escapeCloses: true,
                    text: d.temporary ? "Nothing is kept." : jobs ? "Some things are not finished." : "Everything is saved.",
                    actions: [button("lock", "Lock"), button("sleep", "Sleep"),
                              d.temporary ? button("off", "Shut down", "main") : button("eject", "Save and eject", "main")]}
        default:
            return {glyph: "warning", tone: "warn", title: "The desk stayed open",
                    text: d.text || d.message || "Check the session and try again.",
                    actions: [d.token ? button("stay", "Close") : {id: "close", title: "Close"}]}
        }
    }
    function answer(id) {
        if (id === "close" || submitting) return
        const old = details
        const args = old.token ? {token: old.token} : {}
        if (id === "anyway") args.anyway = true
        submitting = true
        Kit.Theme.act("leave", args.anyway ? old.pending : id, args, function(reply) {
            root.submitting = false
            if (!root.question) return
            root.question.working = ""
            if (!reply.ok) {
                root.question.text = reply.message
                return
            }
            if (reply.mode === "done" || reply.mode === "closing") root.question.finish()
            else root.present()
        })
    }
    function present() {
        if (submitting) return
        const ticket = ++serial
        Kit.Theme.call("State", ["leave"], function(d) {
            if (ticket !== root.serial || root.submitting) return
            if (d.mode === "closing" || (root.question && root.details.token && d.mode === "choose")) {
                if (root.question) root.question.finish()
                return
            }
            root.details = d
            const next = Object.assign({rows: [], tone: "", progress: -1, escapeCloses: false}, root.spec(d))
            if (root.question) root.question.set(next)
            else root.ask(next, root.answer)
        })
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "leave" && root.visible) root.present()
        }
    }
}
