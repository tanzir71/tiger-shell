pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Q
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    readonly property bool pairing: choosing || !current.paired
    title: pairing ? "Pair a phone" : current.name
    // Aurorae adds a 36 high title, 4 high bottom and 4 on each side.
    width: Math.min((pairing ? 852 : 1072) * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min((pairing ? setup.preferredHeight : 620) * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(640, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(pairing ? 226 : 380, screen.desktopAvailableHeight - 48)
    property var info: ({devices: [], desk: "", main: "", picture: ""})
    property string selected: ""
    property string forgetId: ""
    readonly property bool compact: width / Kit.Theme.scale < 980 || height / Kit.Theme.scale < 590
    property bool showPermissions: false
    readonly property var paired: info.devices.filter(d => d.paired)
    readonly property bool low: !!current.reachable && current.battery != null && current.battery <= 15 && !current.charging
    readonly property string lastTime: current.lastSeen?.time ? Qt.formatTime(new Date(current.lastSeen.time * 1000), "hh:mm") : ""
    readonly property string statusText: !current.reachable ? (lastTime ? "Away since " + lastTime : "Away")
        : "Near" + (current.battery == null ? "" : ", " + current.battery + "%") + (current.charging ? ", charging" : "")
    escapeCloses: !forgetId && !showPermissions
    Q.Shortcut {
        sequence: "Escape"
        enabled: root.visible && (!!root.forgetId || root.showPermissions)
        onActivated: if (root.forgetId) root.forgetId = ""; else root.showPermissions = false
    }
    property string note: ""
    property bool failed: false
    property bool busy: false
    property bool choosing: false
    property int revision: 0
    readonly property var current: info.devices.find(d => d.id === selected) || ({permissions: {}, links: []})
    readonly property bool canSend: !!(current.reachable && current.paired && current.permissions.files)
    readonly property var switches: [
        ["input", "keyboard", "Trackpad and keyboard", "Controls this desk"],
        ["microphone", "microphone", "Be my microphone", "For SayDraft and recordings"],
        ["clipboard", "copy", "Share what I copy", "Both ways"],
        ["files", "folder", "Send and receive files", "Into Downloads"],
        ["notices", "bell", "Notices", noticeDetail],
        ["commands", "lightning", "Quick commands", "Lock, arrange, ring"]
    ]
    readonly property string noticeDetail: current.noticeDirections?.length === 1
        ? (current.noticeDirections[0] === "send" ? "From the desk" : "From the phone") : "Both ways"
    function link(d) {
        if (!d.reachable) return "Offline"
        return d.links?.length === 2 ? "Bluetooth and Wi-Fi" :
            d.links?.includes("lan") ? "Wi-Fi" : d.links?.includes("bluetooth") ? "Bluetooth" : "Connected"
    }
    function pick(id) {
        selected = id
        showPermissions = false
        forgetId = ""
        note = ""
        choosing = false
    }
    function pair() {
        setup.reset()
        pick("")
        choosing = true
        show()
        raise()
        requestActivate()
        setup.look()
    }
    property bool chooseOnRefresh: false
    function chooseFiles() {
        setup.reset()
        chooseOnRefresh = true
        choosing = false
        if (visible) refresh()
        else show()
        raise()
        requestActivate()
    }
    function refresh() {
        const version = ++revision
        Kit.Theme.call("State", ["phone"], function(data) {
            if (version !== root.revision) return
            if (data.ok === false) {
                root.chooseOnRefresh = false
                root.info = {devices: [], desk: "", main: "", picture: ""}
                root.failed = true
                root.note = data.message
                return
            }
            root.info = data
            if (!root.current.paired) root.forgetId = ""
            if (root.chooseOnRefresh) {
                root.chooseOnRefresh = false
                root.pick(data.main)
                if (root.canSend) {
                    picker.recipient = data.main
                    picker.open()
                } else root.note = "Choose a connected phone with Files turned on."
                return
            }
            if (setup.sync(data)) return
            if (!root.current.id && !root.choosing)
                root.selected = data.main || data.devices.find(d => d.paired)?.id || ""
        })
    }
    function change(action, args) {
        if (busy) return
        busy = true
        failed = false
        note = ""
        forgetId = ""
        Kit.Theme.act("phone", action, args, function(data) {
            root.busy = false
            root.failed = !data.ok
            root.note = data.message
            root.refresh()
        })
    }
    function send(id, urls) {
        const paths = []
        for (const url of urls) {
            const value = url.toString()
            if (!value.startsWith("file:///")) {
                failed = true
                note = "Choose local files."
                return
            }
            paths.push(decodeURIComponent(value.slice(7)))
        }
        change("send", {id: id, files: paths})
    }
    onVisibleChanged: {
        if (visible) refresh()
        else {
            ++revision
            chooseOnRefresh = false
            setup.reset()
            pick("")
            info = {devices: [], desk: "", main: "", picture: ""}
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "phone" && root.visible) root.refresh()
        }
    }
    FileDialog {
        id: picker
        property string recipient
        title: "Send files to the phone"
        fileMode: FileDialog.OpenFiles
        onAccepted: root.send(recipient, selectedFiles)
    }
    component Label: Text {
        Layout.fillWidth: true
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        wrapMode: Text.Wrap
    }
    component Detail: Label {
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
    }
    component Title: Label {
        font.pixelSize: Kit.Theme.title
        font.weight: Font.DemiBold
    }

    PairPhone {
        id: setup
        host: root
        anchors.fill: parent
        visible: root.pairing
    }
    PhoneStatus {
        id: side
        host: root
        visible: !root.pairing && (!root.compact || root.showPermissions)
        width: !visible ? 0 : root.compact ? root.width : Math.round(268 * Kit.Theme.scale)
        height: root.height
    }
    Kit.Button {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: 14
        visible: root.compact && root.showPermissions && !root.pairing
        text: "Done"
        onClicked: root.showPermissions = false
    }
    Flickable {
        visible: !root.pairing
        anchors.left: side.right
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: root.current.paired ? 24 : 28
        clip: true
        contentHeight: body.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ColumnLayout {
            id: body
            width: parent.width
            spacing: 14
            Title { text: "Your phone" }
            Kit.Button {
                text: "What it may do"
                visible: root.compact
                onClicked: root.showPermissions = true
            }
            ColumnLayout {
                Layout.fillWidth: true
                visible: !!root.current.paired
                spacing: 12
                RowLayout {
                    Kit.Button {
                        text: "Ring phone"
                        glyph: "bell"
                        enabled: !root.busy && !!root.current.reachable && !!root.current.permissions.ring
                        onClicked: root.change("ring", {id: root.selected})
                    }
                    Kit.Button {
                        text: "Make main phone"
                        visible: !root.current.main
                        enabled: !root.busy
                        onClicked: root.change("main", {id: root.selected})
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: share.implicitHeight + 32
                    color: drop.containsDrag ? Kit.Theme.surfaceHover : Kit.Theme.accentSoft
                    radius: 10
                    DropArea {
                        id: drop
                        anchors.fill: parent
                        enabled: root.canSend && !root.busy
                        onDropped: function(event) {
                            if (event.hasUrls) root.send(root.selected, event.urls)
                        }
                    }
                    ColumnLayout {
                        id: share
                        anchors.centerIn: parent
                        width: parent.width - 24
                        spacing: 10
                        Label {
                            horizontalAlignment: Text.AlignHCenter
                            text: !root.current.reachable ? "Connect your phone to send files." :
                                root.canSend ? "Drop files here to send them to " + root.current.name + "." : "Turn on Files to send a copy."
                        }
                        Kit.Button {
                            Layout.alignment: Qt.AlignHCenter
                            text: "Choose files…"
                            glyph: "folder"
                            enabled: root.canSend && !root.busy
                            onClicked: { picker.recipient = root.selected; picker.open() }
                        }
                    }
                }
                Kit.Button {
                    text: "Arrivals"
                    glyph: "file-text"
                    onClicked: Kit.Theme.call("Toggle", ["arrivals"])
                }
            }
            Detail {
                visible: !!root.note
                text: root.note
                color: root.failed ? Kit.Theme.stateStop : Kit.Theme.textSecondary
            }
            RowLayout {
                Label { text: "Phones"; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                Kit.Button {
                    text: "Pair a phone"
                    enabled: !root.busy
                    onClicked: root.pair()
                }
            }
            Detail { visible: !root.info.devices.length; text: "No phones found yet." }
            Repeater {
                model: root.info.devices.filter(d => d.paired)
                delegate: Kit.Row {
                    required property var modelData
                    Layout.fillWidth: true
                    surface: Kit.Theme.surfaceRaised
                    glyph: "device-mobile"
                    text: modelData.name
                    detail: (modelData.main ? "Main phone · " : modelData.paired ? "Paired · " : "") + root.link(modelData)
                    selected: root.selected === modelData.id
                    enabled: !root.busy
                    onClicked: root.pick(modelData.id)
                }
            }
        }
    }
}
