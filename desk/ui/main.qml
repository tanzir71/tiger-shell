import QtQuick

QtObject {
    id: host
    readonly property Look look: Look {}
    readonly property var windows: ({look: look})
    property Connections signalsFromDesk: Connections {
        target: desk
        function onShowWindow(name) {
            if (Object.hasOwnProperty.call(host.windows, name)) host.windows[name].toggle()
        }
    }
}
