pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Effects
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: current.paired ? current.name : "Pair a phone"
    width: Math.min(860 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(610 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(640, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(380, screen.desktopAvailableHeight - 48)
    property var info: ({devices: [], desk: "", main: "", picture: ""})
    property string selected: ""
    property string forgetId: ""
    property string note: ""
    property bool failed: false
    property bool busy: false
    property bool choosing: false
    property int revision: 0
    readonly property var current: info.devices.find(d => d.id === selected) || ({permissions: {}, links: []})
    readonly property bool canSend: !!(current.reachable && current.paired && current.permissions.files)
    readonly property var switches: [
        ["input", "keyboard", "Trackpad and typing", "Control the desk from your phone"],
        ["clipboard", "arrows-left-right", "Share what I copy", "Both ways, including typed words"],
        ["files", "folder", "Files", "Send and receive files"],
        ["notices", "bell", "Notices", "Show desk notices on the phone"],
        ["microphone", "microphone", "Be my microphone", "Dictate with SayDraft"],
        ["commands", "device-mobile", "Quick commands", "Lock, arrange, ring and more"]
    ]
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
        pick("")
        choosing = true
        show()
        raise()
        requestActivate()
        change("refresh", {})
    }
    function refresh() {
        const version = ++revision
        Kit.Theme.call("State", ["phone"], function(data) {
            if (version !== root.revision) return
            if (data.ok === false) {
                root.info = {devices: [], desk: "", main: "", picture: ""}
                root.failed = true
                root.note = data.message
                return
            }
            root.info = data
            const incoming = data.devices.find(d => d.request)
            if (!root.current.id || (!root.current.paired && !root.current.request && incoming)) {
                root.selected = incoming ? incoming.id : root.choosing ? "" : data.main
                root.forgetId = ""
            }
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

    Rectangle {
        id: side
        width: Math.min(root.width * 0.42, 288 * Kit.Theme.scale)
        height: parent.height
        color: Kit.Theme.surfaceSidebar
        Flickable {
            anchors.fill: parent
            anchors.margins: 18
            clip: true
            contentHeight: status.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: C.ScrollBar {}
            ColumnLayout {
                id: status
                width: parent.width
                spacing: 10
                y: Math.max(0, (side.height - 36 - implicitHeight) / 2)
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 106
                    Layout.preferredHeight: 204
                    color: Kit.Theme.surfaceRaised
                    radius: 16
                    Image {
                        id: wallpaper
                        anchors.fill: parent
                        source: root.info.picture
                        sourceSize.width: 480
                        fillMode: Image.PreserveAspectCrop
                        // The software renderer has no shaders. Show the picture with square corners there.
                        layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software
                        layer.effect: MultiEffect { maskEnabled: true; maskSource: shape }
                    }
                    Rectangle {
                        id: shape
                        anchors.fill: parent
                        radius: 16
                        visible: false
                        layer.enabled: true
                    }
                    Text {
                        property date time: new Date()
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 26
                        text: Qt.formatTime(time, "hh:mm")
                        font.family: Kit.Theme.family
                        font.pixelSize: 20
                        font.weight: Font.DemiBold
                        // White suits the phone's picture. Without one, the clock sits on the theme's surface.
                        color: wallpaper.status === Image.Ready ? "white" : Kit.Theme.textPrimary
                        style: wallpaper.status === Image.Ready ? Text.Raised : Text.Normal
                        styleColor: "black"
                        Timer { interval: 10000; running: root.visible; repeat: true; onTriggered: parent.time = new Date() }
                    }
                }
                Label {
                    horizontalAlignment: Text.AlignHCenter
                    font.weight: Font.DemiBold
                    text: root.current.name || root.info.desk || "This desk"
                }
                Detail {
                    horizontalAlignment: Text.AlignHCenter
                    text: !root.selected ? "Choose this desk on your phone" : root.link(root.current)
                        + (root.current.battery == null ? "" : " · " + root.current.battery + "%")
                        + (root.current.charging ? " · Charging" : "")
                }
                Repeater {
                    model: root.current.paired ? root.switches : []
                    delegate: RowLayout {
                        id: permission
                        required property var modelData
                        readonly property string key: modelData[0]
                        readonly property bool available: typeof root.current.permissions[key] === "boolean"
                        Layout.fillWidth: true
                        spacing: 9
                        Kit.Icon { name: permission.modelData[1]; tint: Kit.Theme.accentBase }
                        ColumnLayout {
                            spacing: 2
                            Label { text: permission.modelData[2] }
                            Detail {
                                font.pixelSize: Kit.Theme.caption
                                text: permission.available ? permission.modelData[3] : "Unavailable on this link"
                            }
                        }
                        Kit.Switch {
                            enabled: permission.available && !root.busy
                            Accessible.name: permission.modelData[2]
                            checked: !!root.current.permissions[permission.key]
                            onToggled: root.change("permission", {id: root.selected, name: permission.key, enabled: checked})
                        }
                    }
                }
            }
        }
    }

    Flickable {
        anchors.left: side.right
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        clip: true
        contentHeight: body.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: C.ScrollBar {}
        ColumnLayout {
            id: body
            width: parent.width
            spacing: 14
            Title { text: root.current.paired ? "Your phone" : "Pair a phone" }
            Detail {
                text: "This desk: " + (root.info.desk || "Looking…") + (root.info.bluetooth === false ? " · Bluetooth unavailable" : "")
            }
            Detail {
                visible: !root.current.paired && !root.current.request
                text: "Open KDE Connect on your phone. Use the same Wi-Fi or pair the devices in Bluetooth settings first."
            }
            Rectangle {
                visible: !!root.current.request
                Layout.fillWidth: true
                implicitHeight: compare.implicitHeight + 28
                color: Kit.Theme.accentSoft
                radius: 10
                ColumnLayout {
                    id: compare
                    anchors.centerIn: parent
                    width: parent.width - 28
                    spacing: 10
                    Label { text: "Check the code on " + root.current.name + " and on this desk." }
                    Title {
                        font.family: Kit.Theme.mono
                        font.pixelSize: Math.round(29 * Kit.Theme.scale)
                        text: root.current.code || "Waiting…"
                    }
                    RowLayout {
                        enabled: !root.busy
                        Kit.Button {
                            text: "They match"
                            kind: "primary"
                            enabled: !!root.current.code
                            onClicked: root.change("accept", {id: root.selected, code: root.current.code})
                        }
                        Kit.Button {
                            text: "They don't"
                            onClicked: root.change("reject", {id: root.selected, code: root.current.code})
                        }
                    }
                }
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
                RowLayout {
                    enabled: !root.busy
                    Kit.Button {
                        text: "Arrivals"
                        glyph: "file-text"
                        onClicked: Kit.Theme.call("Toggle", ["arrivals"])
                    }
                    Kit.Button {
                        text: root.forgetId ? "Confirm forget" : "Forget phone"
                        kind: "stop"
                        onClicked: {
                            if (root.forgetId === root.selected) root.change("forget", {id: root.selected})
                            else root.forgetId = root.selected
                        }
                    }
                    Kit.Button { text: "Cancel"; visible: !!root.forgetId; onClicked: root.forgetId = "" }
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
                    text: "Look again"
                    enabled: !root.busy
                    glyph: "arrows-clockwise"
                    onClicked: root.change("refresh", {})
                }
            }
            Detail { visible: !root.info.devices.length; text: "No phones found yet." }
            Repeater {
                model: root.info.devices
                delegate: Kit.Row {
                    required property var modelData
                    Layout.fillWidth: true
                    surface: Kit.Theme.surfaceRaised
                    glyph: "device-mobile"
                    text: modelData.name
                    detail: (modelData.main ? "Main phone · " : modelData.paired ? "Paired · " : "") + root.link(modelData)
                    hint: modelData.request ? "Check code" : modelData.paired ? "" : "Pair"
                    selected: root.selected === modelData.id
                    enabled: !root.busy && (modelData.paired || modelData.reachable)
                    onClicked: {
                        root.pick(modelData.id)
                        if (!modelData.paired && !modelData.request) root.change("pair", {id: modelData.id})
                    }
                }
            }
        }
    }
}
