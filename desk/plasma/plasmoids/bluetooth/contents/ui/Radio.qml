pragma ComponentBehavior: Bound
import QtQuick
import org.kde.bluezqt as Bluez

Item {
    id: radio
    readonly property var adapter: Bluez.Manager.usableAdapter || Bluez.Manager.adapters[0] || null
    readonly property bool available: Bluez.Manager.adapters.length > 0
    readonly property bool powered: adapter?.powered ?? false
    readonly property var devices: {
        const rows = []
        for (const device of Bluez.Manager.devices) {
            if (device.blocked || device.adapter !== adapter) continue
            const type = ({"audio-headset": "Headphones", "audio-headphones": "Headphones",
                          "input-keyboard": "Keyboard", "input-mouse": "Mouse", phone: "Phone"})[device.icon]
            rows.push({device: device, id: device.ubi, name: device.friendlyName || device.name || "Bluetooth device",
                       paired: device.paired, connected: device.connected, type: type || "Bluetooth device"})
        }
        return rows
    }
    property var searching: null
    property string problem: ""
    function observe(call) {
        problem = ""
        if (!call) return
        const done = () => {
            if (call.errorText) problem = "Check that the device is nearby and ready."
        }
        if (call.isFinished) done()
        else call.finished.connect(done)
    }
    function connectDevice(row) {
        observe(row.connected ? row.device.disconnectFromDevice() : row.device.connectToDevice())
    }
    function toggle() { if (adapter) adapter.powered = !adapter.powered }
    function discover(wanted) {
        if (searching && (!wanted || !powered || searching !== adapter)) {
            searching.stopDiscovery()
            searching = null
        }
        if (wanted && !searching && powered) {
            searching = adapter
            observe(adapter.startDiscovery())
        }
    }
    Component.onDestruction: if (searching) searching.stopDiscovery()
}
