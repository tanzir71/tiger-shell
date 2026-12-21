pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.notificationmanager as Notices
import org.kde.pipewire.monitor as PipeWire
import org.kde.plasma.private.volume 0.1 as Pulse

RowLayout {
    id: strip
    required property var bridge
    property var storage: ({})
    property bool dictating: false
    property int elapsed: -1
    property string problem: ""
    property bool listening: false
    property string adapter: ""
    property string vpn: ""
    property string phone: ""
    property var phoneView: ({})
    property string practice: ""
    readonly property bool recording: elapsed >= 0
    readonly property bool quiet: Notices.Server.inhibited || quietSettings.notificationsInhibitedUntil > Date.now()
    Notices.Settings { id: quietSettings }
    readonly property bool live: storage.live === true
    spacing: 0

    function refresh(area) {
        if (area === "phoneextras") bridge.state(area, d => strip.phoneView = d.view || ({}))
        if (area === "practice") bridge.state("practice", d => {
            strip.practice = (d.sites || []).filter(site => site.ready).map(site => site.name).join(", ")
        })
        if (area === "panel" || area === "controls") adapterUpdate.restart()
        if (area === "networks") bridge.state("networks", d => {
            strip.vpn = (d.vpns || []).filter(v => v.active).map(v => v.name).join(", ")
        })
        if (area === "phone") bridge.state("phone", d => {
            const devices = (d.devices || []).filter(p => p.paired && p.reachable && p.links?.includes("bluetooth"))
            strip.phone = devices.map(p => p.name).join(", ")
        })
        if (area === "stick") bridge.state("stick", d => {
            if (d.ok !== false) strip.storage = d
        })
        if (area === "speech") bridge.state("speech", d => { strip.dictating = d.phase === "listening" })
        if (area === "capture") bridge.state("capture", d => {
            strip.elapsed = d.busy && d.mode === "record" && typeof d.elapsed === "number" ? d.elapsed : -1
            if (strip.elapsed < 0) strip.problem = ""
        })
    }
    Component.onCompleted: {
        refresh("practice")
        refresh("stick")
        refresh("speech")
        refresh("capture")
        refresh("panel")
        refresh("networks")
        refresh("phone")
        refresh("phoneextras")
    }
    Connections {
        target: strip.bridge
        function onChanged(area) {
            if (area === "speech") speechUpdate.start()
            else strip.refresh(area)
        }
    }
    Timer { id: speechUpdate; interval: 200; onTriggered: strip.refresh("speech") }
    Timer {
        id: adapterUpdate
        interval: 240
        onTriggered: strip.bridge.act("panel", "indicators", {}, result => {
            strip.adapter = result.listening || ""
        })
    }
    Timer { running: strip.recording; interval: 1000; repeat: true; onTriggered: ++strip.elapsed }
    Timer { running: strip.live; interval: 30000; repeat: true; onTriggered: strip.refresh("stick") }

    // Observe the desktop's media models. There is no microphone or screen capture here.
    PipeWire.MediaMonitor { id: screen; role: PipeWire.MediaRole.Screen }
    Pulse.SourceModel { id: sources }
    Instantiator {
        id: streams
        model: Pulse.SourceOutputModel {}
        function update() {
            let active = false
            for (let i = 0; i < count; ++i) {
                if (objectAt(i)?.running) active = true
            }
            strip.listening = active
        }
        onObjectAdded: Qt.callLater(update)
        onObjectRemoved: Qt.callLater(update)
        delegate: QtObject {
            required property var model
            readonly property bool running: !model.Corked && !model.Muted
            onRunningChanged: Qt.callLater(streams.update)
        }
    }
    BarIcon {
        desk: strip.bridge
        visible: !!strip.adapter
        glyph: "broadcast"
        ink: desk.warning
        hint: strip.adapter + " is listening"
        onClicked: desk.call("Toggle", ["control"], () => {})
    }
    BarIcon {
        desk: strip.bridge
        visible: !!strip.vpn
        glyph: "lock-simple"
        hint: "VPN: " + strip.vpn
        onClicked: desk.call("Toggle", ["connections"], () => {})
    }
    BarIcon {
        desk: strip.bridge
        visible: !!strip.phone
        glyph: "bluetooth-connected"
        ink: desk.accent
        hint: strip.phone
        onClicked: desk.call("Toggle", ["phone"], () => {})
    }
    BarIcon {
        desk: strip.bridge
        visible: !!strip.practice
        glyph: "flask"
        ink: desk.secondary
        hint: "Practice sites running · " + strip.practice
        onClicked: desk.call("Toggle", ["toolbox.practice"], () => {})
    }
    BarIcon {
        id: stick
        desk: strip.bridge
        visible: strip.live
        readonly property var dataRow: strip.storage
        readonly property bool missing: !!dataRow.missing
        readonly property bool protectedMode: dataRow.mode === "Touch nothing"
        readonly property bool temporary: !protectedMode && !dataRow.saved
        readonly property bool low: dataRow.low ?? (dataRow.total > 0 &&
            (dataRow.free < 5e9 || dataRow.free * 20 < dataRow.total))
        readonly property string freeLabel: dataRow.freeLabel || (dataRow.free / 1e9).toFixed(1) + " GB left"
        glyph: missing ? "warning" : protectedMode ? "fingerprint" : temporary ? "eye-slash" : "usb"
        ink: missing ? desk.palette.stateStop || desk.warning : protectedMode || temporary ? desk.secondary
           : low ? desk.warning : desk.ok
        words: missing ? ink : protectedMode || temporary ? desk.ink : low ? ink : desk.secondary
        text: missing ? "Stick is out" : protectedMode ? "Touch nothing" : temporary ? "No trace"
            : low ? freeLabel : desk.showSaved ? "Saved" : ""
        hint: missing ? "Put the stick back" : protectedMode ? "Drives here stay closed"
            : temporary ? "Nothing from this session is kept" : low ? freeLabel + " on this stick" : dataRow.usage || ""
        onClicked: desk.call("Toggle", ["stick"], () => {})
    }
    BarIcon {
        desk: strip.bridge
        visible: strip.recording || screen.runningCount > (strip.phoneView.id ? 1 : 0)
        glyph: "record"
        ink: desk.palette.stateRecord || desk.warning
        words: desk.ink
        mono: true
        text: strip.recording ? Math.floor(strip.elapsed / 60) + ":" + String(strip.elapsed % 60).padStart(2, "0") : ""
        hint: strip.problem || (strip.recording ? "Press to stop recording" : "The screen is being shared")
        onClicked: {
            if (strip.recording) desk.act("capture", "stop", {}, d => {
                strip.problem = d.ok ? "" : d.message
            })
        }
    }
    BarIcon {
        desk: strip.bridge
        visible: !!strip.phoneView.id
        glyph: "record"
        ink: desk.palette.stateRecord || desk.warning
        text: "Phone"
        hint: "Stop showing this screen on " + (strip.phoneView.name || "the phone")
        onClicked: desk.act("phoneextras", "stop", {id:strip.phoneView.id}, () => strip.refresh("phoneextras"))
    }
    BarIcon {
        desk: strip.bridge
        readonly property bool active: strip.dictating || strip.listening
        visible: active || sources.defaultSource?.muted === true
        glyph: active ? "microphone" : "microphone-slash"
        ink: active ? desk.palette.stateRecord || desk.warning : desk.muted
        hint: strip.dictating ? "SayDraft is listening" : active ? "The microphone is in use" : "Microphone is off"
        onClicked: desk.call("Toggle", ["control"], () => {})
    }
    BarIcon {
        desk: strip.bridge
        visible: strip.quiet
        glyph: "bell-slash"
        ink: desk.muted
        hint: "Notices paused"
        onClicked: desk.call("Toggle", ["control"], () => {})
    }
}
