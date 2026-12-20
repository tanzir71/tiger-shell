pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Controls.Basic as Controls
import "kit" as Kit

ColumnLayout {
    id: root
    spacing: 10
    property string file: ""
    property string review: ""
    property string note: ""
    property bool busy: false
    property bool failed: false
    property bool preview: false
    property bool undoable: false

    function request(action, args) {
        if (busy) return
        busy = true
        failed = false
        review = ""
        note = action === "check" ? "Checking…" : action === "use" ? "Applying…" :
               action === "undo" ? "Restoring…" : action === "save" ? "Saving…" : "Reading your desk…"
        Kit.Theme.act("loadout", action, args, function(data) {
            root.busy = false
            root.failed = !data.ok
            if (root.failed) {
                root.note = data.message
                return
            }
            if (action === "check" || action === "show") {
                root.preview = action === "check"
                output.text = data.text
                output.cursorPosition = 0
                if (root.preview && data.changes.length) root.review = data.review
                root.note = root.preview ? "Only the changes shown here will apply." :
                    "This file leaves out passwords, device names and commands."
            } else if (action === "save") {
                root.note = data.skipped.length ? "Saved. Unavailable settings are listed at the end." : "Saved"
            } else {
                root.undoable = action === "use"
                root.preview = false
                output.text = data.message
                root.note = root.undoable ? "Applied" : "Restored"
            }
        })
    }
    onVisibleChanged: {
        review = ""
        if (visible && !busy) request("show", {})
    }
    FileDialog {
        id: choose
        nameFilters: ["Loadouts (*.toml)", "All files (*)"]
        defaultSuffix: "toml"
        onAccepted: {
            const url = selectedFile.toString()
            if (!url.startsWith("file:///")) {
                root.failed = true
                root.note = "Choose a local file."
                return
            }
            root.file = decodeURIComponent(url.slice(7))
            root.request(fileMode === FileDialog.SaveFile ? "save" : "check", {file: root.file})
        }
    }
    Text {
        Layout.fillWidth: true
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.section
        font.weight: Font.DemiBold
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        elide: Text.ElideMiddle
        text: root.preview ? "Review changes from " + root.file.split("/").pop() : "Your desk"
    }
    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        radius: 10
        color: Kit.Theme.surfaceSidebar
        Controls.ScrollView {
            id: outputView
            anchors.fill: parent
            anchors.margins: 10
            clip: true
            Controls.ScrollBar.vertical: Kit.ScrollBar {
                parent: outputView
                x: outputView.width - width
                height: outputView.availableHeight
            }
            Controls.TextArea {
                id: output
                readOnly: true
                selectByMouse: true
                wrapMode: TextEdit.Wrap
                textFormat: TextEdit.PlainText
                color: Kit.Theme.textPrimary
                selectionColor: Kit.Theme.accentBase
                selectedTextColor: Kit.Theme.accentOn
                font.family: root.preview ? Kit.Theme.family : Kit.Theme.mono
                font.pixelSize: Kit.Theme.body
                background: null
                Accessible.name: root.preview ? "Changes to review" : "Current settings"
            }
        }
    }
    Text {
        Layout.fillWidth: true
        text: root.note
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        color: root.failed ? Kit.Theme.stateStop : Kit.Theme.textSecondary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
    }
    Flow {
        Layout.fillWidth: true
        Layout.preferredHeight: implicitHeight
        spacing: 8
        enabled: !root.busy
        Kit.Button {
            text: "Apply changes"
            kind: "primary"
            visible: !!root.review
            onClicked: root.request("use", {file: root.file, review: root.review})
        }
        Kit.Button {
            text: root.preview ? "Cancel" : "Show my settings"
            onClicked: root.request("show", {})
        }
        Kit.Button {
            text: "Open loadout…"
            visible: !root.preview
            onClicked: {
                choose.fileMode = FileDialog.OpenFile
                choose.title = "Review a loadout"
                choose.open()
            }
        }
        Kit.Button {
            text: "Save as…"
            kind: "primary"
            visible: !root.preview
            onClicked: {
                choose.fileMode = FileDialog.SaveFile
                choose.title = "Save a new loadout"
                choose.open()
            }
        }
        Kit.Button {
            text: "Undo loadout"
            visible: root.undoable && !root.preview
            onClicked: root.request("undo", {})
        }
    }
}
