pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Flickable {
    id: page
    required property var host
    readonly property bool history: host.alarm === "history"
    readonly property var alarm: host.dataSet.alarms?.find(a => a.id === host.alarm)
    readonly property var event: host.alert
    readonly property var copy: descriptions[host.alarm] || []
    readonly property var descriptions: ({
        join: [
            "Warns you when Watch sees a new device on a network you marked as yours.",
            "The local address records on your computer. Optional home network checks have their own switch.",
            "Who owns it. A familiar phone can use a new private address.",
            "Choose a device to give it a name or look closer. This switch controls notices."
        ],
        router: [
            "Warns you when another device answers in your router’s place.",
            "The hardware address behind your IPv4 gateway in this computer’s local records. Watch sends no requests.",
            "Who did it, or why. A new router looks the same as a trick.",
            "Leave the network with one press, or say it is yours.",
            "You replaced or restarted the router. A second box on a mesh network took over.",
            "Leaving disconnects this computer from the selected network. Keep watching waits for another change."
        ],
        listener: [
            "Warns you when a program starts listening for connections.",
            "New TCP ports beyond this computer’s loopback address. Watch reads the local socket list every few seconds.",
            "Whether a firewall blocks the port or someone is connected. A short-lived listener may disappear between checks.",
            "Approve a program you recognise. Close it asks your own program to stop, which may lose unsaved work.",
            "You may have started a local server, file sharing or a development tool.",
            "An approval covers this program, address and port for 30 days. Close it asks the whole program to stop."
        ],
        keyboard: [
            "Holds a new USB keyboard while you decide, if another keyboard works.",
            "Keyboard device arrivals on this seat. Watch never reads keystrokes.",
            "Whether a device is genuine. A USB accessory can also identify itself as a keyboard.",
            "Let it type or keep it off. Your only keyboard always works. Turning this off or leaving the session releases held keyboards.",
            "A dock, shortcut pad or headset can include a keyboard.",
            "If you did not connect this keyboard, unplug it. A hold ends if this becomes the only keyboard or Watch stops."
        ]
    })
    clip: true
    contentWidth: width
    contentHeight: body.implicitHeight
    boundsBehavior: Flickable.StopAtBounds
    C.ScrollBar.vertical: Kit.ScrollBar {}
    function reset() { contentY = 0 }
    function stamp(seconds) {
        const date = new Date(seconds * 1000)
        return Qt.formatDateTime(date, date.toDateString() === new Date().toDateString() ? "'Today,' hh:mm" : "d MMM, hh:mm")
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        font { family: Kit.Theme.family; pixelSize: Kit.Theme.label }
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
        color: Kit.Theme.textSecondary
    }
    component Label: Words {
        font.weight: Font.Medium
        color: Kit.Theme.textPrimary
    }

    ColumnLayout {
        id: body
        width: page.width
        spacing: 14
        ColumnLayout {
            spacing: 2
            RowLayout {
                Label {
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                    text: page.history ? "What you decided" : page.event?.title || page.alarm?.title || ""
                }
                Words {
                    visible: toggle.visible
                    Layout.fillWidth: false
                    text: toggle.checked ? "On" : "Off"
                }
                Kit.Switch {
                    id: toggle
                    visible: !!page.alarm && !page.event
                    checked: !!page.alarm?.enabled
                    working: page.host.busy
                    Accessible.name: page.alarm?.title || ""
                    onAsked: on => page.host.act("alarm", {id: page.host.alarm, enabled: on})
                }
            }
            Words {
                font.pixelSize: Kit.Theme.body
                text: page.history ? (page.host.dataSet.volatile ? "Kept for this session only." : "Kept for 30 days on this stick.") :
                      page.event ? page.event.detail + (page.event.at ? "  " + page.stamp(page.event.at) : "") :
                      page.copy[0] || ""
            }
        }
        ColumnLayout {
            visible: !page.event && !!page.alarm
            spacing: 12
            Words { visible: !!text; color: Kit.Theme.stateWarn; text: page.alarm?.error || "" }
            Repeater {
                model: (page.host.dataSet.alarmEvents || []).filter(e => e.kind === page.host.alarm)
                Kit.Row {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    text: modelData.title
                    detail: modelData.detail
                    glyph: "warning"
                    glyphInk: Kit.Theme.stateWarn
                    surface: Kit.Theme.surfaceRaised
                    onClicked: page.host.openAlarm(modelData.kind, modelData.id)
                }
            }
            Repeater {
                model: ["What it looks at", "What it can’t know", "What you can do", "How often it spoke"]
                ColumnLayout {
                    required property int index
                    required property string modelData
                    spacing: 2
                    Label { text: parent.modelData }
                    Words {
                        text: parent.index < 3 ? page.copy[parent.index + 1] || "" :
                              (page.alarm?.count || 0) + (page.alarm?.count === 1 ? " alert" : " alerts") +
                              (page.host.dataSet.volatile ? " this session." : " in the last 30 days.")
                    }
                }
            }
        }
        ColumnLayout {
            visible: !!page.event
            spacing: 12
            GridLayout {
                Layout.fillWidth: true
                columns: page.width > Kit.Theme.grow(500) ? 2 : 1
                columnSpacing: 10
                rowSpacing: 10
                uniformCellWidths: true
                Repeater {
                    model: ["What changed", "Could also be"]
                    Rectangle {
                        id: card
                        required property int index
                        required property string modelData
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.minimumWidth: 0
                        implicitHeight: Math.max(Kit.Theme.grow(108), facts.implicitHeight + 22)
                        radius: 12
                        color: Kit.Theme.surfaceRaised
                        ColumnLayout {
                            id: facts
                            x: 14; y: 11
                            width: parent.width - 28
                            spacing: 6
                            Label { text: (card.index + 1) + "    " + card.modelData }
                            Words { visible: card.index === 1; text: page.copy[4] || "" }
                            Repeater {
                                model: card.index === 0 ? page.event?.facts || [] : []
                                RowLayout {
                                    required property var modelData
                                    Words {
                                        Layout.preferredWidth: Kit.Theme.grow(58)
                                        Layout.fillWidth: false
                                        color: Kit.Theme.textTertiary
                                        text: parent.modelData[0]
                                    }
                                    Words {
                                        font.family: Kit.Theme.mono
                                        text: parent.modelData[1]
                                        color: Kit.Theme.textPrimary
                                    }
                                }
                            }
                        }
                    }
                }
            }
            Label { text: "What now?" }
            GridLayout {
                columns: page.width > Kit.Theme.grow(390) ? 3 : 1
                Repeater {
                    model: page.event?.actions || []
                    Kit.Button {
                        required property var modelData
                        text: modelData.id === "leave" ? "Leave this network" : modelData.title
                        kind: modelData.id === "leave" ? "primary" : modelData.id === "watch" ? "link" :
                              modelData.id === "close" ? "stop" : "quiet"
                        enabled: !page.host.busy
                        onClicked: page.host.act("decide", {id: page.event.id, action: modelData.id})
                    }
                }
            }
            Words { text: page.copy[5] || "" }
        }
        ColumnLayout {
            visible: page.history
            spacing: 0
            Words { visible: !historyRows.count; text: "Your decisions will appear here." }
            Repeater {
                id: historyRows
                model: page.history ? page.host.dataSet.decisions || [] : []
                ColumnLayout {
                    id: row
                    required property var modelData
                    required property int index
                    spacing: 0
                    Rectangle { visible: row.index > 0; color: Kit.Theme.lineHairline; implicitHeight: 1; Layout.fillWidth: true }
                    GridLayout {
                        Layout.topMargin: 6
                        Layout.bottomMargin: 6
                        columns: page.width > Kit.Theme.grow(440) ? 4 : 2
                        columnSpacing: 10
                        Kit.Icon { name: row.modelData.kind === "router" ? "network" : row.modelData.kind === "listener" ? "terminal" : "keyboard"; tint: Kit.Theme.textSecondary }
                        ColumnLayout {
                            spacing: 1
                            Label { text: row.modelData.title; font.pixelSize: Kit.Theme.body; font.weight: Font.Normal }
                            Words { text: row.modelData.detail; font.pixelSize: Kit.Theme.caption }
                        }
                        Words { Layout.fillWidth: false; text: page.stamp(row.modelData.at); font.pixelSize: Kit.Theme.caption }
                        Kit.Button {
                            visible: !!row.modelData.review
                            text: row.modelData.review || ""
                            enabled: !page.host.busy
                            onClicked: page.host.act("review", {id: row.modelData.id})
                        }
                    }
                }
            }
        }
        Kit.Button {
            kind: "link"
            text: page.event ? "Back to alarm" : "Back to devices"
            onClicked: page.event ? page.host.openAlarm(page.host.alarm) : page.host.pick("")
        }
    }
}
