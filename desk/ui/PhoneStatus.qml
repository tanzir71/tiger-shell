pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Rectangle {
    id: pane
    required property var host
    readonly property var phone: host.current
    readonly property bool here: !!phone.reachable
    readonly property bool many: host.paired.length > 1
    readonly property real unit: Kit.Theme.scale
    color: Kit.Theme.surfaceSidebar

    component Caption: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    // Keep the clock readable over the bright part of the wallpaper.
    component ClockText: Caption {
        anchors.horizontalCenter: parent.horizontalCenter
        color: "white"
        style: Text.Raised
        styleColor: "#b0000000"
    }
    Flickable {
        id: scroll
        anchors.fill: parent
        clip: true
        contentHeight: Math.max(height, actions.y + actions.implicitHeight + 12)
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        Rectangle {
            id: picture
            opacity: pane.host.linked ? 1 : .42
            visible: !pane.host.compact
            x: Math.round((pane.width - width) / 2) - 2
            y: 20 * pane.unit
            width: 104 * pane.unit
            height: 216 * pane.unit
            radius: 22
            color: Kit.Theme.surfaceRaised
            Image {
                anchors.fill: parent
                source: pane.host.info.picture || ""
                sourceSize.width: 480
                fillMode: Image.PreserveAspectCrop
            }
            Rectangle {
                width: parent.width
                height: parent.height * .55
                gradient: Gradient {
                    GradientStop { position: 0; color: "#44000000" }
                    GradientStop { position: .62; color: "#44000000" }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
            Column {
                id: clock
                anchors.horizontalCenter: parent.horizontalCenter
                y: 28 * pane.unit
                property date time: new Date()
                Timer {
                    interval: 10000
                    repeat: true
                    running: pane.visible && pane.host.visible
                    triggeredOnStart: true
                    onTriggered: clock.time = new Date()
                }
                ClockText {
                    text: Qt.formatTime(clock.time, "hh:mm")
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                }
                ClockText {
                    text: Qt.formatDate(clock.time, "ddd d MMM")
                    font.pixelSize: Kit.Theme.caption
                }
            }
            Rectangle { anchors.fill: parent; color: "#8c080c10"; visible: !pane.here }
            // A solid mask for software rendering.
            Rectangle {
                anchors.fill: parent
                anchors.margins: -12
                radius: 34
                color: "transparent"
                border.width: 12
                border.color: pane.color
            }
        }
        Column {
            id: identity
            y: picture.visible ? picture.y + picture.height + (pane.host.forgetId ? 0 : 12) : 16
            width: pane.width - 4
            spacing: 2
            Caption {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: !pane.many
                width: Math.min(implicitWidth, parent.width - 24)
                font.weight: Font.DemiBold
                font.pixelSize: Kit.Theme.body
                text: pane.phone.name || ""
            }
            Kit.Choice {
                id: selector
                visible: pane.many
                anchors.horizontalCenter: parent.horizontalCenter
                model: pane.host.paired.map(d => ({id: d.id, title: d.name, text: d.main ? "Main phone" : ""}))
                currentIndex: pane.host.paired.findIndex(d => d.id === pane.host.selected)
                font.weight: Font.Medium
                rightPadding: 26
                width: Math.min(parent.width - 20, Math.max(115, contentItem.implicitWidth + 34))
                indicator: Kit.Icon {
                    x: selector.width - width - 8
                    anchors.verticalCenter: parent.verticalCenter
                    name: "caret-down"
                    edge: 12
                    tint: Kit.Theme.textSecondary
                }
                height: Math.round(26 * pane.unit)
                onPicked: id => pane.host.pick(id)
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 6
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: 6
                    height: width
                    radius: 3
                    color: !pane.here ? Kit.Theme.textTertiary : pane.host.low ? Kit.Theme.stateWarn : Kit.Theme.stateOk
                }
                Caption { text: pane.host.statusText }
            }
            Caption {
                anchors.horizontalCenter: parent.horizontalCenter
                font.pixelSize: Kit.Theme.caption
                color: Kit.Theme.textSecondary
                text: !pane.host.linked ? "Still paired" : !pane.here ? "It links again by itself" : pane.host.low ? "Charge the phone soon"
                      : "Linked over " + pane.host.link(pane.phone)
            }
        }
        Column {
            id: toggles
            x: 16
            y: identity.y + Math.max(identity.height + 11, (pane.many ? 73 : 65) * pane.unit)
            width: pane.width - 36
            Repeater {
                model: pane.host.switches
                delegate: RowLayout {
                    id: row
                    required property var modelData
                    readonly property string key: modelData[0]
                    readonly property bool supported: typeof pane.phone.permissions?.[key] === "boolean"
                    height: Math.max(Math.round(40 * pane.unit), words.implicitHeight + 8)
                    width: toggles.width
                    spacing: 12
                    opacity: pane.here ? 1 : .64
                    Kit.Icon {
                        name: row.modelData[1]
                        tint: pane.here ? Kit.Theme.accentBase : Kit.Theme.textTertiary
                    }
                    Column {
                        id: words
                        Layout.fillWidth: true
                        spacing: 1
                        Caption { width: parent.width; text: row.modelData[2]; wrapMode: Text.Wrap }
                        Caption {
                            width: parent.width
                            color: Kit.Theme.textSecondary
                            font.pixelSize: Kit.Theme.caption
                            text: row.supported || !pane.here ? row.modelData[3] : "Unavailable on this link"
                            wrapMode: Text.Wrap
                        }
                    }
                    Kit.Switch {
                        enabled: row.supported && pane.here && !pane.host.busy
                        Accessible.name: row.modelData[2]
                        checked: !!pane.phone.permissions?.[row.key]
                        onAsked: on => pane.host.change("permission", {id: pane.phone.id, name: row.key, enabled: on})
                    }
                }
            }
        }
        Column {
            id: actions
            x: 16
            y: pane.host.forgetId ? toggles.y + toggles.height
               : Math.max(toggles.y + toggles.height + 7, scroll.height - 40)
            width: pane.width - 36
            spacing: 8
            enabled: !pane.host.busy
            Caption {
                width: parent.width
                wrapMode: Text.Wrap
                visible: !!pane.host.forgetId
                text: "Forget this phone? You can pair it again later."
            }
            Row {
                visible: !!pane.host.forgetId
                spacing: 6
                Kit.Button {
                    text: "Forget"
                    kind: "stop"
                    surface: Kit.Theme.surfaceHover
                    onClicked: pane.host.change("forget", {id: pane.host.forgetId})
                }
                Kit.Button {
                    text: "Keep"
                    surface: Kit.Theme.surfaceHover
                    onClicked: pane.host.forgetId = ""
                }
            }
            Flow {
                width: parent.width
                visible: !pane.host.forgetId
                spacing: 6
                Kit.Button {
                    readonly property bool makeMain: pane.many && !pane.phone.main
                    text: makeMain ? "Make it the main phone" : "Ring it"
                    enabled: makeMain || (pane.here && !!pane.phone.permissions?.ring)
                    surface: Kit.Theme.surfaceHover
                    onClicked: pane.host.change(makeMain ? "main" : "ring", {id: pane.phone.id})
                }
                Kit.Button {
                    text: "Forget"
                    kind: "link"
                    enabled: pane.host.linked
                    onClicked: {
                        pane.host.forgetId = pane.phone.id
                        Qt.callLater(() => { scroll.contentY = Math.max(0, scroll.contentHeight - scroll.height) })
                    }
                }
                Kit.Button {
                    glyph: "gear-six"
                    Accessible.name: "Phone settings"
                    surface: Kit.Theme.surfaceHover
                    onClicked: pane.host.settings()
                    Kit.Tip { text: "Phone settings"; visible: parent.hovered || parent.visualFocus }
                }
            }
        }
    }
}
