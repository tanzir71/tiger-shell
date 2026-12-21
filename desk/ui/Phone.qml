pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Q
import QtQml as Qml
import QtQuick.Dialogs
import "kit" as Kit

Kit.Window {
    id: root
    readonly property var arrivals: tabs.arrivalsPanel
    property bool arrivalsOnly: false
    property bool preferences: false
    readonly property bool linked: info.link !== false
    readonly property bool welcome: !linked && !info.pairedOnce && !arrivalsOnly && !preferences
    readonly property bool off: !linked && !arrivalsOnly && !welcome
    readonly property bool pairing: welcome || (!preferences && !off && (choosing || (!current.paired && !arrivalsOnly)))
    title: pairing ? "Pair a phone" : off ? "Phone" : current.name || "Arrivals"
    // Aurorae adds a 36 high title, 4 high bottom and 4 on each side.
    width: Math.min((pairing ? 852 : 1072) * Kit.Theme.scale, screen.desktopAvailableWidth - (pairing ? 64 : 72))
    height: Math.min((welcome ? 296 : pairing ? setup.preferredHeight : 620) * Kit.Theme.scale,
                     screen.desktopAvailableHeight - 48, screen.height - (pairing ? 48 : 132))
    minimumWidth: Math.min(640, screen.desktopAvailableWidth - 64)
    minimumHeight: Math.min(pairing ? 226 : 380, screen.desktopAvailableHeight - 48)
    property var info: ({devices: [], desk: "", main: "", picture: ""})
    property string selected: ""
    property string forgetId: ""
    property bool compact: width / Kit.Theme.scale < 980 || height / Kit.Theme.scale < 590
    property bool showPermissions: false
    readonly property var paired: info.devices.filter(d => d.paired)
    readonly property bool low: !!current.reachable && current.battery != null && current.battery <= 15 && !current.charging
    readonly property string lastTime: current.lastSeen?.time ? Qt.formatTime(new Date(current.lastSeen.time * 1000), "hh:mm") : ""
    readonly property string statusText: !linked ? "Link is off" : !current.reachable ? (lastTime ? "Away since " + lastTime : "Away")
        : "Near" + (current.battery == null ? "" : ", " + current.battery + "%") + (current.charging ? ", charging" : "")
    escapeCloses: !forgetId && !showPermissions && !tabs.confirming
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
    readonly property var current: info.devices.find(d => d.id === selected) || ({name: off ? info.savedName : "", permissions: {}, links: []})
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
    function showArrivals() {
        preferences = false
        setup.reset()
        choosing = false
        arrivalsOnly = true
        forgetId = ""
        showPermissions = false
        tabs.tab = 0
        if (!visible) show()
        else refresh()
        raise()
        requestActivate()
    }
    function pair() {
        if (!linked) {
            change("link", {enabled: true}, () => root.beginPair())
            return
        }
        beginPair()
    }
    function settings() {
        arrivalsOnly = choosing = showPermissions = false
        preferences = true
        show()
        refresh()
        raise()
        requestActivate()
    }
    function beginPair() {
        preferences = false
        setup.reset()
        arrivalsOnly = false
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
        arrivalsOnly = false
        chooseOnRefresh = true
        choosing = false
        if (visible) startPhone()
        else show()
        raise()
        requestActivate()
    }
    function startPhone() {
        Kit.Theme.act("phone", "open", {}, result => {
            if (!root.visible || root.arrivalsOnly) return
            if (!result.ok) {
                root.failed = true
                root.note = result.message
                root.chooseOnRefresh = false
            } else root.refresh()
        })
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
            if (data.question?.kind) root.preferences = true
            if (!root.linked) {
                root.choosing = false
                root.selected = ""
                tabs.tab = 0
                tabs.arrivalsPanel.allRules = false
                setup.reset()
                return
            }
            if (!root.arrivalsOnly && !root.preferences && setup.sync(data)) return
            if (!root.current.paired && !root.choosing)
                root.selected = data.main || data.devices.find(d => d.paired)?.id || ""
        })
    }
    function change(action, args, after) {
        if (busy) return
        busy = true
        failed = false
        note = ""
        forgetId = ""
        Kit.Theme.act("phone", action, args, function(data) {
            root.busy = false
            root.failed = !data.ok && !data.alone && !data.busy
            root.note = data.message || ""
            if (data.ok && after) after()
            if (data.ok && action === "link" && !args.enabled) root.preferences = false
            root.refresh()
        })
    }
    onVisibleChanged: {
        if (visible) {
            if (arrivalsOnly) refresh()
            else if (!choosing) startPhone()
        }
        else {
            ++revision
            preferences = false
            arrivalsOnly = false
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
        onAccepted: if (root.selected === recipient) tabs.send(selectedFiles)
    }
    PairPhone {
        id: setup
        host: root
        anchors.fill: parent
        visible: root.pairing && !root.welcome
    }
    PhoneStatus {
        id: side
        host: root
        visible: (!!root.current.paired || root.off) && !root.pairing && (!root.compact || root.showPermissions)
        width: !visible ? 0 : root.compact ? root.width : Kit.Theme.grow(268)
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
    PhoneDesk {
        id: tabs
        host: root
        visible: root.visible && !root.pairing && !root.preferences && !root.off && !(root.compact && root.showPermissions)
        anchors.left: side.right
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        onChooseFiles: {
            picker.recipient = root.selected
            picker.open()
        }
    }
    PhoneSettings {
        host: root
        anchors.fill: tabs
        visible: root.preferences && !(root.compact && root.showPermissions)
    }
    PhoneIntro {
        host: root
        anchors.fill: tabs
        visible: !root.preferences && (root.welcome || root.off)
    }
}
