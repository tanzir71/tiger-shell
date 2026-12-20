pragma ComponentBehavior: Bound
import QtQuick
import QtQml.Models
import org.kde.plasma.networkmanagement as NM
import org.kde.plasma.workspace.dbus as DBus

// NetworkManager owns the connection and its secrets. Observe the list it
// already has, without asking for another scan each time the popup opens.
Item {
    id: source
    required property var bridge
    readonly property bool available: devices.wirelessDeviceAvailable
    readonly property bool wired: connection.connectionIcon.startsWith("network-wired")
    NM.ConnectionIcon { id: connection }
    readonly property bool powered: available && switches.wirelessEnabled && switches.networkingEnabled
    readonly property bool blocked: !switches.wirelessHwEnabled
    readonly property bool portal: status.connectivity === 2
    property var rows: []
    property var attempt: null
    signal finished(string problem)
    onPoweredChanged: if (!powered && attempt) finish("")
    NM.AvailableDevices { id: devices }
    NM.EnabledConnections { id: switches }
    NM.NetworkStatus { id: status }
    NM.Handler {
        id: handler
        onConnectionActivationFailed: (path, message) => {
            if (!source.attempt || (source.attempt.path && source.attempt.path !== path)) return
            source.finish(/password|secret|authentication/i.test(message) ?
                "That password is not right. Check capitals." : "Could not join. Check the connection and try again.")
        }
    }
    readonly property string manager: "org.freedesktop.NetworkManager"
    DBus.SignalWatcher {
        busType: DBus.BusType.System
        service: source.manager
        path: source.attempt?.device || "/"
        iface: "org.freedesktop.NetworkManager.Device"
        function dbusStateChanged(state, before, reason) {
            if (!source.attempt || state !== 120) return
            source.finish(reason === 7 ? "That password is not right. Check capitals."
                                       : "Could not join. Check the connection and try again.")
        }
    }
    Instantiator {
        id: networks
        model: NM.NetworkModel {}
        onObjectAdded: Qt.callLater(source.collect)
        onObjectRemoved: Qt.callLater(source.collect)
        delegate: QtObject {
            required property var model
            readonly property var row: {
                if (model.Type !== NM.Enums.Wireless || !model.Name) return null
                const security = model.SecurityType
                const open = security === NM.Enums.NoneSecurity
                const enterprise = [NM.Enums.WpaEap, NM.Enums.Wpa2Eap, NM.Enums.Wpa3SuiteB192,
                                    NM.Enums.DynamicWep, NM.Enums.Leap, NM.Enums.UnknownSecurity].includes(security)
                const name = String(model.Name)
                return {
                    id: JSON.stringify([String(model.DevicePath), name, security]),
                    name: name, strength: Number(model.Signal || 0), open: open,
                    secured: !open && security !== NM.Enums.OWE, enterprise: enterprise,
                    saved: !!model.Uuid, active: model.ConnectionState === NM.Enums.Activated,
                    busy: model.ConnectionState === NM.Enums.Activating,
                    absent: model.ItemType === NM.NetworkModelItem.UnavailableConnection,
                    path: String(model.ConnectionPath || ""), device: String(model.DevicePath || ""),
                    specific: String(model.SpecificPath || "")
                }
            }
            onRowChanged: Qt.callLater(source.collect)
        }
    }
    function collect() {
        const next = []
        for (let i = 0; i < networks.count; ++i) {
            const row = networks.objectAt(i)?.row
            if (row && (row.saved || !row.absent)) next.push(row)
        }
        next.sort((a, b) => Number(b.active) - Number(a.active) || Number(a.absent) - Number(b.absent)
                  || b.strength - a.strength || Number(b.saved) - Number(a.saved) || a.name.localeCompare(b.name))
        rows = next.filter((r, i) => next.findIndex(other => other.id === r.id) === i)
        if (!attempt) return
        const chosen = rows.find(r => attempt.hidden ? r.name === attempt.name && r.device === attempt.device : r.id === attempt.id)
        if (attempt.cancelled && chosen?.path) { leave(chosen); finish("") }
        else if (chosen?.active) finish("")
        else if (chosen?.busy && chosen.path) attempt.path = chosen.path
        else if (attempt.path && chosen && !chosen.busy && attempt.started)
            finish("Could not join. Check the connection and try again.")
        if (attempt && chosen?.busy) attempt.started = true
    }
    function finish(message) {
        attempt = null
        finished(message)
    }
    function toggle() { handler.enableWireless(!powered) }
    function leave(row) { handler.deactivateConnection(row.path, row.device) }
    function join(row, password) {
        attempt = Object.assign({}, row)
        if (row.saved && !password) handler.activateConnection(row.path, row.device, row.specific)
        else handler.addAndActivateConnection(row.device, row.specific, password)
    }
    function hidden(name, password) {
        const request = {hidden: true, name: name}
        attempt = request
        bridge.act("networks", "hidden", {name: name, password: password}, result => {
            if (request.cancelled && result.active) { deactivate(result.active); return }
            if (attempt !== request) return
            if (!result.ok) { finish(result.message); return }
            attempt = Object.assign({}, request, {activePath: result.active, device: result.device})
            collect()
        })
    }
    function deactivate(path) {
        DBus.SystemBus.asyncCall({service: manager, path: "/org/freedesktop/NetworkManager", iface: manager,
            member: "DeactivateConnection", signature: "(o)", arguments: [path]},
            () => {}, () => finished("Could not stop joining. Check Connections."))
    }
    function stop() {
        if (!attempt) return
        if (attempt.hidden) {
            if (attempt.activePath) deactivate(attempt.activePath)
            else attempt.cancelled = true
        } else if (attempt.path) leave(attempt)
        else {
            // A new profile can take a moment to appear. Only stop that profile.
            attempt.cancelled = true
            return
        }
        finish("")
    }
}
