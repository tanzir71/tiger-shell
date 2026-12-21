pragma ComponentBehavior: Bound

import QtQuick
import "Sizing.js" as Sizing
import org.kde.plasma.workspace.dbus as DBus
import org.kde.kirigami as K

// Stays visible with no size: Kirigami never fills in theme colours for a hidden item.
Item {
    id: bridge
    readonly property string service: "io.github.tanzir71.TigerShell"
    readonly property string path: "/io/github/tanzir71/TigerShell"
    readonly property string iface: service + ".Desk"
    readonly property color ink: K.Theme.textColor
    readonly property color muted: K.Theme.disabledTextColor
    // text.secondary: between ink and the tertiary grey the scheme calls disabled.
    readonly property color secondary: Qt.tint(muted, Qt.alpha(ink, .3))
    readonly property color accent: K.Theme.highlightColor
    readonly property color link: K.Theme.linkColor
    readonly property color onAccent: K.Theme.highlightedTextColor
    readonly property color ok: K.Theme.positiveTextColor
    readonly property color warning: K.Theme.neutralTextColor
    readonly property color raised: Qt.tint(K.Theme.backgroundColor, Qt.alpha(ink, .055))
    readonly property color chosen: Qt.tint(K.Theme.backgroundColor, Qt.alpha(accent, .18))
    // A running Plasma shell may keep its original defaultFont until next login.
    property int textSize: 0
    readonly property real scale: textSize ? textSize / 100 : Math.max(1, K.Theme.defaultFont.pointSize / 10)
    function grow(size, ceiling) { return Sizing.grow(size, scale, ceiling) }
    function hold(size, ceiling) { return Sizing.hold(size, ceiling) }
    readonly property int popupWidth: hold(Math.round(372 + 260 * (scale - 1)), Math.min(502, Screen.width - 64))
    readonly property real barSpace: Screen.width / scale
    readonly property bool showSaved: barSpace >= 1210
    readonly property bool showXray: barSpace >= 1080
    readonly property bool showDate: barSpace >= 950
    property var palette: ({})
    property int paletteTicket: 0
    function loadPalette() {
        const ticket = ++paletteTicket
        state("look", result => {
            if (!bridge || ticket !== bridge.paletteTicket) return
            if (result.colours) bridge.palette = result.colours
            if (result.textSize) bridge.textSize = result.textSize
        })
    }
    Component.onCompleted: loadPalette()
    onChanged: area => { if (area === "look") loadPalette() }
    // The desk's own line icons, as desk/install.sh and the look package place them. Draw with isMask.
    // Our line glyphs by theme name (tiger-<name> in both icon themes), so Kirigami.Icon tints them
    // with its color even under software rendering, where isMask does nothing.
    function icon(name: string): string { return "tiger-" + name }
    signal changed(string area)
    signal showWindow(string name)
    signal noticeArea(string area)

    DBus.SignalWatcher {
        busType: DBus.BusType.Session
        service: bridge.service
        path: bridge.path
        iface: bridge.iface
        function dbusChanged(area) { bridge.changed(area) }
        function dbusShowWindow(name) { bridge.showWindow(name) }
        function dbusNotice(payload) { bridge.noticeArea(JSON.parse(payload).area || "") }
    }
    function call(method, args, done) {
        DBus.SessionBus.asyncCall({
            service: service, path: path, iface: iface, member: method,
            // The Plasma D-Bus plugin reads the arguments as one structure, so the signature is in brackets.
            signature: "(" + args.map(v => typeof v === "boolean" ? "b" : "s").join("") + ")",
            arguments: args
        }, function(reply) {
            if (!bridge) return
            let result
            try {
                result = JSON.parse(reply.value)
            } catch (error) {
                result = {ok: false, message: "The desk returned an unreadable answer."}
            }
            done(result)
        }, function(reply) {
            if (!bridge) return
            done({ok: false, message: reply.error.message || "Start the Tiger Shell service and try again."})
        })
    }
    function state(area, done) { call("State", [area], done) }
    function act(area, action, args, done) { call("Act", [area, action, JSON.stringify(args)], done) }
}
