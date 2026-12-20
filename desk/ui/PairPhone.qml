pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: page
    required property var host
    property string stage: "search"
    property string target: ""
    property string deviceName: ""
    property string code: ""
    property var choices: ({})
    property bool editing: false
    property bool waiting: false
    property int session: 0
    property int radioTicket: 0
    property string radio: ""
    property string network: ""
    property double requestedAt: 0
    readonly property real factor: Kit.Theme.scale
    readonly property var phones: host.info.devices.filter(d => !d.paired && d.reachable)
    readonly property var nearby: phones.filter(d => d.links.includes("bluetooth"))
    readonly property var wireless: phones.filter(d => d.links.includes("lan"))
    readonly property bool noRadio: radio === "absent" && !nearby.length
    readonly property bool radioOff: !nearby.length && (radio === "off" || radio === "blocked" || !host.info.bluetooth)
    readonly property bool browse: stage === "search" || stage === "empty"
    readonly property string view: browse && phones.length ? "phones" : stage
    readonly property int preferredHeight: view === "permissions" ? 388 :
        view === "phones" ? (radioOff || noRadio ? 296 : 380) : view === "compare" ? 296 :
        view === "search" || view === "empty" ? 368 : 226
    readonly property var options: [
        ["input", "keyboard", "Trackpad and keyboard", "Whoever holds the phone can use this desk while it is unlocked"],
        ["microphone", "microphone", "Be my microphone", "For SayDraft and recordings"],
        ["clipboard", "copy", "Share what I copy", "Both ways"],
        ["files", "folder", "Send and receive files", "Into Downloads"],
        ["notices", "bell", "Notices", host.noticeDetail],
        ["commands", "lightning", "Quick commands", "Lock, arrange, ring"]
    ]

    function reset() {
        ++session
        radioTicket = 0
        expiry.stop()
        search.stop()
        waiting = editing = false
        deviceName = target = code = network = radio = ""
        stage = "search"
        choices = {}
    }
    function radios() {
        const serial = session
        const ticket = ++radioTicket
        Kit.Theme.call("State", ["panel"], data => {
            if (serial !== page.session || ticket !== page.radioTicket || !data.tiles) return
            const bt = data.tiles.find(t => t.key === "bluetooth")
            const wifi = data.tiles.find(t => t.key === "wifi")
            page.radio = !bt ? "absent" : bt.active ? "on" : data.blocked?.bluetooth === "hard" ? "blocked" : "off"
            page.network = wifi?.active && wifi.subtitle !== "Not connected" ? wifi.subtitle : ""
        })
    }
    function run(action, args, done) {
        if (waiting) return
        const serial = session
        waiting = true
        host.note = ""
        Kit.Theme.act("phone", action, args, result => {
            if (serial !== page.session) return
            page.waiting = false
            page.host.failed = !result.ok
            if (result.ok) done()
            else page.host.note = result.message
            page.host.refresh()
        })
    }
    function look() {
        reset()
        radios()
        search.restart()
        run("refresh", {}, () => {})
    }
    function power() {
        if (radio === "on") {
            run("bluetooth", {}, radios)
            return
        }
        const serial = session
        waiting = true
        Kit.Theme.call("Set", ["bluetooth", "on"], result => {
            if (serial !== page.session) return
            page.waiting = false
            if (result.ok) page.run("bluetooth", {}, page.radios)
            else page.host.note = result.message
        })
    }
    function ask(id, name) {
        run("pair", {id: id}, () => {
            page.start(id, name)
        })
    }
    function start(id, name) {
        host.choosing = true
        target = id
        host.selected = id
        deviceName = name
        requestedAt = Date.now()
        code = ""
        stage = "compare"
        expiry.restart()
    }
    function answer(accept) {
        const shown = code
        run(accept ? "accept" : "reject", {id: target, code: shown}, () => {
            if (accept) page.stage = "waiting"
            else {
                expiry.stop()
                page.stage = page.stage === "waiting" ? "search" : "different"
                page.target = page.code = ""
                if (page.stage === "search") page.look()
            }
        })
    }
    function sync(data) {
        if (waiting) return true
        if (browse && !target) {
            const pending = data.devices.find(d => d.request && d.reachable)
            if (pending) start(pending.id, pending.name)
            else {
                if ((host.choosing || !data.devices.some(d => d.paired)) && !radio && !radioTicket) radios()
                if (!search.running && stage === "search") search.start()
                return false
            }
        }
        if (!target) return true
        const device = data.devices.find(d => d.id === target)
        if (device?.paired) {
            expiry.stop()
            const selected = {}
            for (const [key] of options) {
                if (typeof device.permissions[key] === "boolean")
                    selected[key] = choices[key] ?? true
            }
            choices = selected
            stage = "permissions"
        } else if (stage === "permissions") {
            reset()
        } else if (device?.request) {
            if (device.code !== code) {
                code = device.code
                stage = "compare"
            }
        } else if (code || !device?.reachable) {
            expiry.stop()
            stage = Date.now() - requestedAt < 28500 && device?.reachable ? "refused" : "timeout"
            code = ""
        }
        return true
    }
    function finish() {
        run("finish", {id: target, permissions: choices}, () => {
            page.host.pick(page.target)
            page.reset()
        })
    }
    onViewChanged: if (content) content.contentY = 0
    Timer {
        id: search
        interval: 30000
        onTriggered: if (page.stage === "search") page.stage = "empty"
    }
    Timer {
        id: expiry
        interval: 30000
        onTriggered: {
            page.stage = "timeout"
            page.code = ""
            page.host.refresh()
        }
    }
    Connections {
        target: desk
        function onChanged(area) {
            if (page.visible && page.host.visible && page.browse &&
                    ["networks", "bluetooth", "panel", "wifi"].includes(area)) page.radios()
        }
    }

    component Words: Text {
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Sub: Words {
        color: Kit.Theme.textSecondary
        font.pixelSize: Kit.Theme.caption
    }
    Rectangle {
        id: side
        width: Math.min(parent.width * .37, 276 * page.factor)
        height: parent.height
        color: Kit.Theme.surfaceSidebar
        Column {
            anchors.centerIn: parent
            width: parent.width - 24
            spacing: 4
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 72 * page.factor
                height: width
                radius: 20 * page.factor
                color: Kit.Theme.surfaceHover
                Image {
                    anchors.centerIn: parent
                    width: 40 * page.factor
                    height: width
                    source: "image://tiger/app/tiger-shell"
                }
            }
            Item { width: 1; height: 8 }
            Sub {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "This desk is called"
                color: Kit.Theme.textTertiary
            }
            Row {
                visible: !page.editing
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 2
                Words {
                    text: page.host.info.desk || "This desk"
                    width: Math.min(implicitWidth, side.width - 64)
                    anchors.verticalCenter: parent.verticalCenter
                    font.pixelSize: Kit.Theme.section
                    font.weight: Font.DemiBold
                }
                Kit.Button {
                    kind: "icon"
                    glyph: "note-pencil"
                    width: 20
                    height: Math.round(20 * page.factor)
                    Accessible.name: "Change this desk’s name"
                    enabled: page.browse && !page.waiting
                    onClicked: {
                        editor.text = page.host.info.desk
                        page.editing = true
                        editor.forceActiveFocus()
                        editor.selectAll()
                    }
                }
            }
            Row {
                visible: page.editing
                spacing: 4
                Kit.Field {
                    id: editor
                    width: side.width - 94
                    maximumLength: 32
                    Accessible.name: "Desk name"
                    onAccepted: if (saveName.enabled) saveName.click()
                    Keys.onEscapePressed: page.editing = false
                }
                Kit.Button {
                    id: saveName
                    kind: "icon"
                    glyph: "check"
                    Accessible.name: "Save name"
                    enabled: !!editor.text.trim() && !page.waiting
                    onClicked: page.run("rename", {name: editor.text.trim()}, () => { page.editing = false })
                }
                Kit.Button {
                    kind: "icon"
                    glyph: "x"
                    Accessible.name: "Cancel rename"
                    onClicked: page.editing = false
                }
            }
            Words {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                color: Kit.Theme.textSecondary
                text: "Look for this name on the phone."
                wrapMode: Text.Wrap
            }
        }
    }
    component PhoneRow: Rectangle {
        required property string name
        required property string detail
        property string action: ""
        property bool problem: false
        signal chosen()
        width: parent.width
        height: Math.round((problem ? 55 : 48) * page.factor)
        radius: 10
        color: Kit.Theme.surfaceRaised
        Kit.Icon {
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            name: parent.problem ? "info" : "device-mobile"
            tint: parent.problem ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            x: 24 + Math.round(16 * page.factor)
            width: parent.width - x - (choose.visible ? choose.width + 22 : 12)
            spacing: 2
            Words {
                width: parent.width
                text: parent.parent.name
                font.pixelSize: Kit.Theme.body
            }
            Sub { width: parent.width; text: parent.parent.detail }
        }
        Kit.Button {
            id: choose
            anchors.right: parent.right
            anchors.rightMargin: 10
            anchors.verticalCenter: parent.verticalCenter
            visible: !!parent.action
            text: parent.action
            surface: Kit.Theme.surfaceHover
            Accessible.name: text + " " + parent.name
            onClicked: parent.chosen()
        }
    }
    component Group: Column {
        id: group
        required property bool wireless
        required property var devices
        width: parent.width
        spacing: 8
        RowLayout {
            width: parent.width
            spacing: 8
            Kit.Icon {
                name: group.wireless ? "wifi-high" : "bluetooth"
                edge: Math.round(14 * page.factor)
                tint: Kit.Theme.textSecondary
            }
            Words { text: group.wireless ? "Wi-Fi" : "Bluetooth"; font.weight: Font.Medium }
            Words {
                Layout.fillWidth: true
                text: group.wireless ? (page.network ? "on " + page.network : "")
                      : page.radio === "blocked" ? "off at the switch" : page.radioOff ? "off" : "no network needed"
                color: Kit.Theme.textTertiary
            }
            Kit.Button {
                visible: !group.wireless && page.radioOff && page.radio !== "blocked"
                text: "Turn on"
                onClicked: page.power()
            }
        }
        Repeater {
            model: group.devices
            delegate: PhoneRow {
                required property var modelData
                name: modelData.name
                detail: group.wireless ? "KDE Connect" : "Bluetooth"
                action: "Pair"
                onChosen: page.ask(modelData.id, name)
            }
        }
    }

    Flickable {
        id: content
        anchors.left: side.right
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.leftMargin: 24
        anchors.rightMargin: 20
        anchors.topMargin: 22
        anchors.bottomMargin: page.view === "permissions" ? 44 : 18
        contentHeight: Math.max(height, body.implicitHeight + (bottom.visible ? bottom.height + 14 : 0))
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        Column {
            id: body
            width: parent.width
            spacing: 14
            enabled: !page.waiting && !page.host.busy
            Row {
                width: parent.width
                spacing: 8
                Kit.Icon {
                    id: tick
                    visible: page.view === "permissions"
                    name: "check"
                    edge: Math.round(18 * page.factor)
                    anchors.verticalCenter: parent.verticalCenter
                    tint: Kit.Theme.stateOk
                }
                Words {
                    width: parent.width - (tick.visible ? tick.width + 8 : 0)
                    font.pixelSize: Kit.Theme.title
                    font.weight: Font.DemiBold
                    text: page.view === "search" ? "Pair a phone" : page.view === "empty" ? "No phone yet"
                          : page.view === "different" ? "Nothing was paired"
                          : page.view === "permissions" ? page.deviceName + " is paired" : "Pick your phone"
                }
            }
            Column {
                visible: page.view === "search"
                width: parent.width
                spacing: 8
                Repeater {
                    model: ["Put Tiger Shell or KDE Connect on the phone.",
                            "Open it. Turn on Bluetooth, or join the same Wi-Fi.",
                            "Pick this desk there, or pick the phone here."]
                    delegate: Row {
                        required property int index
                        required property string modelData
                        width: parent.width
                        Words { width: 22; text: parent.index + 1; color: Kit.Theme.codeCommand; font.family: Kit.Theme.mono }
                        Words { width: parent.width - 22; wrapMode: Text.Wrap; text: parent.modelData; color: Kit.Theme.textSecondary }
                    }
                }
            }
            Column {
                visible: page.view === "empty"
                width: parent.width
                spacing: 14
                Repeater {
                    model: [["Is the app open on the phone?", "It must be on the screen the first time."],
                            ["Are both on the same Wi-Fi?", "Hotel and cafe Wi-Fi often keep devices apart. Bluetooth works there."],
                            ["Still nothing?", "Turn the phone’s Bluetooth off and on, then look again."]]
                    delegate: Column {
                        required property var modelData
                        width: parent.width
                        spacing: 2
                        Words { font.pixelSize: Kit.Theme.body; font.weight: Font.Medium; text: parent.modelData[0] }
                        Words { width: parent.width; color: Kit.Theme.textSecondary; text: parent.modelData[1]; wrapMode: Text.Wrap }
                    }
                }
            }
            Column {
                visible: page.view === "phones"
                width: parent.width
                spacing: 14
                Group { wireless: false; devices: page.nearby; visible: !page.noRadio }
                Group { wireless: true; devices: page.wireless }
                Repeater {
                    model: page.phones.filter(d => !d.links.length)
                    delegate: PhoneRow {
                        required property var modelData
                        name: modelData.name
                        detail: "KDE Connect"
                        action: "Pair"
                        onChosen: page.ask(modelData.id, name)
                    }
                }
            }
            PhoneRow {
                visible: page.view === "compare"
                name: page.deviceName
                detail: "Asking to pair"
            }
            Rectangle {
                visible: page.view === "compare" || page.view === "waiting"
                width: parent.width
                height: Math.max((page.view === "waiting" ? 60 : 68) * page.factor, question.implicitHeight + 24)
                color: Kit.Theme.accentSoft
                radius: 10
                Column {
                    id: question
                    anchors.verticalCenter: parent.verticalCenter
                    x: 16
                    width: actions.x - 24
                    spacing: 2
                    Words {
                        width: parent.width
                        font.pixelSize: page.view === "waiting" ? Kit.Theme.body : Kit.Theme.label
                        font.weight: page.view === "waiting" ? Font.Medium : Font.Normal
                        text: page.view === "waiting" ? "Now press Pair on the phone" : "Does the phone show this too?"
                        color: page.view === "waiting" ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                        wrapMode: Text.Wrap
                    }
                    Words {
                        width: parent.width
                        visible: page.view === "compare"
                        text: page.code ? page.code.slice(0,4) + " " + page.code.slice(4) : "Waiting…"
                        font.family: Kit.Theme.mono
                        font.pixelSize: Kit.Theme.title
                        font.weight: Font.Medium
                        wrapMode: Text.Wrap
                    }
                    Words {
                        visible: page.view === "waiting"
                        text: "It waits 30 seconds. Then you can ask again."
                        color: Kit.Theme.textSecondary
                        width: parent.width
                        wrapMode: Text.Wrap
                    }
                }
                Row {
                    id: actions
                    spacing: 8
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    Kit.Button {
                        text: page.view === "waiting" ? "Cancel" : "They don’t"
                        onClicked: page.answer(false)
                    }
                    Kit.Button {
                        visible: page.view === "compare"
                        enabled: !!page.code
                        text: "They match"
                        kind: "primary"
                        onClicked: page.answer(true)
                    }
                }
            }
            Words {
                visible: page.view === "compare"
                text: "Only continue if all eight characters match."
                color: Kit.Theme.textTertiary
                width: parent.width
                wrapMode: Text.Wrap
            }
            Column {
                visible: page.view === "different"
                width: parent.width
                spacing: 14
                Words {
                    text: "Different codes mean another device answered. Move away from other phones, or use a Wi-Fi you trust, then try again."
                    font.pixelSize: Kit.Theme.body
                    color: Kit.Theme.textSecondary
                    width: parent.width
                    wrapMode: Text.Wrap
                }
                Kit.Button { text: "Look again"; kind: "primary"; onClicked: page.look() }
            }
            PhoneRow {
                visible: page.view === "timeout" || page.view === "refused"
                name: page.deviceName + (page.view === "refused" ? " declined" : " did not answer")
                detail: "Wake the phone and keep the app open."
                problem: true
                action: page.phones.some(d => d.id === page.target) ? "Ask again" : "Look again"
                onChosen: if (action === "Ask again") page.ask(page.target, page.deviceName); else page.look()
            }
            Column {
                visible: page.view === "permissions"
                width: parent.width
                Repeater {
                    model: page.options
                    delegate: RowLayout {
                        id: option
                        required property var modelData
                        readonly property string key: modelData[0]
                        readonly property bool available: typeof page.choices[key] === "boolean"
                        width: parent.width
                        height: Math.max(40 * page.factor, explanation.implicitHeight + 8)
                        spacing: 12
                        Kit.Icon { name: option.modelData[1]; tint: Kit.Theme.accentBase }
                        Column {
                            id: explanation
                            Layout.fillWidth: true
                            spacing: 1
                            Words { width: parent.width; text: option.modelData[2]; wrapMode: Text.Wrap }
                            Sub {
                                width: parent.width
                                text: option.available ? option.modelData[3] : "Unavailable on this link"
                                wrapMode: Text.Wrap
                            }
                        }
                        Kit.Switch {
                            Accessible.name: option.modelData[2]
                            enabled: option.available
                            checked: !!page.choices[option.key]
                            onAsked: on => {
                                const changed = Object.assign({}, page.choices)
                                changed[option.key] = on
                                page.choices = changed
                            }
                        }
                    }
                }
            }
            Words {
                visible: !!page.host.note
                text: page.host.note
                color: Kit.Theme.stateWarn
                width: parent.width
                wrapMode: Text.Wrap
            }
        }
        RowLayout {
            id: bottom
            visible: page.view === "search" || page.view === "empty" || page.view === "permissions"
                     || (page.view === "phones" && page.noRadio)
            y: content.contentHeight - height
            width: parent.width
            spacing: 8
            enabled: !page.waiting
            Kit.Button { visible: page.view === "empty"; text: "Look again"; kind: "primary"; onClicked: page.look() }
            Kit.Button {
                visible: page.view === "empty"
                text: "Open the manual"
                onClicked: Qt.openUrlExternally(page.host.info.manual)
            }
            Words {
                Layout.fillWidth: true
                visible: page.view !== "empty"
                color: page.view === "search" ? Kit.Theme.textSecondary : Kit.Theme.textTertiary
                wrapMode: Text.Wrap
                text: page.view === "permissions" ? "Change these any time in Phone."
                      : page.noRadio ? "This computer has no Bluetooth. Wi-Fi is enough."
                      : page.radioOff ? "Looking on Wi-Fi…" : "Looking on Wi-Fi and Bluetooth…"
            }
            Item { visible: page.view === "empty"; Layout.fillWidth: true }
            Kit.Button {
                visible: page.view === "permissions"
                enabled: !!page.host.current.reachable
                text: "Done"
                kind: "primary"
                onClicked: page.finish()
            }
        }
    }
}
