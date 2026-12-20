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
    width: Math.min((pairing ? 852 : 1080) * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min((pairing ? setup.preferredHeight : 628) * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(640, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(pairing ? 226 : 380, screen.desktopAvailableHeight - 48)
    property var info: ({devices: [], desk: "", main: "", picture: ""})
    property string selected: ""
    property string forgetId: ""
    escapeCloses: !forgetId
    Q.Shortcut {
        sequence: "Escape"
        enabled: root.visible && !!root.forgetId
        onActivated: root.forgetId = ""
    }
    property string note: ""
    property bool failed: false
    property bool busy: false
    property bool choosing: false
    property int revision: 0
    readonly property var current: info.devices.find(d => d.id === selected) || ({permissions: {}, links: []})
    readonly property bool canSend: !!(current.reachable && current.paired && current.permissions.files)
    readonly property var switches: [
        ["input", "keyboard", "Trackpad and keyboard", "Open on the phone"],
        ["microphone", "microphone", "Be my microphone", "For SayDraft and recordings"],
        ["clipboard", "arrows-clockwise", "Share what I copy", "Both ways"],
        ["files", "folder", "Files", "Send and receive files"],
        ["notices", "bell", "Notices", noticeDetail],
        ["commands", "device-mobile", "Quick commands", "Lock, arrange, ring and more"]
    ]
    readonly property string noticeDetail: current.noticeDirections?.length === 1
        ? (current.noticeDirections[0] === "send" ? "From the desk" : "From the phone") : "Both ways"
    function link(d) {
        if (!d.reachable) return "Offline"
        return d.links.length === 2 ? "Wi-Fi and Bluetooth" :
            d.links.includes("lan") ? "Wi-Fi" : d.links.includes("bluetooth") ? "Bluetooth" : "Connected"
    }
    function pick(id) {
        selected = id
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
    Rectangle {
        id: side
        visible: !root.pairing
        width: Math.min(root.width * 0.42, 280 * Kit.Theme.scale)
        height: parent.height
        color: Kit.Theme.surfaceSidebar
        Flickable {
            anchors.fill: parent
            anchors.margins: 20
            clip: true
            contentHeight: status.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: status
                width: parent.width
                spacing: 10
                y: root.current.paired ? 2 : Math.max(0, (side.height - 40 - implicitHeight) / 2)
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 132
                    Layout.preferredHeight: 272
                    Layout.bottomMargin: 6
                    color: Kit.Theme.surfaceRaised
                    Image {
                        id: wallpaper
                        anchors.fill: parent
                        source: root.info.picture || ""
                        sourceSize.width: 480
                        fillMode: Image.PreserveAspectCrop
                    }
                    // A flat dim, as a lock screen has, so the white clock reads on light pictures too.
                    Rectangle {
                        anchors.fill: parent
                        color: "black"
                        opacity: wallpaper.status === Image.Ready ? .18 : 0
                    }
                    // Rounds the phone at 22 without shaders: a ring in the column's own colour, wide
                    // enough that its outer curve still covers the picture's square corners.
                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: -12
                        radius: 34
                        color: "transparent"
                        border.width: 12
                        border.color: Kit.Theme.surfaceSidebar
                    }
                    Column {
                        property date time: new Date()
                        id: clock
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 34
                        spacing: 4
                        // White suits the phone's picture. Without one, the clock sits on the theme's surface.
                        readonly property color ink: wallpaper.status === Image.Ready ? "white" : Kit.Theme.textPrimary
                        Timer { interval: 10000; running: root.visible; repeat: true; onTriggered: clock.time = new Date() }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: Qt.formatTime(clock.time, "hh:mm")
                            font.family: Kit.Theme.family
                            font.pixelSize: 20
                            font.weight: Font.DemiBold
                            color: clock.ink
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: Qt.formatDate(clock.time, "ddd d MMM")
                            font.family: Kit.Theme.family
                            font.pixelSize: Kit.Theme.caption
                            color: clock.ink
                        }
                    }
                }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 6
                    Rectangle {
                        visible: !!root.current.paired
                        implicitWidth: 6
                        implicitHeight: 6
                        radius: 3
                        color: root.current.reachable ? Kit.Theme.stateOk : Kit.Theme.textTertiary
                    }
                    Text {
                        text: !root.current.paired ? (root.info.desk || "This desk")
                            : (root.current.reachable ? "Here" : "Away")
                              + (root.current.battery == null ? "" : ", " + root.current.battery + "%")
                              + (root.current.charging ? ", charging" : "")
                        textFormat: Text.PlainText
                        font.family: Kit.Theme.family
                        font.pixelSize: Kit.Theme.label
                        color: Kit.Theme.textPrimary
                    }
                }
                Detail {
                    Layout.bottomMargin: 8
                    horizontalAlignment: Text.AlignHCenter
                    font.pixelSize: Kit.Theme.caption
                    text: !root.selected || !root.current.paired ? "Choose this desk on your phone"
                        : !root.current.reachable ? "Offline"
                        : root.current.links.length === 2 ? "Linked over Bluetooth and Wi-Fi"
                        : "Linked over " + root.link(root.current)
                }
                Repeater {
                    model: root.current.paired ? root.switches : []
                    delegate: RowLayout {
                        id: permission
                        required property var modelData
                        readonly property string key: modelData[0]
                        readonly property bool available: typeof root.current.permissions[key] === "boolean"
                        Layout.fillWidth: true
                        spacing: 10
                        Kit.Icon { name: permission.modelData[1]; tint: Kit.Theme.textSecondary }
                        ColumnLayout {
                            spacing: 2
                            Label { text: permission.modelData[2]; font.pixelSize: Kit.Theme.label }
                            Detail {
                                font.pixelSize: Kit.Theme.caption
                                text: permission.available ? permission.modelData[3] : "Unavailable on this link"
                            }
                        }
                        Kit.Switch {
                            enabled: permission.available
                                working: root.busy
                            Accessible.name: permission.modelData[2]
                            checked: !!root.current.permissions[permission.key]
                            onAsked: on => root.change("permission", {id: root.selected, name: permission.key, enabled: on})
                        }
                    }
                }
            }
        }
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
                Kit.RowQuestion {
                    visible: !!root.forgetId && root.forgetId === root.selected
                    Layout.maximumWidth: body.width
                    words: "Forget " + (root.current.name || "this phone") + "?"
                    glyph: "device-mobile"
                    action: "Forget"
                    onAccepted: root.change("forget", {id: root.forgetId})
                    onKept: root.forgetId = ""
                }
                RowLayout {
                    visible: !root.forgetId
                    enabled: !root.busy
                    Kit.Button {
                        text: "Arrivals"
                        glyph: "file-text"
                        onClicked: Kit.Theme.call("Toggle", ["arrivals"])
                    }
                    Kit.Button {
                        text: "Forget phone"
                        kind: "stop"
                        onClicked: root.forgetId = root.selected
                    }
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
