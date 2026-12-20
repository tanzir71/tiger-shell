pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import QtQuick.Dialogs
import "kit" as Kit

Kit.Window {
    id: root
    title: "This stick"
    width: Math.min(590 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(548 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    property var info: ({})
    property var plan: null
    property string folders: ""
    property string note: ""
    property bool busy: false
    property bool writing: false
    property bool failed: false
    property bool created: false
    readonly property bool allowed: !!info.live && info.mode !== "Touch nothing" && !info.saved && !created
    readonly property bool creating: plan !== null && plan.action === "setup"
    readonly property bool valid: creating && typed.text === plan.name && /^[ -~]{12,256}$/.test(secret.text)
                                  && repeat.text === secret.text

    function openSetup() {
        show()
        raise()
        requestActivate()
    }
    function clearFields() {
        typed.clear()
        secret.clear()
        repeat.clear()
        plan = null
    }
    function cancel() {
        if (writing) return
        stickStorage.dismiss()
        clearFields()
        note = ""
    }
    function prepare(action) {
        busy = true
        failed = false
        note = "Approve the storage check to see the plan. Nothing has changed."
        stickStorage.prepare(action)
    }
    onVisibleChanged: {
        if (!visible) {
            if (!writing) cancel()
            return
        }
        Kit.Theme.call("State", ["stick"], data => root.info = data)
        folders = "Counting home folders…"
        Kit.Theme.act("stick", "usage", {}, data => root.folders = data.text || data.message)
    }
    Qml.Connections {
        target: stickStorage
        function onReviewed(data) {
            root.busy = false
            root.note = ""
            root.plan = data
            if (root.creating) secret.forceActiveFocus()
        }
        function onProgress(percent) { root.note = "Copying encrypted space: " + percent + "%" }
        function onFinished(ok, message) {
            if (ok && root.creating) root.created = true
            root.busy = root.writing = false
            root.clearFields()
            root.failed = !ok
            root.note = message
        }
    }
    FileDialog {
        id: destination
        title: "Save an encrypted copy on another drive"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "img"
        nameFilters: ["Encrypted partition (*.img)"]
        onAccepted: {
            if (!root.plan || root.plan.action !== "copy") return
            root.busy = root.writing = true
            root.note = "Starting copy…"
            stickStorage.save(selectedFile)
        }
    }
    component Line: Text {
        Layout.fillWidth: true
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    C.ScrollView {
        id: page
        anchors.fill: parent
        anchors.margins: 24
        contentWidth: availableWidth
        clip: true
        C.ScrollBar.vertical: Kit.ScrollBar {
            parent: page
            x: page.width - width
            height: page.availableHeight
        }
        ColumnLayout {
            width: parent.width
            spacing: 12
            Line {
                text: root.info.label || "This stick"
                color: Kit.Theme.textPrimary
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
            }
            Line { text: root.info.usage || root.info.message || "Reading space…" }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 6
                radius: 3
                color: Kit.Theme.surfaceRaised
                Rectangle {
                    height: parent.height
                    width: root.info.total ? parent.width * root.info.used / root.info.total : 0
                    radius: 3
                    color: Kit.Theme.accentBase
                }
            }
            Line {
                visible: !root.plan
                text: "Largest home folders"
                font.weight: Font.DemiBold
                color: Kit.Theme.textPrimary
            }
            Line { visible: !root.plan; text: root.folders; lineHeight: 1.25 }
            Line {
                visible: !root.plan && !root.created
                text: !root.info.live ? "Start from the USB stick to set up storage."
                    : !root.allowed ? "Restart into Leave no trace to make a copy while your saved space is locked."
                    : "Set up saving on a new stick, or copy an existing locked partition to another drive. You can review the plan before continuing."
            }
            RowLayout {
                visible: !root.plan && root.allowed && !root.busy
                Kit.Button { text: "Set up saving"; kind: "primary"; onClicked: root.prepare("setup") }
                Kit.Button { text: "Make a copy"; onClicked: root.prepare("copy") }
            }
            Line {
                visible: !!root.plan
                color: Kit.Theme.textPrimary
                text: root.plan ? root.plan.text : ""
                lineHeight: 1.3
            }
            ColumnLayout {
                visible: root.creating && !root.busy
                Layout.fillWidth: true
                spacing: 10
                Line { text: "Use 12 to 256 characters you can type on a US keyboard at startup. There is no reset if you forget." }
                Kit.Field {
                    id: secret
                    Layout.fillWidth: true
                    placeholderText: "New passphrase"
                    echoMode: TextInput.Password
                    maximumLength: 256
                }
                Kit.Field {
                    id: repeat
                    Layout.fillWidth: true
                    placeholderText: "Repeat passphrase"
                    echoMode: TextInput.Password
                    maximumLength: 256
                }
                Line {
                    visible: repeat.text.length > 0 && repeat.text !== secret.text
                    color: Kit.Theme.stateWarn
                    text: "The passphrases do not match."
                }
                Line { text: root.creating ? "Type this name to confirm: " + root.plan.name : "" }
                Kit.Field { id: typed; Layout.fillWidth: true; placeholderText: "Stick name" }
            }
            RowLayout {
                visible: !!root.plan && !root.busy
                Kit.Button {
                    kind: "primary"
                    text: root.creating ? "Create encrypted space" : "Choose a new file"
                    enabled: !root.creating || root.valid
                    onClicked: {
                        if (!root.creating) { destination.open(); return }
                        root.busy = root.writing = true
                        root.note = "Creating encrypted space. Keep the stick connected."
                        stickStorage.create(typed.text, secret.text, repeat.text)
                        secret.clear()
                        repeat.clear()
                    }
                }
                Kit.Button { text: "Cancel"; onClicked: root.cancel() }
            }
            Line {
                visible: root.note.length > 0
                text: root.note
                color: root.failed ? Kit.Theme.stateWarn : Kit.Theme.textPrimary
            }
        }
    }
}
