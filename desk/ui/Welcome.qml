pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Welcome"
    width: Math.min(600 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(404 * Kit.Theme.scale, screen.desktopAvailableHeight - 80)
    property int step: 0
    property string language: "en"
    property string keyboard: "us"
    property string retry: ""
    property string themeId: ""
    property var choices: []
    property string message: ""
    property bool busy: false
    property var session: ({})
    signal tryQuestion()

    readonly property var medium: session.medium || ({})
    readonly property bool temporary: session.live === true && !session.saved
    readonly property bool privateBoot: ["Leave no trace", "Touch nothing"].includes(session.mode)
    readonly property bool setup: temporary && !privateBoot && !session.missing && !medium.hasStorage
    readonly property string storageTitle: session.missing ? "Stick is out"
        : privateBoot ? "Nothing is kept this time" : session.saved ? "Your work is saved" : "Save your work"
    readonly property string storageHint: session.missing ? "Put the stick back."
        : privateBoot ? "You started in " + session.mode + ". Everything goes when you shut down."
        : session.saved ? (!session.live ? "Tiger Shell is installed on this computer, so files stay here."
            : session.encrypted ? "This stick has a locked space, and it is open." : "Your files stay on this stick.")
        : medium.hasStorage ? "Saving is off. Another partition already occupies the stick."
        : setup ? "Right now everything goes when you shut down. Set up a locked space on the stick to keep it."
        : "Checking the stick…"
    readonly property string heading: ["Language and keyboard", "Choose a theme", storageTitle,
                                       "Connect your phone", "Ask for what you want"][step]
    readonly property string hint: ["You can change both later in Settings.",
        "The desk behind this window changes as you press.", storageHint,
        "Use it as a trackpad, a keyboard and a microphone. Send files both ways.",
        "Press Super and Space anywhere, then say it in your own words."][step]

    function go(index) {
        step = index
        message = ""
        retry = ""
        body.contentY = 0
        if (index === 0) Qt.callLater(() => sample.forceActiveFocus())
        else sample.clear()
        if (index === 1 || index === 2) {
            Kit.Theme.call("State", [index === 1 ? "look" : "stick"], data => {
                if (root.step !== index) return
                if (data.ok === false) { root.message = data.message; return }
                if (index === 2) root.session = data
                else {
                    root.choices = (data.themes || []).filter(item => ["monsoon", "padma", "jonaki", "neel"].includes(item.id))
                    root.themeId = data.theme
                }
            })
        }
    }
    onVisibleChanged: {
        if (visible && !busy) go(0)
        if (!visible) sample.clear()
    }
    function change(area, action, args, done) {
        if (busy) return
        busy = true
        message = ""
        Kit.Theme.act(area, action, args, data => {
            root.busy = false
            if (!data.ok) { root.message = data.message; return }
            if (root.visible) done()
        })
    }
    function selectKeyboard(layout) {
        retry = layout
        sample.forceActiveFocus()
        change("welcome", "keyboard", {keyboard: layout}, () => {
            root.keyboard = layout
            root.retry = ""
            sample.forceActiveFocus()
        })
    }
    function choose() {
        if (step === 0) change("welcome", "language", {language: language}, () => root.go(1))
        else if (step === 2 && setup) change("stick", "setup", {}, () => root.go(3))
        else if (step === 3) change("phone", "pair", {}, () => root.go(4))
        else if (step === 4) { hide(); tryQuestion() }
        else go(step + 1)
    }

    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        lineHeightMode: Text.FixedHeight
        lineHeight: font.pixelSize + (font.pixelSize === Kit.Theme.title ? 6 : font.pixelSize === Kit.Theme.body ? 5 : 4)
        color: Kit.Theme.textPrimary
        wrapMode: Text.Wrap
    }
    component Options: Row {
        id: options
        required property var entries
        required property string selection
        signal chosen(string value)
        spacing: 6
        Repeater {
            model: options.entries
            Kit.Button {
                id: option
                required property var modelData
                enabled: !root.busy
                text: modelData[1]
                checked: options.selection === modelData[0]
                implicitHeight: 34 * Kit.Theme.scale
                implicitWidth: caption.implicitWidth + 24 + (checked ? 21 : 0)
                onClicked: options.chosen(modelData[0])
                contentItem: Row {
                    spacing: 8
                    Words { id: caption; anchors.verticalCenter: parent.verticalCenter; text: option.text }
                    Kit.Icon {
                        visible: option.checked
                        anchors.verticalCenter: parent.verticalCenter
                        name: "check"
                        edge: 13
                        tint: Kit.Theme.accentBase
                    }
                }
            }
        }
    }
    component KeysHint: RowLayout {
        property string first
        property string hint
        spacing: 4
        Kit.Key { text: parent.first; Layout.preferredHeight: Kit.Theme.caption + 7 }
        Kit.Key { text: "Space"; Layout.preferredHeight: Kit.Theme.caption + 7 }
        Words { Layout.leftMargin: 4; text: parent.hint; color: Kit.Theme.textSecondary }
    }
    component Card: Rectangle {
        default property alias childrenInCard: stack.data
        radius: 10
        color: Kit.Theme.surfaceRaised
        width: parent.width
        height: stack.implicitHeight + 28
        ColumnLayout {
            id: stack
            x: 16
            y: 14
            width: parent.width - 32
            spacing: 10
        }
    }

    RowLayout {
        x: 24
        y: 18
        width: root.width - 48
        spacing: 6
        Repeater {
            model: 5
            Rectangle {
                required property int index
                Layout.fillWidth: true
                implicitHeight: 3
                radius: 2
                color: index <= root.step ? Kit.Theme.accentBase : Kit.Theme.lineStrong
            }
        }
        Words {
            Layout.leftMargin: 8
            text: (root.step + 1) + " of 5"
            font.pixelSize: Kit.Theme.caption
            color: Kit.Theme.textTertiary
        }
    }

    Flickable {
        id: body
        x: 12
        y: 48
        width: root.width - 24
        height: footer.y - y - 8
        contentWidth: width
        contentHeight: page.height
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        C.ScrollBar.vertical: Kit.ScrollBar {}
        Column {
            id: page
            x: 12
            width: parent.width - 24
            spacing: 16
            Column {
                width: parent.width
                spacing: 3
                Words { text: root.heading; font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold }
                Words { width: parent.width; text: root.hint; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.body }
            }
            Column {
                width: parent.width
                visible: root.step === 0
                spacing: 6
                Words { text: "Words on screen"; font.weight: Font.Medium }
                Options {
                    entries: [["en", "English"], ["bn", "বাংলা"]]
                    selection: root.language
                    onChosen: value => root.language = value
                }
                Words {
                    visible: root.language === "bn"
                    text: "Apps change the next time you sign in."
                    color: Kit.Theme.textSecondary
                }
                Item { width: 1; height: 4 }
                Words { text: "Keyboard"; font.weight: Font.Medium }
                Flow {
                    width: parent.width
                    spacing: 14
                    Options {
                        entries: [["us", "English (US)"], ["probhat", "Probhat"], ["khipro", "Khipro"]]
                        selection: root.keyboard
                        onChosen: value => root.selectKeyboard(value)
                    }
                    KeysHint {
                        visible: !root.message
                        first: "Ctrl"
                        hint: "switches between them"
                        height: 34 * Kit.Theme.scale
                    }
                }
                Item { visible: !root.message; width: 1; height: 4 }
                Words { visible: !root.message; text: "Try it here"; font.weight: Font.Medium }
                Kit.Field {
                    id: sample
                    width: parent.width
                    visible: !root.message
                    placeholderText: "Type something"
                }
                RowLayout {
                    visible: !!root.message && !!root.retry
                    width: parent.width
                    spacing: 8
                    Kit.Icon { name: "info"; edge: 14; tint: Kit.Theme.stateWarn }
                    Words { Layout.fillWidth: true; text: root.message; color: Kit.Theme.stateWarn }
                    Kit.Button {
                        kind: "link"
                        implicitHeight: Kit.Theme.label + 4
                        topPadding: 0
                        bottomPadding: 0
                        rightPadding: 0
                        text: "Try again"
                        onClicked: root.selectKeyboard(root.retry)
                    }
                }
            }
            Grid {
                visible: root.step === 1
                x: -6
                columns: 2
                columnSpacing: 4
                rowSpacing: 8
                Repeater {
                    model: root.choices
                    Kit.Button {
                        id: tile
                        required property var modelData
                        enabled: !root.busy
                        width: (page.width - 16) / 2
                        height: 108 * Kit.Theme.scale
                        padding: 6
                        leftPadding: 6
                        rightPadding: 6
                        text: modelData.name
                        surface: Kit.Theme.surfaceWindow
                        checked: root.themeId === modelData.id
                        onClicked: root.change("look", "theme", {id: modelData.id}, () => root.themeId = modelData.id)
                        background: Rectangle {
                            id: base
                            radius: 10
                            color: tile.checked || tile.marked ? Kit.Theme.accentSoft
                                : tile.lit ? Kit.Theme.surfaceHover : Kit.Theme.surfaceWindow
                        }
                        contentItem: Item {
                            Image {
                                width: parent.width
                                height: parent.height - 24 * Kit.Theme.scale
                                source: tile.modelData.image
                                sourceSize.width: 500
                                fillMode: Image.PreserveAspectCrop
                                clip: true
                                Rectangle {
                                    anchors.fill: parent
                                    anchors.margins: -5
                                    radius: 12
                                    color: "transparent"
                                    border.width: 5
                                    border.color: base.color
                                }
                                Rectangle {
                                    x: 10
                                    y: parent.height - 28
                                    width: 41
                                    height: 18
                                    radius: 6
                                    color: tile.modelData.id === "padma" ? "white" : "#b8060a0e"
                                    Row {
                                        anchors.centerIn: parent
                                        spacing: 4
                                        Repeater {
                                            model: ["accentBase", "codeFlag",
                                                ["neel", "jonaki"].includes(tile.modelData.id) ? "codeValue" : "stateWarn"]
                                            Rectangle {
                                                required property string modelData
                                                width: 7
                                                height: 7
                                                radius: 4
                                                color: tile.modelData.colours[modelData]
                                            }
                                        }
                                    }
                                }
                            }
                            Words { x: 4; anchors.bottom: parent.bottom; text: tile.text }
                            Kit.Icon {
                                visible: tile.checked
                                x: parent.width - width - 4
                                anchors.bottom: parent.bottom
                                name: "check"
                                edge: 14
                                tint: Kit.Theme.accentBase
                            }
                        }
                    }
                }
            }
            Card {
                visible: root.step === 2 && root.privateBoot && !root.session.missing
                Words { text: "Want to keep your work?"; font.pixelSize: Kit.Theme.body; font.weight: Font.Medium }
                Words {
                    Layout.fillWidth: true
                    color: Kit.Theme.textSecondary
                    text: "Restart and choose My desk. Set up saving there. Copy what you need to another drive first."
                }
            }
            Card {
                id: space
                visible: root.step === 2 && (root.setup || !!root.session.saved) && !root.privateBoot
                readonly property var info: root.setup ? root.medium : root.session
                RowLayout {
                    spacing: 8
                    Kit.Icon {
                        name: root.session.live ? "usb" : "hard-drives"
                        tint: root.session.encrypted ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                    }
                    Words {
                        Layout.fillWidth: true
                        font.pixelSize: Kit.Theme.body
                        font.weight: root.session.live ? Font.Medium : Font.Normal
                        text: !root.session.live ? "This computer" : root.setup ? root.medium.name || "This stick"
                            : root.session.encrypted ? "Saved and locked" : "Saved on this stick"
                    }
                    Words {
                        color: Kit.Theme.textSecondary
                        text: root.setup ? root.medium.freeLabel || "Check space in Storage" : root.session.usage || ""
                    }
                }
                Rectangle {
                    visible: !!root.session.live && space.info.total > 0
                    Layout.fillWidth: true
                    implicitHeight: 4
                    radius: 2
                    color: Kit.Theme.lineStrong
                    Rectangle {
                        height: 4
                        radius: 2
                        color: Kit.Theme.accentBase
                        width: parent.width * (space.info.total ?
                            (root.setup ? 1 - space.info.free / space.info.total : space.info.used / space.info.total) : 0)
                    }
                }
                Words {
                    visible: root.setup
                    Layout.fillWidth: true
                    text: "Uses the free part. The desk itself is not touched."
                    color: Kit.Theme.textSecondary
                }
            }
            RowLayout {
                visible: root.step === 2 && root.setup
                width: parent.width
                spacing: 8
                Kit.Icon { name: "info"; edge: 14; tint: Kit.Theme.textSecondary }
                Words {
                    Layout.fillWidth: true
                    color: Kit.Theme.textSecondary
                    text: "You choose a passphrase. Nobody can reset it, so write it down somewhere safe."
                }
            }
            Rectangle {
                visible: root.step === 3
                width: parent.width
                height: phone.height + 12
                radius: 10
                color: Kit.Theme.surfaceRaised
                Column {
                    id: phone
                    x: 14
                    y: 6
                    Repeater {
                        model: [["mouse", "Move the pointer and type from the sofa"],
                                ["folder", "Drop a file on one, find it on the other"], ["bell", "See messages on the desk"]]
                        RowLayout {
                            required property var modelData
                            height: 38 * Kit.Theme.scale
                            spacing: 12
                            Kit.Icon { name: parent.modelData[0]; tint: Kit.Theme.textSecondary }
                            Words { text: parent.modelData[1] }
                        }
                    }
                }
            }
            Card {
                visible: root.step === 4
                KeysHint { first: "Super"; hint: "opens this anywhere" }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: Kit.Theme.body + 19
                    radius: 6
                    color: Qt.alpha(Kit.Theme.textPrimary, .07)
                    RowLayout {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 10
                        spacing: 8
                        Kit.Icon { name: "magnifying-glass"; tint: Kit.Theme.textSecondary; edge: 14 }
                        Words {
                            font.pixelSize: Kit.Theme.body
                            text: "what is on my network"
                            Rectangle { x: parent.width + 1; width: 2; height: parent.height; color: Kit.Theme.accentBase }
                        }
                    }
                }
            }
            Words {
                visible: root.step >= 3
                width: parent.width
                color: Kit.Theme.textSecondary
                text: root.step === 3 ? "Works over Bluetooth or Wi-Fi. You choose what it may do."
                                      : "Nothing runs by itself. You see the line, and you press Enter."
            }
            RowLayout {
                visible: !!root.message && !root.retry
                width: parent.width
                spacing: 8
                Kit.Icon { name: "info"; edge: 14; tint: Kit.Theme.stateWarn }
                Words { Layout.fillWidth: true; text: root.message; color: Kit.Theme.stateWarn }
            }
        }
    }
    RowLayout {
        id: footer
        x: 24
        y: root.height - height - (root.step === 1 ? 9 : 18)
        width: root.width - 48
        spacing: 6
        enabled: !root.busy
        Kit.Button { text: "Back"; visible: root.step > 0; onClicked: root.go(root.step - 1) }
        Item { Layout.fillWidth: true }
        Kit.Button {
            text: root.step === 4 ? "Finish" : root.step === 3 || (root.step === 2 && root.setup) ? "Not now" : "Skip"
            onClicked: root.step === 4 ? root.hide() : root.go(root.step + 1)
        }
        Kit.Button {
            kind: "primary"
            text: root.step === 2 && root.setup ? "Set it up"
                : root.step === 3 ? "Pair a phone" : root.step === 4 ? "Try it" : "Continue"
            onClicked: root.choose()
        }
    }
    Row {
        anchors.horizontalCenter: parent.horizontalCenter
        y: footer.y + (footer.height - 5) / 2
        spacing: 5
        Repeater {
            model: 5
            Rectangle {
                required property int index
                width: 5
                height: 5
                radius: 3
                color: index === root.step ? Kit.Theme.accentBase : Kit.Theme.lineStrong
            }
        }
    }
}
