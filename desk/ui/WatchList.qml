pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import "kit" as Kit

Rectangle {
    id: rail
    required property var host
    signal chosen()
    readonly property var fresh: host.dataSet.devices.filter(d => d.isNew)
    readonly property var known: host.dataSet.devices.filter(d => !d.isNew)
    color: Kit.Theme.surfaceSidebar
    function glyph(d) {
        const label = (d.title + " " + d.maker).toLowerCase()
        if (label.includes("router")) return "network"
        if (/phone|pixel|galaxy|android/.test(label)) return "device-mobile"
        if (label.includes("printer")) return "file-text"
        if (/pc|laptop|desktop|computer/.test(label)) return "monitor"
        return "cpu"
    }
    function when(d) {
        if (d.isNew) return "Joined " + Qt.formatTime(new Date(d.first), "hh:mm")
        if (d.here) return "Here now"
        const last = new Date(d.last)
        return "Last seen " + Qt.formatDateTime(last, last.toDateString() === new Date().toDateString() ?
            "hh:mm" : Date.now() - last.getTime() < 604800000 ? "dddd" : "d MMM")
    }
    component Section: Column {
        id: section
        required property string label
        required property var entries
        width: groups.width
        spacing: 2
        Text {
            x: 10
            text: section.label
            color: Kit.Theme.textTertiary
            font { family: Kit.Theme.family; pixelSize: Kit.Theme.caption }
            bottomPadding: 3
        }
        Repeater {
            model: section.entries
            Kit.Row {
                id: entry
                required property var modelData
                width: section.width
                text: modelData.title
                detail: rail.when(modelData)
                glyph: rail.glyph(modelData)
                rightPadding: modelData.isNew ? 24 : 10
                previewed: true
                surface: rail.host.selected === modelData.mac ? Kit.Theme.accentSoft : "transparent"
                onClicked: { rail.host.pick(modelData.mac); rail.chosen() }
                onActiveFocusChanged: if (activeFocus) {
                    const top = mapToItem(groups, 0, 0).y
                    scroll.contentY = Math.max(0, Math.min(top, Math.max(scroll.contentY, top + height - scroll.height)))
                }
                Rectangle {
                    visible: entry.modelData.isNew
                    anchors { verticalCenter: parent.verticalCenter; right: parent.right; rightMargin: 10 }
                    width: 7; height: 7; radius: 4
                    color: Kit.Theme.stateWarn
                }
            }
        }
        Text {
            visible: !section.entries.length
            x: 10
            topPadding: 4
            text: "Nothing yet"
            color: Kit.Theme.textTertiary
            font { family: Kit.Theme.family; pixelSize: Kit.Theme.label }
        }
    }
    Flickable {
        id: scroll
        anchors { fill: parent; bottomMargin: profile.height }
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        contentWidth: width
        contentHeight: groups.y + groups.implicitHeight + 6
        C.ScrollBar.vertical: C.ScrollBar {}
        Column {
            id: groups
            x: 4
            width: scroll.width - 12
            y: !rail.fresh.length && rail.known.length ? 22 : 16
            spacing: rail.host.dataSet.alarms ? 9 : 12
            Section { label: "New"; visible: rail.fresh.length > 0; entries: rail.fresh }
            Section { label: "Known"; entries: rail.known }
            Column {
                visible: !!rail.host.dataSet.alarms
                width: groups.width
                spacing: 2
                Text {
                    x: 10
                    text: "Alarms"
                    color: Kit.Theme.textTertiary
                    font { family: Kit.Theme.family; pixelSize: Kit.Theme.caption }
                    bottomPadding: 4
                }
                Repeater {
                    model: rail.host.dataSet.alarms || []
                    Kit.Row {
                        id: alarm
                        required property var modelData
                        width: groups.width
                        implicitHeight: Kit.Theme.grow(34)
                        text: modelData.title
                        glyph: modelData.icon
                        hint: modelData.waiting ? modelData.waiting.toString() : ""
                        selected: rail.host.alarm === modelData.id
                        rightPadding: 24
                        Accessible.description: modelData.waiting ? "Alert waiting" : modelData.enabled ? "On" : "Off"
                        onClicked: {
                            rail.host.openAlarm(modelData.id)
                            rail.chosen()
                        }
                        Rectangle {
                            anchors { verticalCenter: parent.verticalCenter; right: parent.right; rightMargin: 10 }
                            width: 6; height: 6; radius: 3
                            color: alarm.modelData.waiting || alarm.modelData.error ? Kit.Theme.stateWarn :
                                   alarm.modelData.enabled ? Kit.Theme.stateOk : Kit.Theme.lineStrong
                        }
                    }
                }
                Kit.Row {
                    width: groups.width
                    text: "What you decided"
                    glyph: "clock"
                    selected: rail.host.alarm === "history"
                    onClicked: { rail.host.openAlarm("history"); rail.chosen() }
                }
            }
        }
    }
    Kit.Row {
        id: profile
        x: 4
        width: rail.width - 12
        visible: rail.host.dataSet.mine
        anchors.bottom: parent.bottom
        height: visible ? implicitHeight + 16 : 0
        typeSize: Kit.Theme.label
        text: rail.host.dataSet.network || ""
        detail: rail.host.dataSet.since ? "Yours since " + Qt.formatDate(new Date(rail.host.dataSet.since), "d MMMM") :
                "Network settings"
        Accessible.description: detail + ". Network settings"
        hint: lit || marked ? (rail.host.settings ? "Back" : "Settings") : ""
        onClicked: { rail.host.alarm = ""; rail.host.eventKey = ""; rail.host.settings = !rail.host.settings; rail.chosen() }
    }
}
