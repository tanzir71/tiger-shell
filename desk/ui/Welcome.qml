pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Welcome to Tiger Shell"
    width: Math.min(600 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(430 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    property int step: 0
    property string language: "en"
    property string keyboard: "us"
    property string themeId: ""
    property var choices: []
    property string message: ""
    property bool busy: false
    property bool failed: false
    property var session: ({})
    signal tryQuestion()
    readonly property var headings: ["Language and keyboard", "Choose a theme", "Save your work",
                                     "Connect your phone", "Try the launcher"]
    readonly property var actions: ["Save language and keyboard", "Use this theme", "Open storage", "Choose a phone", "Try this question"]

    function go(index) {
        step = index
        message = ""
        failed = false
        if (index === 1) Kit.Theme.call("State", ["look"], data => {
            if (root.step !== 1) return
            if (!data.themes) { root.failed = true; root.message = data.message; return }
            root.choices = data.themes.filter(item => ["monsoon", "padma", "jonaki", "neel"].includes(item.id))
            root.themeId = data.theme
        })
    }
    onVisibleChanged: if (visible && !busy) {
        go(0)
        Kit.Theme.call("State", ["stick"], data => root.session = data)
    }
    function choose() {
        if (busy) return
        if (step === 4) {
            hide()
            tryQuestion()
            return
        }
        const request = [
            ["welcome", "language", {language: language, keyboard: keyboard}],
            ["look", "theme", {id: themeId}],
            ["stick", "setup", {}],
            ["phone", "pair", {}]
        ][step]
        busy = true
        failed = false
        message = step < 2 ? "Saving…" : "Opening…"
        Kit.Theme.act(request[0], request[1], request[2], data => {
            root.busy = false
            if (!data.ok) { root.failed = true; root.message = data.message; return }
            const previous = root.step
            root.go(previous + 1)
            if (previous < 2) root.message = data.message
        })
    }

    component Line: Text {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textSecondary
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 26
        spacing: 15
        RowLayout {
            Layout.fillWidth: true
            Line { text: "Welcome to Tiger Shell"; font.weight: Font.Medium }
            Line { text: (root.step + 1) + " of 5"; horizontalAlignment: Text.AlignRight }
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: 5
                Rectangle {
                    required property int index
                    Layout.fillWidth: true
                    implicitHeight: 3
                    color: index <= root.step ? Kit.Theme.accentBase : Kit.Theme.surfaceRaised
                }
            }
        }
        Line {
            text: root.headings[root.step]
            font.pixelSize: Kit.Theme.title
            font.weight: Font.DemiBold
            color: Kit.Theme.textPrimary
        }
        C.ScrollView {
            id: body
            Layout.fillHeight: true
            Layout.fillWidth: true
            clip: true
            C.ScrollBar.vertical: Kit.ScrollBar {
                parent: body
                x: body.width - width
                height: body.availableHeight
            }
            contentWidth: availableWidth
            ColumnLayout {
                width: body.availableWidth
                spacing: 12
                enabled: !root.busy
                ColumnLayout {
                    visible: root.step === 0
                    Layout.fillWidth: true
                    spacing: 10
                    Line { text: "Choose the language for apps that have a translation." }
                    RowLayout {
                        Kit.Button { text: "English"; checked: root.language === "en"; onClicked: root.language = "en" }
                        Kit.Button { text: "বাংলা"; checked: root.language === "bn"; onClicked: root.language = "bn" }
                    }
                    Line { text: "Keyboard · Fcitx 5 keeps your other layouts." }
                    RowLayout {
                        Repeater {
                            model: [["us", "English (US)"], ["probhat", "Probhat"], ["khipro", "Khipro"]]
                            Kit.Button {
                                required property var modelData
                                text: modelData[1]
                                checked: root.keyboard === modelData[0]
                                onClicked: root.keyboard = modelData[0]
                            }
                        }
                    }
                }
                GridLayout {
                    visible: root.step === 1
                    columns: 2
                    Layout.fillWidth: true
                    Repeater {
                        model: root.choices
                        Kit.Button {
                            id: preview
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: Math.round(62 * Kit.Theme.scale)
                            checked: root.themeId === modelData.id
                            text: modelData.name
                            onClicked: root.themeId = modelData.id
                            contentItem: RowLayout {
                                Image {
                                    Layout.preferredWidth: 68
                                    Layout.preferredHeight: 42
                                    source: preview.modelData.image
                                    sourceSize.width: 160
                                    fillMode: Image.PreserveAspectCrop
                                    clip: true
                                }
                                Line { text: preview.text; color: Kit.Theme.textPrimary }
                            }
                        }
                    }
                }
                Line {
                    visible: root.step === 2
                    text: !root.session.live ? "Your files are saved on this computer. Skip this step."
                         : root.session.saved ? "Your saved space is open. Storage shows how much room is left."
                         : root.session.mode === "Touch nothing" ? "Restart into Leave no trace before changing storage."
                         : "This session is temporary. Make encrypted space, then restart into My desk. Copy anything you need from this session before you restart."
                }
                Line {
                    visible: root.step === 3
                    text: "Open the phone app on the same Wi-Fi or use Bluetooth. Compare the code on both screens before you accept. Choose what your phone may share."
                }
                Line {
                    visible: root.step === 4
                    text: "Ask the launcher: what is on my network"
                    color: Kit.Theme.textPrimary
                    font.pixelSize: Kit.Theme.section
                }
                Line { visible: root.step === 4; text: "You’ll see the results before you choose one. The question runs no commands." }
                Line { visible: root.step === 4; text: "Super and Space finds everything else." }
            }
        }
        Line {
            visible: root.message.length > 0
            text: root.message
            color: root.failed ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
        }
        RowLayout {
            Layout.fillWidth: true
            enabled: !root.busy
            Kit.Button { text: "Back"; visible: root.step > 0; onClicked: root.go(root.step - 1) }
            Item { Layout.fillWidth: true }
            Kit.Button {
                text: root.step === 4 ? "Finish" : "Skip"
                onClicked: root.step === 4 ? root.hide() : root.go(root.step + 1)
            }
            Kit.Button {
                text: root.actions[root.step]
                kind: "primary"
                enabled: (root.step !== 1 || root.choices.some(t => t.id === root.themeId))
                         && (root.step !== 2 || (!!root.session.live && root.session.mode !== "Touch nothing"))
                onClicked: root.choose()
            }
        }
    }
}
