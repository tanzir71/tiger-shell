pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Flickable {
    id: root
    required property bool active
    signal leave()
    property int revision: 0
    property var sites: []
    property string message: ""
    property string pending: ""
    contentWidth: width
    contentHeight: body.implicitHeight + 48
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    C.ScrollBar.vertical: Kit.ScrollBar {}

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["practice"], function(data) {
            if (ticket !== root.revision || !root.active) return
            root.sites = data.sites || []
            if (data.ok === false) root.message = data.message
        })
    }
    function change(id, action) {
        if (pending) return
        pending = id
        message = action === "start" ? "Approve the start and wait for the site to answer." :
                  action === "stop" ? "Closing the practice site…" : "Checking the local address…"
        Kit.Theme.act("practice", action, {site: id}, function(data) {
            root.pending = ""
            root.message = data.message
            if (root.active) root.refresh()
        })
    }
    onActiveChanged: if (active) {
        contentY = 0
        if (!pending) message = ""
        refresh()
    }
    Qml.Connections {
        // desk is the session bridge installed by the Qt window host.
        target: desk
        function onChanged(area) { if (root.active && area === "practice") root.refresh() }
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    ColumnLayout {
        id: body
        width: Math.min(850 * Kit.Theme.scale, root.width - 36)
        x: (root.width - width) / 2
        y: 24
        spacing: 16
        Kit.Button { glyph: "arrow-left"; text: "Back"; onClicked: root.leave() }
        Words { text: "Practice sites"; font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold }
        Words {
            text: "These sites have deliberate faults. Use made-up details. Other people and programs on this computer can reach them while they’re open."
            color: Kit.Theme.textSecondary
        }
        Words {
            visible: !!root.message
            text: root.message
            color: Kit.Theme.accentBase
            Accessible.role: Accessible.StaticText
            Accessible.name: text
        }
        GridLayout {
            Layout.fillWidth: true
            columns: width >= 690 * Kit.Theme.scale ? 2 : 1
            rowSpacing: 12
            columnSpacing: 12
            Repeater {
                model: root.sites
                delegate: Rectangle {
                    id: card
                    required property var modelData
                    readonly property bool dvwa: modelData.id === "dvwa"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.preferredWidth: 1
                    Layout.minimumWidth: 0
                    implicitHeight: textBlock.implicitHeight + 36
                    radius: 10
                    color: Kit.Theme.surfaceSidebar
                    ColumnLayout {
                        id: textBlock
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12
                        RowLayout {
                            Layout.fillWidth: true
                            Kit.Icon { name: "flask"; tint: Kit.Theme.accentBase }
                            Words { text: card.modelData.name; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
                            Words {
                                Layout.fillWidth: false
                                text: card.modelData.busy ? "Working…" : card.modelData.ready ? "Ready" :
                                      card.modelData.installed ? "Stopped" : "Unavailable"
                                color: card.modelData.ready ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                                font.pixelSize: Kit.Theme.label
                            }
                        }
                        Words {
                            text: card.dvwa ? "Use this site for the eight steps in Web apps." :
                                              "Explore the forms and navigation in a sample shop."
                        }
                        Words {
                            text: card.modelData.url
                            color: Kit.Theme.codeCommand
                            font.family: Kit.Theme.mono
                            font.pixelSize: Kit.Theme.label
                        }
                        Words {
                            text: !card.modelData.installed ? "Check the kali-linux-labs package and the practice services." :
                                  card.dvwa ? "Practice sign-in\nUsername: admin\nPassword: password" :
                                              "You can browse the shop without signing in. Keep real account details out."
                            color: Kit.Theme.textSecondary
                        }
                        Item { Layout.fillHeight: true }
                        Flow {
                            Layout.fillWidth: true
                            Layout.preferredHeight: implicitHeight
                            spacing: 8
                            enabled: !root.pending && !card.modelData.busy
                            Kit.Button {
                                text: card.modelData.ready ? "Open in browser" : "Start and open"
                                enabled: card.modelData.installed
                                kind: "primary"
                                onClicked: root.change(card.modelData.id, card.modelData.ready ? "open" : "start")
                            }
                            Kit.Button {
                                text: "Stop"
                                visible: card.modelData.ready
                                onClicked: root.change(card.modelData.id, "stop")
                            }
                        }
                    }
                }
            }
        }
        Words {
            color: Kit.Theme.textSecondary
            text: "Choose Stop when you finish. Closing a browser tab leaves the site running. Both sites stop when the desk closes."
        }
    }
}
