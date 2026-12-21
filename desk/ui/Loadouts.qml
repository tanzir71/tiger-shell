pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Dialogs
import "kit" as Kit

Item {
    id: root
    property string file: ""
    property string review: ""
    property string mode: "show"
    property string pending: ""
    property string note: ""
    property var rows: []
    property int count: 0
    property int generation: 0
    readonly property bool busy: !!pending
    readonly property bool preview: mode === "check"
    readonly property bool choosing: choose.visible
    readonly property bool changed: mode === "use"
    readonly property bool failed: mode === "error"
    readonly property bool compact: changed || failed
    readonly property bool omitted: rows.some(row => !!row.skipped)
    readonly property string things: count + (count === 1 ? " thing" : " things")
    implicitHeight: changed ? summary.height : buttons.y + buttons.height

    function enter() {
        if (!busy && mode === "show") request("show", {})
    }
    function closeSheet() {
        ++generation
        pending = review = file = note = ""
        mode = "show"
        rows = []
    }
    function request(action, args) {
        if (busy) return
        const ticket = ++generation
        pending = action
        review = ""
        note = ""
        Kit.Theme.act("loadout", action, args, function(data) {
            if (ticket !== root.generation) return
            root.pending = ""
            if (!data.ok) {
                root.note = data.message
                root.mode = action === "check" ? "error" : "problem"
                root.rows = []
                return
            }
            if (action === "undo") {
                root.mode = "show"
                root.rows = []
                root.request("show", {})
                return
            }
            if (action === "check") {
                root.review = data.review
                root.count = data.changes.length
            } else if (action === "save") {
                root.note = data.skipped?.length ? "Saved. Unavailable settings are listed at the end." : "Saved"
            }
            root.rows = data.rows || []
            root.mode = action === "save" ? "show" : action
        })
    }
    function open(save) {
        choose.fileMode = save ? FileDialog.SaveFile : FileDialog.OpenFile
        choose.open()
    }
    FileDialog {
        id: choose
        nameFilters: ["Loadouts (*.toml)", "All files (*)"]
        defaultSuffix: "toml"
        onAccepted: {
            root.file = desk.localPath(selectedFile)
            root.request(fileMode === FileDialog.SaveFile ? "save" : "check", {file: root.file})
        }
    }
    component Words: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    Kit.Icon {
        visible: root.compact
        y: 2
        edge: 16
        name: root.failed ? "warning" : "check"
        tint: root.failed ? Kit.Theme.stateWarn : Kit.Theme.stateOk
    }
    Column {
        id: summary
        x: root.compact ? 26 : 0
        width: root.width - x - (root.changed ? restore.width + 10 : 0)
        spacing: root.compact ? 2 : 12
        Words {
            width: parent.width
            font.pixelSize: Kit.Theme.section
            font.weight: Font.DemiBold
            lineHeightMode: Text.FixedHeight
            lineHeight: Kit.Theme.section + 5
            text: root.failed ? "This file can’t be read" : root.mode === "problem" ? "Could not finish"
                : root.changed ? "Changed " + root.things : root.preview ?
                    (root.count ? root.things + " would change" : "No settings would change") : "Your desk, as one file"
        }
        Words {
            width: parent.width
            color: Kit.Theme.textSecondary
            lineHeightMode: Text.FixedHeight
            lineHeight: Kit.Theme.label + 4
            text: root.busy ? ({"check": "Checking…", "use": "Applying…", "save": "Saving…",
                                "undo": "Restoring…", "show": "Reading your desk…"})[root.pending] || "" :
                root.note || (root.changed ? "Your desk before this is kept." : root.preview ?
                    "From " + root.file.split("/").pop() + "." + (root.omitted ? "" : " The rest is the same as yours.") :
                    "Theme, dock order, keys, rules and what you have learnt. Never passwords, device names or commands.")
        }
    }
    Kit.Button {
        id: restore
        visible: root.changed
        x: parent.width - width
        text: "Put it back"
        enabled: !root.busy
        onClicked: root.request("undo", {})
    }
    Column {
        id: lines
        width: parent.width
        y: summary.height + 12
        Repeater {
            model: root.rows
            delegate: Item {
                id: line
                required property var modelData
                readonly property bool skip: !!modelData.skipped
                readonly property color ink: skip ? Kit.Theme.textTertiary : Kit.Theme.textPrimary
                width: lines.width
                height: Math.max(32, Math.max(nameText.height, oldText.height, newText.height) + 12)
                Kit.Icon {
                    x: 4
                    anchors.verticalCenter: parent.verticalCenter
                    edge: 14
                    name: line.skip ? "minus" : "check"
                    tint: line.skip ? Kit.Theme.textTertiary : Kit.Theme.accentBase
                }
                Words {
                    id: nameText
                    x: 30
                    width: oldText.x - x - 10
                    anchors.verticalCenter: parent.verticalCenter
                    color: line.ink
                    text: line.modelData.label
                }
                Words {
                    id: oldText
                    x: Math.min(192 * Kit.Theme.scale, Math.round(parent.width * .32))
                    width: Math.floor((parent.width - x) / 2) - 10
                    anchors.verticalCenter: parent.verticalCenter
                    color: Kit.Theme.textTertiary
                    text: line.modelData.before || ""
                }
                Words {
                    id: newText
                    x: oldText.x + oldText.width + 16
                    width: parent.width - x - 4
                    anchors.verticalCenter: parent.verticalCenter
                    horizontalAlignment: Text.AlignRight
                    color: line.ink
                    text: line.modelData.after
                }
            }
        }
    }
    Row {
        id: buttons
        visible: !root.changed
        y: (root.failed || root.mode === "problem" ? summary.height : lines.y + lines.implicitHeight) + 12
        spacing: 6
        Kit.Button {
            kind: "primary"
            enabled: !root.busy
            text: root.failed ? "Choose another…" : root.mode === "problem" ? "Back" :
                root.preview ? (root.count ? "Change " + root.things : "Done") : "Save as…"
            onClicked: {
                if (root.failed) root.open(false)
                else if (root.mode === "problem" || (root.preview && !root.count)) root.request("show", {})
                else if (root.preview) root.request("use", {file: root.file, review: root.review})
                else root.open(true)
            }
        }
        Kit.Button {
            visible: !root.failed && root.mode !== "problem"
            text: root.preview ? "Not now" : "Open one…"
            enabled: !root.busy
            onClicked: {
                if (root.preview) root.request("show", {})
                else root.open(false)
            }
        }
    }
}
