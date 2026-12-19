import QtQuick

QtObject {
    id: host
    readonly property Look look: Look {}
    readonly property Launcher launcher: Launcher {}
    readonly property Xray xray: Xray {}
    readonly property var windows: ({look: look, launcher: launcher})
    property Connections signalsFromDesk: Connections {
        target: desk
        function onShowWindow(name) {
            if (Object.hasOwnProperty.call(host.windows, name)) host.windows[name].toggle()
        }
    }
}
