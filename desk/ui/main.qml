import QtQuick
import QtQml as Qml
import "." as DeskUI

QtObject {
    id: host
    readonly property Look look: Look {}
    readonly property Launcher launcher: Launcher {}
    readonly property Xray xray: Xray {}
    readonly property Capture capture: Capture {}
    readonly property Speak speak: Speak {}
    readonly property Toolbox toolbox: Toolbox {}
    readonly property Cheats cheats: Cheats {}
    readonly property Phone phone: Phone {}
    readonly property Arrivals arrivals: Arrivals {}
    readonly property DeskUI.Connections networks: DeskUI.Connections {}
    readonly property var windows: ({look: look, launcher: launcher, capture: capture, connections: networks,
                                     toolbox: toolbox, cheats: cheats, phone: phone, arrivals: arrivals})
    property Qml.Connections signalsFromDesk: Qml.Connections {
        target: desk
        function onShowWindow(name) {
            if (name.startsWith("toolbox:")) host.toolbox.openLesson(name.slice(8))
            else if (name.startsWith("recipe:")) host.toolbox.openRecipe(name.slice(7))
            else if (name === "phone:pair") host.phone.pair()
            else if (name.startsWith("arrivals:")) host.arrivals.reveal(name.slice(9))
            else if (Object.hasOwnProperty.call(host.windows, name)) host.windows[name].toggle()
        }
    }
}
