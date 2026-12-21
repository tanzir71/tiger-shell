import QtQuick
import QtQml as Qml
import "." as DeskUI
import "kit" as Kit

QtObject {
    id: host
    readonly property Loader feedback: Loader {
        source: desk.feedbackUrl
        onLoaded: desk.listenForFeedback()
    }
    property int lastKey: 0
    readonly property Look look: Look {}
    readonly property Launcher launcher: Launcher {
        onLookInToolbox: words => { host.toolbox.example(words); host.toolbox.show(); host.toolbox.requestActivate() }
    }
    readonly property Xray xray: Xray {}
    readonly property Capture capture: Capture {}
    readonly property KeptSheet kept: KeptSheet {}
    readonly property Cover cover: Cover {}
    readonly property Speak speak: Speak {}
    readonly property Toolbox toolbox: Toolbox {}
    readonly property Cheats cheats: Cheats {
        onPressTile: (sheet, row) => host.shortcut.fromSheet(sheet, row)
    }
    readonly property DeskUI.Shortcut shortcut: DeskUI.Shortcut {
        fullVisible: host.cheats.visible
        onFullSheet: host.cheats.toggle()
        onEdit: (sheet, row) => host.shortcutSettings.edit(sheet, row)
    }
    readonly property ShortcutSettings shortcutSettings: ShortcutSettings {}
    readonly property Phone phone: Phone {}
    readonly property PhoneView phoneView: PhoneView {}
    readonly property var arrivals: phone.arrivals
    readonly property Watch watch: Watch {}
    readonly property Stick stick: Stick { onSendFiles: host.phone.chooseFiles() }
    readonly property Leave leave: Leave {}
    // Questions with no window of ours in front (R27.2).
    readonly property Kit.QuestionWindow asking: Kit.QuestionWindow {}
    readonly property Welcome welcome: Welcome {
        onTryQuestion: host.launcher.tryQuestion()
    }
    property Timer firstLogin: Timer {
        interval: 1200
        running: true
        property int attempts: 0
        onTriggered: {
            const result = desk.firstLogin()
            if (result === "show" && !host.welcome.visible) host.welcome.toggle()
            if (result === "pending" && ++attempts < 180) restart()
        }
    }
    readonly property DeskUI.Connections networks: DeskUI.Connections {}
    readonly property var windows: ({look: look, launcher: launcher, capture: capture, connections: networks,
                                     toolbox: toolbox, cheats: cheats, phone: phone, arrivals: arrivals,
                                     watch: watch, stick: stick, welcome: welcome, kept: kept})
    property Qml.Connections signalsFromDesk: Qml.Connections {
        target: desk
        function onFeedback(icon, text, value, maximum) {
            const key = ++host.lastKey
            Kit.Theme.call("State", ["front"], data => {
                if (key === host.lastKey && host.feedback.item)
                    host.feedback.item.present(icon, text, value, maximum, !!data.fullScreen)
            })
        }
        function onShowWindow(name) {
            if (name === "shortcut") host.shortcut.openByKey()
            else if (name.startsWith("shortcut.list:")) {
                const app = name.slice(14)
                Kit.Theme.act("cheats", "lists", {}, data => {
                    const list = data.lists?.find(item => item.app === app)
                    if (list) host.shortcutSettings.edit(list, null)
                })
            }
            else if (name === "shortcut.settings") {
                host.shortcut.hide()
                Kit.Theme.call("State", ["cheats"], data => {
                    if (data.ok !== false) host.shortcutSettings.edit(data, null)
                })
            }
            else if (name.startsWith("shortcut.point:")) {
                if (host.shortcutSettings.testingMouse && host.shortcutSettings.identifyMapped()) return
                const xy = name.split(":")[1].split(",")
                host.shortcut.point(Number(xy[0]), Number(xy[1]))
            }
            else if (name === "kept") host.kept.present()
            else if (name.startsWith("cover:")) host.cover.present(name.slice(6))
            else if (name === "leave") host.leave.present()
            else if (name.startsWith("toolbox:")) host.toolbox.openLesson(name.slice(8))
            else if (name.startsWith("tool:")) host.toolbox.openLesson(name.slice(5), false)
            else if (name.startsWith("toolbox.")) host.toolbox.openSection(name.slice(8))
            else if (name === "phone.send") host.phone.chooseFiles()
            else if (name.startsWith("recipe:")) host.toolbox.openRecipe(name.slice(7))
            else if (name === "phone:pair") host.phone.pair()
            else if (name === "phone:settings") host.phone.settings()
            else if (name.startsWith("connections:")) host.networks.reveal(name.slice(12))
            else if (name === "stick:setup") host.stick.openSetup()
            else if (name.startsWith("arrivals:")) host.arrivals.reveal(name.slice(9))
            else if (name.startsWith("watch:alarm:")) host.watch.showAlarm(name.slice(12))
            else if (name.startsWith("watch:")) host.watch.rename(name.slice(6, 38), name.slice(39))
            else if (Object.hasOwnProperty.call(host.windows, name)) host.windows[name].toggle()
        }
    }
}
