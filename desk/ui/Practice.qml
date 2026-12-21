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
    property string problem: ""
    property string pending: ""
    readonly property bool changing: pending !== "" || sites.some(site => site.busy)
    readonly property bool narrow: body.width < 535 * Kit.Theme.scale
    // The built-in hover tint over the raised surface of this row.
    readonly property color onCard: Qt.tint(Kit.Theme.surfaceRaised,
        Kit.Theme.surfaceWindow.r > .5 ? Qt.alpha(Kit.Theme.textPrimary, 16 / 255) : Qt.alpha("white", 18 / 255))
    contentWidth: width
    contentHeight: body.y + body.implicitHeight + 20
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    C.ScrollBar.vertical: Kit.ScrollBar {}

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["practice"], data => {
            if (ticket !== root.revision || !root.active) return
            root.sites = data.sites || []
            if (data.ok === false) root.problem = data.message
        })
    }
    function change(id, action) {
        if (changing && action !== "stop") return
        problem = ""
        pending = id
        Kit.Theme.act("practice", action, {site: id}, data => {
            root.pending = ""
            if (!data.ok && !root.sites.some(site => site.id === id && site.error))
                root.problem = data.message
            if (root.active) root.refresh()
        })
    }
    onActiveChanged: if (active) {
        contentY = 0
        problem = ""
        refresh()
    }
    Qml.Connections {
        target: desk
        function onChanged(area) { if (root.active && area === "practice") root.refresh() }
    }
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        lineHeightMode: Text.FixedHeight
        lineHeight: font.pixelSize + (font.pixelSize === Kit.Theme.title ? 6 : font.pixelSize === Kit.Theme.body ? 5 : 4)
        color: Kit.Theme.textSecondary
        wrapMode: Text.Wrap
    }
    component CopyValue: Kit.Button {
        id: button
        required property string label
        property bool copied: false
        kind: "link"
        leftPadding: 0
        rightPadding: 0
        topPadding: 0
        bottomPadding: 0
        implicitHeight: Kit.Theme.label + 4
        implicitWidth: value.implicitWidth + 16
        Accessible.name: "Copy " + label
        C.ToolTip.visible: hovered || visualFocus
        C.ToolTip.text: copied ? "Copied" : "Copy " + label
        onClicked: {
            desk.copy(text)
            copied = true
            reset.restart()
        }
        Timer { id: reset; interval: 1800; onTriggered: button.copied = false }
        contentItem: Row {
            spacing: 4
            Words {
                id: value
                text: button.text
                font.family: Kit.Theme.mono
                color: Kit.Theme.textPrimary
            }
            Kit.Icon {
                anchors.verticalCenter: parent.verticalCenter
                name: button.copied ? "check" : "copy"
                edge: 12
                tint: button.copied ? Kit.Theme.stateOk : Kit.Theme.textSecondary
            }
        }
    }
    Kit.Button {
        x: body.x
        y: 12
        glyph: "arrow-left"
        text: "Back"
        onClicked: root.leave()
    }
    ColumnLayout {
        id: body
        width: Math.min(600 * Kit.Theme.scale, root.width - 44)
        x: (root.width - width) / 2
        y: 64
        spacing: 12
        ColumnLayout {
            spacing: 3
            Words {
                text: "Practice sites"
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                color: Kit.Theme.textPrimary
            }
            Words {
                Layout.fillWidth: true
                text: "Broken on purpose, and kept on this computer. Learn there first."
                font.pixelSize: Kit.Theme.body
            }
        }
        Repeater {
            model: root.sites
            ColumnLayout {
                id: site
                required property var modelData
                readonly property bool dvwa: modelData.id === "dvwa"
                readonly property bool running: !!modelData.ready
                readonly property bool failed: !!modelData.error
                readonly property bool starting: ["approval", "starting"].includes(modelData.phase)
                readonly property string detail: !modelData.installed ? "Check kali-linux-labs and the practice services."
                    : failed ? modelData.error
                    : modelData.phase === "approval" ? "Waiting for your passphrase…"
                    : modelData.phase === "starting" ? "Waiting for the page to answer…"
                    : modelData.phase === "stopping" ? "Stopping…"
                    : modelData.busy ? "Checking the local address…"
                    : running ? "On since " + modelData.since
                    : root.changing ? "One site at a time uses less memory"
                    : dvwa ? "For the 8 steps in Web apps" : "A sample shop, to explore on your own"
                Layout.fillWidth: true
                spacing: 12
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: rows.implicitHeight + 24
                    radius: 12
                    color: Kit.Theme.surfaceRaised
                    GridLayout {
                        id: rows
                        x: 12
                        y: 12
                        width: parent.width - 24
                        columns: root.narrow ? 2 : 3
                        rowSpacing: 12
                        columnSpacing: 12
                        Rectangle {
                            implicitWidth: 32
                            implicitHeight: 32
                            radius: 8
                            color: root.onCard
                            Kit.Icon {
                                anchors.centerIn: parent
                                name: site.failed ? "warning" : "flask"
                                tint: Kit.Theme.textSecondary
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Words {
                                text: site.modelData.name
                                font.weight: Font.Medium
                                font.pixelSize: Kit.Theme.body
                                color: Kit.Theme.textPrimary
                            }
                            Words { Layout.fillWidth: true; text: site.detail }
                        }
                        RowLayout {
                            Layout.columnSpan: root.narrow ? 2 : 1
                            Layout.alignment: Qt.AlignRight
                            spacing: 6
                            Words {
                                visible: site.running && !root.narrow
                                color: Kit.Theme.surfaceWindow.r > .5 ? Kit.Theme.codeValue : Kit.Theme.stateOk
                                Layout.rightMargin: 6
                                text: "Running"
                            }
                            Kit.Button {
                                visible: site.failed && !!site.modelData.owner
                                surface: root.onCard
                                text: "Which one?"
                                onClicked: root.problem = site.modelData.owner
                            }
                            Kit.Button {
                                visible: !site.starting && site.modelData.phase !== "stopping"
                                enabled: !!site.modelData.installed && !root.changing
                                kind: site.failed || site.running ? "primary" : "quiet"
                                surface: enabled ? root.onCard : Kit.Theme.surfaceRaised
                                text: site.failed ? "Try again" : site.running ? "Open" : "Start"
                                onClicked: root.change(site.modelData.id, site.running ? "open" : "start")
                            }
                            Kit.Button {
                                visible: site.starting || site.running || site.modelData.phase === "stopping"
                                enabled: site.starting || !site.modelData.busy
                                text: "Stop"
                                surface: root.onCard
                                onClicked: root.change(site.modelData.id, "stop")
                            }
                        }
                        GridLayout {
                            visible: site.running
                            Layout.columnSpan: rows.columns
                            Layout.leftMargin: root.narrow ? 0 : 44
                            Layout.fillWidth: true
                            columns: root.narrow ? 1 : 2
                            GridLayout {
                                columns: root.width < 325 * Kit.Theme.scale ? 2 : 3
                                visible: site.dvwa
                                columnSpacing: 2
                                Words {
                                    Layout.columnSpan: parent.columns === 2 ? 2 : 1
                                    Layout.rightMargin: 16
                                    text: "Sign in with"
                                    color: Kit.Theme.textTertiary
                                }
                                CopyValue { label: "practice username"; text: "admin" }
                                CopyValue { label: "practice password"; text: "password" }
                            }
                            Words {
                                Layout.fillWidth: true
                                horizontalAlignment: root.narrow ? Text.AlignLeft : Text.AlignRight
                                font.family: Kit.Theme.mono
                                text: site.modelData.url.replace(/^http:\/\//, "").split("/")[0]
                            }
                        }
                    }
                }
                Words {
                    visible: site.running
                    Layout.fillWidth: true
                    Layout.bottomMargin: 8
                    text: "It keeps running when you close the browser tab. It stops when you log out."
                    color: Kit.Theme.textTertiary
                }
            }
        }
        Words {
            visible: !!root.problem && !root.sites.some(site => site.error === root.problem)
            Layout.fillWidth: true
            text: root.problem
            color: Kit.Theme.stateWarn
            Accessible.role: Accessible.StaticText
            Accessible.name: text
        }
        Words {
            visible: root.sites.some(site => site.id === "dvwa" && site.ready)
            Layout.fillWidth: true
            text: "Use made-up details. Other people on this computer can reach these pages. Stopping DVWA closes PHP. The local database stays on."
        }
    }
}
