import QtQuick

QtObject {
    id: host
    readonly property Look look: Look {}
    readonly property Launcher launcher: Launcher {}
    readonly property Xray xray: Xray {}
    readonly property Capture capture: Capture {}
    readonly property var windows: ({look: look, launcher: launcher, capture: capture})
    property Connections signalsFromDesk: Connections {
        target: desk
        function onShowWindow(name) {
            if (Object.hasOwnProperty.call(host.windows, name)) host.windows[name].toggle()
        }
    }
}
