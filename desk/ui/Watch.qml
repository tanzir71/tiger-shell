pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import "kit" as Kit

Kit.Window {
    id: root
    title: "Watch"
    width: Math.min(Kit.Theme.grow(860), screen.desktopAvailableWidth - 64)
    height: Math.min((dataSet.alarms ? 510 : device && !settings ? 430 : settings ? 360 : dataSet.mine ? 320 : 260) * Kit.Theme.scale,
                     screen.desktopAvailableHeight - 64)
    minimumWidth: Math.min(580, screen.desktopAvailableWidth - 64)
    minimumHeight: Math.min(260, screen.desktopAvailableHeight - 64)
    property var dataSet: ({devices: [], network: "", token: "", mine: false, checks: false})
    property string selected: ""
    property string requested: ""
    property string token: ""
    property string note: ""
    property string acknowledged: ""
    property int revision: 0
    property bool busy: false
    property bool failed: false
    property bool settings: false
    property string alarm: ""
    property string eventKey: ""
    property string requestedEvent: ""
    readonly property var alert: dataSet.alarmEvents?.find(e => e.id === eventKey)
    function showAlarm(key) {
        requestedEvent = key
        show()
        raise()
        requestActivate()
        refresh()
    }
    function openAlarm(kind, key = "") {
        settings = false
        selected = note = ""
        alarm = kind
        eventKey = key
        alarmPage.reset()
    }
    readonly property var device: dataSet.devices.find(d => d.mac === selected)
    readonly property bool choose: !dataSet.token && (dataSet.options?.length || 0) > 1
    readonly property bool moved: !!dataSet.previous && !dataSet.mine && !!dataSet.token && acknowledged !== dataSet.token
    readonly property bool configure: choose || (!!dataSet.token && !moved && (!dataSet.mine || settings))
    readonly property string message: alarm ? dataSet.alarmNote || note : dataSet.note || note
    function pick(key) {
        alarm = eventKey = ""
        selected = key
        settings = false
        details.edit()
        note = ""
    }
    function rename(scope, key) {
        token = scope
        requested = key
        show()
        raise()
        requestActivate()
        refresh()
    }
    function refresh() {
        const version = ++revision
        Kit.Theme.call("State", ["devices"], function(data) {
            if (version !== root.revision) return
            if (data.ok === false || !data.devices || typeof data.devices.find !== "function") {
                root.dataSet = {devices: [], network: "", token: "", mine: false, checks: false}
                root.failed = true
                root.note = data.message || "Could not read the device list."
                return
            }
            const changed = data.token !== root.dataSet.token
            const firstNew = data.devices.find(d => d.isNew)
            root.dataSet = data
            if (root.requestedEvent) {
                const e = data.alarmEvents?.find(e => e.id === root.requestedEvent)
                root.requestedEvent = ""
                root.openAlarm(e?.kind || "router", e?.id || "")
                if (!e) root.note = "That alert has expired."
            } else if (root.requested && data.token === root.token && data.devices.some(d => d.mac === root.requested)) {
                root.pick(root.requested)
                details.focusName()
            } else if (root.alarm) {
                if (root.eventKey && !root.alert) root.eventKey = ""
            } else if (changed || (!root.device && !root.settings && firstNew)) {
                root.pick(firstNew?.mac || "")
                if (firstNew && root.visible) details.focusName()
            } else if (root.selected && !root.device) root.pick("")
            root.requested = ""
        })
    }
    function act(action, args) {
        if (busy) return
        busy = true
        note = ""
        const scope = dataSet.token
        if (action !== "select") args.token = scope
        Kit.Theme.act(action === "select" ? "recipes" : "devices", action, args, function(data) {
            root.busy = false
            if (root.alarm || scope === root.dataSet.token) {
                root.failed = !data.ok
                if (data.ok && action === "forget") root.pick("")
                root.note = data.message || ""
            }
            root.refresh()
        })
    }
    onVisibleChanged: {
        if (visible) refresh()
        else navigation.close()
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "devices" || area === "recipes")) root.refresh()
        }
    }
    Timer {
        interval: 60000
        repeat: true
        running: root.visible
        onTriggered: root.refresh()
    }
    Kit.SideMenu {
        id: navigation
        parent: root.contentItem
        compact: root.width < Kit.Theme.menuThreshold
        width: Math.min(parent.width, Kit.Theme.grow(272))
    }
    Kit.Button {
        id: menuButton
        visible: navigation.compact
        x: 20
        y: 10
        text: "Menu"
        glyph: "list-bullets"
        onClicked: navigation.open()
    }
    Item {
        id: list
        width: navigation.compact ? 0 : Math.min(parent.width * .42, Kit.Theme.grow(272) - 4)
        height: parent.height
        WatchList {
            parent: navigation.compact ? navigation.contentItem : list
            anchors.fill: parent
            host: root
            onChosen: navigation.close()
        }
    }
    Item {
        anchors {
            left: list.right
            right: parent.right
            top: parent.top
            bottom: parent.bottom
            leftMargin: 24
            rightMargin: 20
            topMargin: navigation.compact ? menuButton.y + menuButton.height + 8 : 22
            bottomMargin: 18 + (feedback.visible ? feedback.height : 0)
        }
        AlarmDetail {
            id: alarmPage
            anchors.fill: parent
            visible: !!root.alarm
            host: root
        }
        WatchDevice {
            id: details
            anchors.fill: parent
            visible: !root.alarm && !root.configure && !!root.device
            host: root
        }
        WatchNetwork {
            anchors.fill: parent
            visible: !root.alarm && root.configure
            host: root
        }
        Column {
            visible: !root.alarm && !root.device && !root.configure
            anchors.centerIn: parent
            anchors.verticalCenterOffset: root.dataSet.mine ? -6 : 0
            width: parent.width
            spacing: 2
            Kit.Icon {
                anchors.horizontalCenter: parent.horizontalCenter
                name: root.moved ? "warning" : root.dataSet.mine ? "shield-check" : "wifi-slash"
                edge: 22
                tint: Kit.Theme.textTertiary
            }
            Item { width: 1; height: 6 }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: root.moved ? "You are on " + root.dataSet.network + " now" :
                       root.dataSet.mine ? "Nothing new on " + root.dataSet.network : "No network yet"
                color: Kit.Theme.textPrimary
                textFormat: Text.PlainText
                font { family: Kit.Theme.family; pixelSize: Kit.Theme.section; weight: Font.DemiBold }
                elide: Text.ElideRight
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: {
                    if (root.moved) return "The " + root.dataSet.previous + " list is safe. It comes back when you do."
                    if (!root.dataSet.mine) return "Join one, and Watch starts by itself."
                    const n = root.dataSet.devices.length
                    const last = root.dataSet.checked
                    return (n ? n + (n === 1 ? " device, known." : " devices, all known.") : "No devices seen yet.") +
                        (last ? " Last looked at " + Qt.formatTime(new Date(last), "hh:mm") + "." : "")
                }
                color: Kit.Theme.textSecondary
                textFormat: Text.PlainText
                font { family: Kit.Theme.family; pixelSize: Kit.Theme.label }
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
            Item { visible: !root.dataSet.mine; width: 1; height: 10 }
            Kit.Button {
                visible: !root.dataSet.mine
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.moved ? "Is this one yours too?" : "Open Connections"
                onClicked: if (root.moved) root.acknowledged = root.dataSet.token
                           else Kit.Theme.call("Toggle", ["connections"])
            }
        }
    }
    Text {
        id: feedback
        anchors { left: list.right; right: parent.right; bottom: parent.bottom; leftMargin: 24; rightMargin: 20 }
        visible: !!text
        bottomPadding: 12
        text: root.message
        textFormat: Text.PlainText
        color: root.failed || root.dataSet.note || root.dataSet.alarmNote ? Kit.Theme.stateWarn : Kit.Theme.stateOk
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        wrapMode: Text.Wrap
        maximumLineCount: 3
        elide: Text.ElideRight
    }
}
