pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import QtQuick.Dialogs
import "kit" as Kit

Kit.Window {
    id: root
    title: info.live === false ? "This computer" : "This stick"
    width: Math.min(Kit.Theme.grow(590), screen.desktopAvailableWidth - 64)
    height: Math.min(Math.max(content.implicitHeight + 38, question ? question.requestedHeight + 32 : 0, 142),
                     screen.desktopAvailableHeight - 96)
    signal sendFiles()
    property bool linked: false
    function checkLink() { Kit.Theme.call("State", ["phone"], data => { root.linked = data.link === true }) }
    Qml.Connections {
        target: desk
        function onChanged(area) { if (root.visible && area === "phone") root.checkLink() }
    }
    property string page: "overview"
    property var info: ({})
    property var folders: []
    property var items: []
    property var selected: []
    property var plan: ({})
    property string operation: ""
    property string note: ""
    property bool writing: false
    property bool checking: false
    property bool changed: false
    property int stage: 0
    property int percent: 0
    property real started: 0
    property string remaining: ""
    property var rates: []
    property string copyTo: ""
    readonly property var medium: info.medium || ({})
    readonly property bool privateBoot: ["Leave no trace", "Touch nothing"].includes(info.mode)
    readonly property bool local: info.live === false
    readonly property bool allowed: !!info.live && !info.saved && !info.missing && info.mode !== "Touch nothing"
    readonly property bool locked: allowed && !!medium.hasStorage
    readonly property bool warning: page === "room"
    readonly property bool complete: page === "done" || page === "failed"
    readonly property real freeing: items.filter(row => selected.includes(row.id)).reduce((n, row) => n + row.bytes, 0)
    readonly property bool ready: /^[ -~]{12,256}$/.test(secret.text) && repeat.text === secret.text
    readonly property string badKey: Array.from(secret.text).find(c => !/^[ -~]$/.test(c)) || ""
    readonly property int wordCount: secret.text.trim().split(/\s+/).filter(Boolean).length
    readonly property bool editing: page === "secret"
    readonly property bool fileCopy: operation === "copy"
    readonly property bool setup: operation === "setup"
    readonly property bool restoring: operation === "restore"
    readonly property bool makingCopy: operation === "clone" || fileCopy
    readonly property string overviewTitle: info.missing ? "Stick is out"
        : privateBoot ? "Nothing is kept" : title
    readonly property string overviewText: info.missing ? "Put the stick back."
        : local ? "Installed on a drive. Files stay here."
        : privateBoot ? "Files are in this computer’s memory. They go when you shut down."
        : info.saved ? (medium.name ? medium.name + ". " : "")
            + (info.encrypted ? "Saved and locked." : "Saved on this stick.")
        : info.live ? "This session is temporary. Copy what you need before you restart." : "Reading space…"
    readonly property string heading: ({
        overview: overviewTitle, room: info.freeLabel || "Make room", plan: restoring ? "Put a copy back" : "Set up saving",
        secret: "Choose a passphrase", working: restoring ? "Putting the copy back" : "Setting up", targets: "Where should the copy go?",
        copying: fileCopy ? "Copying your locked space" : "Copying and checking the stick",
        done: restoring ? "Copy restored and checked" : setup ? "Saving is ready" : makingCopy ? "Copy ready" : "Space cleared",
        failed: changed ? "Check the drive" : "Nothing was changed",
        review: "Review the copy", restart: "Close the locked space first"
    })[page] || ""
    readonly property string description: ({
        overview: overviewText, room: "Saving stops when it reaches 0. Choose what to clear.",
        plan: restoring ? "Adds the locked space from " + copyTo + " to this stick."
            : "Makes a locked space in the free part of this stick.", secret: "You type it each time the stick starts.",
        working: restoring ? "Keep both drives connected while the copy is written and checked."
            : "About 2 minutes. Keep the stick in.", copying: copyTo,
        targets: "It needs " + size(medium.locked || 0) + " on another drive.",
        done: restoring ? "Restart and choose My desk. Use the passphrase from the backup."
            : setup ? "Restart and choose My desk. Type your passphrase once. From then on, everything stays." : note,
        failed: note, review: plan.text || "",
        restart: "Restart into Leave no trace, then open This stick and choose Make a copy. The saved space must stay locked."
    })[page] || ""

    function size(bytes) { return stickStorage.size(bytes || 0) }
    function transferSize() {
        const total = plan.size || 0
        const gb = total / 1e9
        if (gb >= 1) return Number((gb * percent / 100).toFixed(1)) + " of " + (plan.amount || "")
        return size(total * percent / 100) + " of " + (plan.amount || "")
    }
    function resetSecrets() {
        secret.erase()
        repeat.erase()
    }
    function openSetup() {
        show()
        raise()
        requestActivate()
    }
    function cancel() {
        if (writing) return
        if (question) question.finish()
        destination.close()
        backup.close()
        stickStorage.dismiss()
        resetSecrets()
        plan = {}
        selected = []
        items = []
        operation = note = ""
        changed = false
        page = "overview"
    }
    function refresh() {
        if (writing || checking || page !== "overview") return
        Kit.Theme.call("State", ["stick"], data => {
            if (!root.visible || root.page !== "overview") return
            if (data.ok === false) { root.fail(data.message); return }
            root.info = data
            if (data.live && data.saved && data.low) root.prepare("room")
        })
        Kit.Theme.act("stick", "usage", {}, data => {
            root.folders = data.folders || []
            if (!root.folders.length && root.page === "overview") root.note = data.message || data.text || ""
        })
    }
    onVisibleChanged: {
        if (visible) checkLink()
        if (!visible) { cancel(); return }
        if (!writing) { info = {}; folders = []; refresh() }
    }
    onPageChanged: view.contentY = 0
    function prepare(action, target = "") {
        if (writing || checking) return
        checking = true
        changed = false
        operation = action
        note = ["targets", "room"].includes(action) ? "Checking space…" : "Approve the storage check to see the plan."
        stickStorage.prepare(action, target)
    }
    function fail(message) {
        if (question) question.finish()
        resetSecrets()
        note = message
        page = "failed"
    }
    function begin(action) {
        operation = action
        writing = true
        changed = true
        stage = 1
        percent = 0
        started = Date.now()
        rates = []
        remaining = ""
        note = ""
    }
    function confirmPlan() {
        const clone = operation === "clone"
        ask({title: clone ? "Erase the other stick?" : restoring ? "Put the copy back?" : "Set up saving?",
             glyph: "usb", tone: clone ? "stop" : "warn",
             text: plan.text, field: "Type " + plan.name + " to continue", match: plan.name,
             actions: [{id: "back", title: "Cancel"}, {id: "proceed", title: clone ? "Erase and copy" : restoring ? "Put back" : "Set up", kind: "main"}]},
            (id, name) => {
                if (id !== "proceed") {
                    if (clone) { root.cancel(); root.prepare("targets") }
                    return
                }
                root.begin(root.operation)
                if (clone) {
                    root.page = "copying"
                    root.copyTo = "To " + root.plan.name + ". Keep both sticks in."
                    stickStorage.clone(name)
                } else {
                    root.page = "working"
                    if (root.restoring) stickStorage.restore(name)
                    else stickStorage.create(name, secret.text, repeat.text)
                    root.resetSecrets()
                }
            })
    }
    function cleanup() {
        const labels = items.filter(row => selected.includes(row.id)).map(row => row.name)
        ask({title: "Permanently clear " + size(freeing) + "?", tone: "stop", glyph: "trash",
             text: labels.join(", ") + ". You cannot undo this.",
             actions: [{id: "back", title: "Cancel"}, {id: "clear", title: "Clear files", kind: "stop"}]},
            id => {
                if (id !== "clear") return
                root.begin("room")
                stickStorage.clear(root.selected)
            })
    }
    function open(what) {
        if (!stickStorage.open(what)) { fail("Could not open " + what + "."); return }
        if (what === "passphrase") note = "In Disks, select the locked space and choose Change Passphrase from the gear menu."
    }
    Qml.Connections {
        target: stickStorage
        function onReviewed(data) {
            root.checking = false
            root.plan = data
            root.note = ""
            if (data.action === "setup" || data.action === "restore") root.page = "plan"
            else if (data.action === "clone") {
                root.page = "review"
                root.confirmPlan()
            } else destination.open()
        }
        function onChoices(kind, rows) {
            root.checking = false
            root.note = ""
            root.items = rows
            root.selected = rows.filter(row => row.id === "cache" && row.bytes).map(row => row.id)
            root.page = kind
        }
        function onStage(value) { root.stage = value }
        function onProgress(value) {
            root.percent = value
            const seconds = (Date.now() - root.started) / 1000
            if (value > 0) {
                root.rates = root.rates.slice(-3).concat([seconds / value])
                const steady = root.rates.length === 4 && Math.max(...root.rates) <= 1.25 * Math.min(...root.rates)
                const minutes = Math.ceil(seconds * (100 - value) / value / 60)
                root.remaining = seconds >= 10 && steady
                    ? "About " + minutes + (minutes === 1 ? " minute left" : " minutes left") : ""
            }
            if (value === 100) root.remaining = "Finishing…"
        }
        function onFinished(ok, message) {
            root.checking = root.writing = false
            if (ok) {
                root.note = message
                root.page = "done"
            } else if (root.visible && root.operation) root.fail(message)
            else if (root.visible) root.refresh()
        }
    }
    FileDialog {
        id: backup
        title: "Choose an encrypted backup"
        fileMode: FileDialog.OpenFile
        nameFilters: ["Encrypted partition (*.img)", "All files (*)"]
        onAccepted: {
            const path = desk.localPath(selectedFile)
            root.copyTo = path.split("/").pop()
            root.prepare("restore", path)
        }
    }
    FileDialog {
        id: destination
        title: "Save an encrypted copy on another drive"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "img"
        nameFilters: ["Encrypted partition (*.img)"]
        onRejected: if (root.fileCopy) root.cancel()
        onAccepted: {
            if (root.plan.action !== "copy") return
            root.begin("copy")
            root.copyTo = "To " + desk.localPath(selectedFile)
            root.page = "copying"
            stickStorage.save(selectedFile)
        }
    }

    component Line: Text {
        Layout.fillWidth: true
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        lineHeightMode: Text.FixedHeight
        lineHeight: font.pixelSize + (font.pixelSize === Kit.Theme.title ? 6 : font.pixelSize === Kit.Theme.body ? 5 : 4)
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    component Bar: Rectangle {
        property real portion
        property color ink: Kit.Theme.accentBase
        Layout.fillWidth: true
        radius: 3
        implicitHeight: 6
        color: Kit.Theme.lineStrong
        Rectangle {
            height: parent.height
            radius: parent.radius
            width: parent.width * Math.min(1, Math.max(0, parent.portion))
            color: parent.ink
        }
    }
    component Secret: Kit.Field {
        id: input
        Layout.fillWidth: true
        required property string label
        Accessible.name: label
        maximumLength: 256
        passwordCharacter: "•"
        rightPadding: 38
        echoMode: reveal.down ? TextInput.Normal : TextInput.Password
        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhHiddenText
        function erase() { clear(); deselect() }
        Kit.Button {
            id: reveal
            kind: "icon"
            glyph: down ? "eye-slash" : "eye"
            Accessible.name: "Hold to show " + input.label
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            width: 34
        }
    }

    Flickable {
        id: view
        x: 12
        y: 20
        width: root.width - 24
        height: root.height - 38
        contentWidth: width
        contentHeight: content.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ColumnLayout {
            id: content
            x: 12
            width: view.width - 24
            spacing: 16
            ColumnLayout {
                spacing: root.complete ? 16 : 3
                RowLayout {
                    spacing: 8
                    Kit.Icon {
                        visible: root.complete
                        name: root.page === "done" ? "check" : "warning"
                        tint: root.page === "done" ? Kit.Theme.stateOk : Kit.Theme.stateWarn
                        edge: 18
                    }
                    Line {
                        text: root.heading
                        color: Kit.Theme.textPrimary
                        font.pixelSize: Kit.Theme.title
                        font.weight: Font.DemiBold
                    }
                }
                Line { text: root.description; font.pixelSize: Kit.Theme.body }
            }
            ColumnLayout {
                visible: (root.page === "overview" || root.warning) && !!root.info.total
                spacing: 8
                RowLayout {
                    Line {
                        color: Kit.Theme.textPrimary
                        text: root.privateBoot ? (root.info.usage || "").replace(" used", " of memory used")
                                              : root.info.usage || ""
                    }
                    Line { Layout.fillWidth: false; text: root.size(root.info.free) + (root.privateBoot ? "" : " free") }
                }
                Bar {
                    portion: root.info.total ? root.info.used / root.info.total : 0
                    ink: !!root.info.low && root.info.saved ? Kit.Theme.stateWarn : Kit.Theme.accentBase
                }
            }
            ColumnLayout {
                visible: root.page === "overview" && !!root.info.saved && root.folders.length > 0
                spacing: 10
                Repeater {
                    model: root.folders
                    RowLayout {
                        required property var modelData
                        spacing: 10
                        Line {
                            Layout.preferredWidth: Kit.Theme.grow(120)
                            Layout.fillWidth: false
                            text: parent.modelData.name
                            maximumLineCount: 1
                            elide: Text.ElideMiddle
                            color: Kit.Theme.textPrimary
                        }
                        Bar {
                            implicitHeight: 4
                            portion: root.info.used ? parent.modelData.bytes / root.info.used : 0
                        }
                        Line {
                            Layout.preferredWidth: Kit.Theme.grow(60)
                            Layout.fillWidth: false
                            horizontalAlignment: Text.AlignRight
                            font.pixelSize: Kit.Theme.caption
                            text: parent.modelData.bytes >= 1e8 && parent.modelData.bytes < 1e9 && root.info.total >= 1e9
                                ? (parent.modelData.bytes / 1e9).toFixed(1) + " GB" : root.size(parent.modelData.bytes)
                        }
                    }
                }
            }
            Line {
                visible: root.page === "overview" && root.privateBoot && !root.info.missing
                text: root.linked ? "To keep something, copy it to another drive or to your phone." : "To keep something, copy it to another drive."
            }
            RowLayout {
                visible: root.page === "overview" && !!root.info.live && !root.info.missing
                enabled: !root.checking
                spacing: 6
                Kit.Button { visible: root.privateBoot; text: "Open Files"; onClicked: root.open("files") }
                Kit.Button { visible: root.privateBoot && root.linked; text: "Send to phone"; onClicked: root.sendFiles() }
                Kit.Button {
                    visible: root.allowed && !root.locked && (!root.privateBoot || !!root.medium.total)
                    text: "Set up saving"
                    kind: "primary"
                    onClicked: root.prepare("setup")
                }
                Kit.Button {
                    visible: root.allowed && !root.locked && !!root.medium.total
                    text: "Put a copy back"
                    onClicked: backup.open()
                }
                Kit.Button {
                    visible: root.locked || !!root.info.encrypted
                    text: "Make a copy"
                    kind: "primary"
                    onClicked: root.locked ? root.prepare("targets") : root.page = "restart"
                }
                Kit.Button {
                    visible: !!root.info.encrypted
                    text: "Change passphrase"
                    onClicked: root.open("passphrase")
                }
                Kit.Button { visible: !!root.info.saved; text: "Make room"; onClicked: root.prepare("room") }
            }
            Rectangle {
                visible: root.warning
                Layout.fillWidth: true
                implicitHeight: cleanupRows.implicitHeight + 8
                radius: 10
                color: Kit.Theme.surfaceRaised
                Column {
                    id: cleanupRows
                    x: 12
                    y: 4
                    width: parent.width - 24
                    Repeater {
                        model: root.warning ? root.items : []
                        RowLayout {
                            required property var modelData
                            width: cleanupRows.width
                            height: Kit.Theme.grow(34)
                            spacing: 10
                            Kit.Tick {
                                id: box
                                Layout.preferredWidth: 16
                                Accessible.name: parent.modelData.name
                                enabled: !root.writing && !!parent.modelData.bytes
                                checked: root.selected.includes(parent.modelData.id)
                                onClicked: {
                                    const key = parent.modelData.id
                                    root.selected = checked ? root.selected.concat([key]) : root.selected.filter(id => id !== key)
                                }
                            }
                            Line {
                                text: parent.modelData.name
                                color: box.enabled ? Kit.Theme.textPrimary : Kit.Theme.textTertiary
                                TapHandler { enabled: box.enabled; onTapped: box.click() }
                            }
                            Line { Layout.fillWidth: false; font.pixelSize: Kit.Theme.caption; text: parent.modelData.size }
                        }
                    }
                }
            }
            RowLayout {
                visible: root.warning
                enabled: !root.writing
                spacing: 6
                Kit.Button {
                    kind: "primary"
                    text: root.freeing ? "Clear " + root.size(root.freeing) : "Clear"
                    enabled: root.freeing > 0
                    onClicked: root.cleanup()
                }
                Kit.Button { text: "See all files"; onClicked: root.open("files") }
                Kit.Button { text: "Back"; onClicked: root.cancel() }
            }
            Rectangle {
                visible: root.page === "plan"
                Layout.fillWidth: true
                implicitHeight: overview.implicitHeight + 28
                radius: 10
                color: Kit.Theme.surfaceRaised
                ColumnLayout {
                    id: overview
                    x: 16
                    y: 14
                    width: parent.width - 32
                    spacing: 10
                    RowLayout {
                        spacing: 8
                        Kit.Icon { name: "usb"; tint: Kit.Theme.textSecondary }
                        ColumnLayout {
                            spacing: 1
                            Line {
                                text: root.plan.device || ""
                                font.weight: Font.Medium
                                font.pixelSize: Kit.Theme.body
                                color: Kit.Theme.textPrimary
                            }
                            Line { text: "The stick this desk is running from"; font.pixelSize: Kit.Theme.caption }
                        }
                    }
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 14
                        radius: 3
                        color: Kit.Theme.lineStrong
                        Rectangle {
                            anchors.right: parent.right
                            height: parent.height
                            width: root.plan.total ? parent.width * root.plan.size / root.plan.total : 0
                            color: Kit.Theme.accentBase
                            radius: 3
                        }
                    }
                    RowLayout {
                        Line { text: "The desk, " + (root.plan.image || ""); font.pixelSize: Kit.Theme.caption }
                        Line {
                            text: "Your locked space, " + (root.plan.amount || "")
                            font.pixelSize: Kit.Theme.caption
                            horizontalAlignment: Text.AlignRight
                            color: Kit.Theme.textPrimary
                        }
                    }
                }
            }
            Line { visible: root.page === "plan"; text: root.restoring ? "Keeps the backup file and the desktop. Use the original passphrase when you restart." : "Nothing on this computer’s own drives is touched." }
            RowLayout {
                visible: root.page === "plan"
                spacing: 6
                Item { Layout.fillWidth: true }
                Kit.Button { text: "Cancel"; onClicked: root.cancel() }
                Kit.Button {
                    text: root.restoring ? "Review" : "Choose a passphrase"
                    kind: "primary"
                    onClicked: {
                        if (root.restoring) root.confirmPlan()
                        else { root.page = "secret"; secret.forceActiveFocus() }
                    }
                }
            }
            ColumnLayout {
                visible: root.editing
                spacing: 6
                Line { text: "Passphrase"; color: Kit.Theme.textPrimary; font.weight: Font.Medium }
                Secret {
                    id: secret
                    label: "Passphrase"
                    objectName: "stickSecret"
                    onAccepted: if (!root.badKey) repeat.forceActiveFocus()
                }
                Line {
                    color: root.badKey ? Kit.Theme.stateWarn : secret.length >= 12 ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                    text: root.badKey ? "“" + root.badKey + "” can’t be typed when the stick starts. Use English letters, numbers and signs."
                        : secret.length < 12 ? "Use 12 to 256 English letters, numbers and signs."
                        : (root.wordCount >= 4 && secret.length >= 20 ? "Good. " : "")
                          + root.wordCount + (root.wordCount === 1 ? " word, " : " words, ") + secret.length + " characters."
                }
            }
            ColumnLayout {
                visible: root.editing && !root.badKey
                spacing: 6
                Line { text: "Again"; color: Kit.Theme.textPrimary; font.weight: Font.Medium }
                Secret { id: repeat; label: "Again"; objectName: "stickRepeat" }
                Line {
                    visible: repeat.length > 0
                    color: root.ready ? Kit.Theme.stateOk : Kit.Theme.stateWarn
                    text: root.ready ? "The passphrases match." : "Not the same yet."
                }
            }
            RowLayout {
                visible: root.editing && !root.badKey
                spacing: 8
                Kit.Icon { name: "info"; edge: 14; tint: Kit.Theme.textSecondary }
                Line { text: "There is no reset. Write it down and keep it away from the stick." }
            }
            RowLayout {
                visible: root.editing
                spacing: 6
                Item { Layout.fillWidth: true }
                Kit.Button { text: "Back"; onClicked: { root.resetSecrets(); root.page = "plan" } }
                Kit.Button {
                    text: "Set up"
                    kind: root.ready ? "primary" : "quiet"
                    enabled: root.ready
                    onClicked: root.confirmPlan()
                }
            }
            Column {
                visible: root.page === "working"
                Layout.fillWidth: true
                Repeater {
                    model: root.restoring ? ["Ask for admin", "Make space after the desk", "Write the backup", "Read it back and check it"]
                                          : ["Ask for admin", "Make the locked space", "Lock it with your passphrase", "Check that it opens"]
                    RowLayout {
                        id: stepRow
                        required property int index
                        required property string modelData
                        width: parent.width
                        height: Kit.Theme.grow(32)
                        spacing: 12
                        Item {
                            implicitWidth: 16
                            implicitHeight: 16
                            Kit.Icon {
                                visible: stepRow.index < root.stage
                                anchors.centerIn: parent
                                name: "check"
                                tint: Kit.Theme.stateOk
                                edge: 14
                            }
                            Rectangle {
                                visible: stepRow.index >= root.stage
                                anchors.centerIn: parent
                                width: 8
                                height: 8
                                radius: 4
                                color: stepRow.index === root.stage ? Kit.Theme.accentBase : Kit.Theme.lineStrong
                            }
                        }
                        Line {
                            text: stepRow.modelData
                            font.pixelSize: Kit.Theme.body
                            color: stepRow.index > root.stage ? Kit.Theme.textTertiary : Kit.Theme.textPrimary
                        }
                        Line {
                            Layout.fillWidth: false
                            visible: stepRow.index === 1
                            text: root.plan.amount || ""
                        }
                    }
                }
            }
            ColumnLayout {
                visible: root.page === "targets"
                spacing: 6
                Repeater {
                    model: root.page === "targets" ? root.items : []
                    Kit.Button {
                        id: drive
                        required property var modelData
                        readonly property bool same: modelData.path === root.medium.disk
                        readonly property string reason: same ? "A copy on the same stick would not help"
                            : modelData.size < (modelData.folder ? root.medium.locked : root.medium.required) ? "Too small" : modelData.reason || ""
                        Layout.fillWidth: true
                        implicitHeight: Kit.Theme.grow(53)
                        padding: 10
                        leftPadding: 16
                        rightPadding: 16
                        enabled: !reason && !root.checking
                        text: same ? "This stick" : modelData.name
                        Accessible.description: reason || modelData.path
                        background: Rectangle {
                            radius: 10
                            color: drive.reason ? Qt.alpha(Kit.Theme.surfaceRaised, .6) : drive.marked ? Kit.Theme.accentSoft
                                : drive.lit ? Kit.Theme.surfaceHover : Kit.Theme.surfaceRaised
                        }
                        onClicked: {
                            if (modelData.folder) {
                                destination.currentFolder = modelData.folder
                                root.prepare("copy")
                            } else root.prepare("clone", modelData.path)
                        }
                        contentItem: RowLayout {
                            spacing: 8
                            Kit.Icon { name: drive.modelData.folder ? "hard-drives" : "usb"; tint: drive.reason ? Kit.Theme.textTertiary : Kit.Theme.textSecondary }
                            ColumnLayout {
                                spacing: 1
                                Line { text: drive.text; font.pixelSize: Kit.Theme.body; color: drive.ink }
                                Line { text: drive.reason || drive.modelData.amount || drive.modelData.path; font.pixelSize: Kit.Theme.caption }
                            }
                            Line { visible: !drive.reason; Layout.fillWidth: false; text: "Choose"; color: Kit.Theme.textPrimary }
                        }
                    }
                }
                RowLayout {
                    visible: !root.items.some(row => row.folder && row.path !== root.medium.disk && row.size >= root.medium.locked)
                    enabled: !root.checking
                    spacing: 6
                    Kit.Button { text: "Save a file"; kind: "primary"; onClicked: root.prepare("copy") }
                    Kit.Button { text: "Check again"; onClicked: root.prepare("targets") }
                    Kit.Button { text: "Back"; onClicked: root.cancel() }
                }
            }
            ColumnLayout {
                visible: root.page === "copying"
                spacing: 8
                Bar { portion: root.percent / 100 }
                RowLayout {
                    Line {
                        text: root.fileCopy ? root.transferSize()
                                            : root.percent + "%"
                        color: Kit.Theme.textPrimary
                    }
                    Line { text: root.remaining; horizontalAlignment: Text.AlignRight }
                }
            }
            RowLayout {
                visible: root.page === "copying" && root.fileCopy
                Line { text: "You can keep working. Stopping deletes the unfinished copy." }
                Kit.Button {
                    text: "Stop"
                    enabled: root.percent < 100
                    onClicked: stickStorage.stop()
                }
            }
            RowLayout {
                visible: root.complete || root.page === "restart"
                spacing: 6
                Kit.Button {
                    visible: root.page === "restart" || (root.page === "done" && (root.setup || root.restoring))
                    kind: "primary"
                    text: "Restart now"
                    onClicked: root.open("restart")
                }
                Kit.Button {
                    visible: root.page === "failed"
                    kind: "primary"
                    text: root.operation === "clone" || root.setup ? "Choose another stick" : "Review again"
                    onClicked: {
                        if (root.setup) { root.open("make"); return }
                        const again = root.operation === "clone"
                        root.cancel()
                        if (again) root.prepare("targets")
                        else root.refresh()
                    }
                }
                Kit.Button { visible: root.page === "failed"; text: "Open the manual"; onClicked: root.open("manual") }
                Kit.Button {
                    visible: root.page !== "failed"
                    text: root.page === "restart" || root.setup || root.restoring ? "Later" : "Done"
                    onClicked: root.hide()
                }
            }
            Line { visible: !root.complete && !!root.note; text: root.note }
        }
    }
}
