pragma ComponentBehavior: Bound
import QtQuick
import QtQml.Models
import org.kde.plasma.private.volume 0.1 as Pulse

Item {
    id: outputs
    property var rows: []
    Instantiator {
        id: sinks
        model: Pulse.SinkModel {}
        onObjectAdded: Qt.callLater(outputs.refresh)
        onObjectRemoved: Qt.callLater(outputs.refresh)
        delegate: QtObject {
            required property var model
            readonly property var device: model.PulseObject
            readonly property var row: {
                if (!device || device.name === "auto_null") return null
                const hdmi = /hdmi/i.test(device.name + " " + device.description)
                const headphones = /headphone|headset|bluez/i.test(device.name + " " + device.formFactor)
                const speaker = !hdmi && !headphones && /built.in|internal/i.test(device.description)
                return {name: speaker ? "This computer" : device.description || device.name,
                        glyph: hdmi ? "monitor" : headphones ? "headphones" : "speaker-high",
                        hint: hdmi ? "Over HDMI" : device.default ? Math.round(device.volume * 100 / 65536) + "%" : "",
                        active: !!device.default, device: device}
            }
            onRowChanged: Qt.callLater(outputs.refresh)
        }
    }
    function refresh() {
        const list = []
        for (let i = 0; i < sinks.count; ++i) {
            const row = sinks.objectAt(i)?.row
            if (row) list.push(row)
        }
        rows = list
    }
    function select(row) {
        if (row.device) row.device.default = true
    }
}
