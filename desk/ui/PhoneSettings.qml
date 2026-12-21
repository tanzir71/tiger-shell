pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: page
    required property var host
    readonly property var info: host.info
    readonly property var device: host.current || ({})
    readonly property var extras: device.extras || ({})
    function setExtra(name, on) {
        host.busy = true
        Kit.Theme.act("phoneextras", "set", {id:device.id, name:name, enabled:on}, result => {
            page.host.busy = false
            page.host.failed = !result.ok
            page.host.note = result.message || ""
            page.host.refresh()
        })
    }
    readonly property var question: info.question || ({})
    readonly property bool moving: question.kind === "busy"
    property string network: ""
    onVisibleChanged: if (visible) Kit.Theme.call("State", ["panel"], p => {
        const tile = p.tiles?.find(t => t.key === "wifi" && t.active)
        page.network = tile?.subtitle || ""
    })
    function confirm() {
        const q = question
        if (q.kind === "input") host.change("permission", {id:q.id, name:"input", enabled:false, now:true})
        else if (q.kind === "way") host.change("way", {name:q.id, enabled:false, now:true})
        else host.change("link", {enabled:false, now:true})
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
    }
    component Hint: Words {
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
    }
    component Setting: RowLayout {
        id: setting
        required property string label
        required property string detail
        required property string icon
        required property string key
        property bool extra: false
        Layout.fillWidth: true
        Layout.leftMargin: 14
        Layout.rightMargin: 14
        Layout.minimumHeight: Kit.Theme.grow(46)
        spacing: 12
        Kit.Icon { name: setting.icon; tint: Kit.Theme.accentBase }
        ColumnLayout {
            spacing: 1
            Layout.fillWidth: true
            Words { text: setting.label; font.weight: Font.Medium }
            Hint { text: setting.detail }
        }
        Kit.Switch {
            Accessible.name: setting.label
            working: page.host.busy
            enabled: !page.host.busy && !(setting.key === "start" && page.info.private)
            checked: setting.extra ? !!page.extras[setting.key] : !!page.info[setting.key] && !(setting.key === "start" && page.info.private)
            onAsked: on => {
                if (setting.extra) page.setExtra(setting.key, on)
                else if (setting.key === "wifi" || setting.key === "bluetooth")
                    page.host.change("way", {name:setting.key, enabled:on})
                else page.host.change(setting.key, {enabled:on})
            }
        }
    }
    component Group: Rectangle {
        radius: 10
        color: Kit.Theme.surfaceRaised
        Layout.fillWidth: true
    }
    Flickable {
        anchors.fill: parent
        anchors.bottomMargin: footer.height + 28
        clip: true
        contentWidth: width
        contentHeight: body.height + 26
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ColumnLayout {
            id: body
            x: 22; y: 14
            width: parent.width - 40
            spacing: 8
            RowLayout {
                Layout.leftMargin: -10
                Layout.bottomMargin: 6
                Kit.Button {
                    kind: "icon"; glyph: "arrow-left"
                    Accessible.name: "Back"
                    onClicked: page.host.preferences = false
                }
                Words { text: "Phone settings"; font.pixelSize: Kit.Theme.section; font.weight: Font.DemiBold }
            }
            Group {
                implicitHeight: master.implicitHeight + 6
                RowLayout {
                    id: master
                    anchors.fill: parent
                    Setting {
                        label: "Phone link"; key: "link"; icon: "device-mobile"
                        detail: page.info.link ? "Paired phones can reach this desk" : "Nothing listens or is sent"
                    }
                }
            }
            Group {
                visible: !!page.question.kind
                Layout.topMargin: 6
                color: Kit.Theme.surfaceHover
                implicitHeight: ask.implicitHeight + 24
                RowLayout {
                    id: ask
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 12
                    Kit.Icon { name: page.moving ? "file-text" : "keyboard"; tint: page.moving ? Kit.Theme.textSecondary : Kit.Theme.stateWarn }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Words { text: page.moving ? page.question.name + " is still moving" : "Nothing else can type here"; font.weight: Font.Medium }
                        Hint { text: page.moving ? (page.question.amount ? page.question.amount + ". " : "") + "The link turns off when it has arrived."
                            : "No mouse or keyboard is connected. Without the phone you cannot use this desk." }
                    }
                    Kit.Button { visible: !page.moving; text: "Keep it on"; onClicked: page.host.change("resume", {}) }
                    Kit.Button { text: page.moving ? "Turn off now" : "Turn off"; kind: page.moving ? "quiet" : "stop"; onClicked: page.confirm() }
                }
            }
            Hint { visible: page.host.failed; text: page.host.note; color: Kit.Theme.stateWarn }
            Hint { visible: page.host.linked; Layout.topMargin: 8; text: "How a phone reaches it" }
            Group {
                visible: page.host.linked
                implicitHeight: ways.implicitHeight + 6
                ColumnLayout {
                    id: ways
                    anchors.fill: parent
                    spacing: 0
                    Setting {
                        key: "wifi"; icon: "wifi-high"; label: "Wi-Fi"
                        detail: (page.network ? "On " + page.network + ". " : "") + "Uses port 1716"
                    }
                    Setting { key: "bluetooth"; icon: "bluetooth"; label: "Bluetooth"; detail: "Near only. Needs no network" }
                }
            }
            Hint { visible: page.host.linked; Layout.topMargin: 8; text: "When it starts" }
            Group {
                visible: page.host.linked
                implicitHeight: startup.implicitHeight + 6
                RowLayout {
                    id: startup
                    anchors.fill: parent
                    Setting {
                        label: "Start with the desk"; key: "start"; icon: "clock"
                        detail: page.info.private ? "This private session waits until you open Phone" : "If off, it waits until you open Phone"
                    }
                }
            }
            Hint {
                id: more
                visible: page.host.linked && !!page.device.paired
                Layout.topMargin: 8
                text: "More this phone can do"
            }
            Group {
                visible: more.visible
                implicitHeight: optional.implicitHeight + 6
                ColumnLayout {
                    id: optional
                    anchors.fill: parent
                    spacing: 0
                    Setting {
                        key: "folder"; icon: "folder"; extra: true
                        label: "Share a folder"
                        detail: "Shared with phone, in Home. Phones with this switch on can copy its files."
                    }
                    Setting {
                        key: "view"; icon: "monitor"; extra: true
                        label: "Show this desk on the phone"
                        detail: page.extras.always ? "This phone can see and press everything while the desk is unlocked"
                                                   : "A picture every second. Asks here first."
                    }
                    Setting {
                        visible: !!page.extras.view
                        key: "always"; icon: "device-mobile"; extra: true
                        label: "Always allow this phone"
                        detail: "Skip the desk question for this pairing. Plasma may still ask."
                    }
                }
            }
        }
    }
    RowLayout {
        id: footer
        anchors.left: parent.left; anchors.leftMargin: 22
        anchors.right: parent.right; anchors.rightMargin: 18
        anchors.bottom: parent.bottom; anchors.bottomMargin: 18
        Hint {
            text: page.host.note && !page.question.kind ? page.host.note : "You don’t need a phone to use this desk."
            color: page.host.failed ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
        }
        Kit.Button { text: "Take Phone out of the dock"; onClicked: page.host.change("unpin", {}) }
    }
}
