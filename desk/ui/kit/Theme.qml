pragma Singleton
import QtQuick

QtObject {
    id: theme
    function formatSize(bytes) {
        const units = ["B", "KB", "MB", "GB", "TB", "PB"]
        for (let i = 0; i < units.length; ++i) {
            const factor = bytes < 10 ? 10 : 1
            const rounded = Math.round(bytes * factor) / factor
            if (rounded < 1000 || i === units.length - 1) return rounded + " " + units[i]
            bytes /= 1000
        }
    }
    readonly property var colours: desk.appearance
    // Nothing owns the desk's name on the bus: windows show Down.qml instead of what they had (R19.9).
    readonly property bool serviceDown: !!desk.down
    readonly property bool restarting: !!desk.restarting
    readonly property color surfaceWindow: colours.surfaceWindow
    // The same in every theme (tokens.json fixed): the island, and the dot of a recording.
    readonly property color islandSurface: colours.islandSurface
    readonly property color islandInk: colours.islandInk
    readonly property color islandMuted: colours.islandMuted
    readonly property color islandChosen: colours.islandChosen
    readonly property color stateRecord: colours.stateRecord
    readonly property color surfaceSidebar: colours.surfaceSidebar
    readonly property color surfaceRaised: colours.surfaceRaised
    readonly property color surfaceMenu: colours.surfaceMenu
    readonly property color surfaceBar: colours.surfaceBar
    readonly property color surfaceHover: colours.surfaceHover
    readonly property color surfaceTerminal: colours.surfaceTerminal
    readonly property color textPrimary: colours.textPrimary
    readonly property color textSecondary: colours.textSecondary
    readonly property color textTertiary: colours.textTertiary
    readonly property color lineHairline: colours.lineHairline
    readonly property color lineStrong: colours.lineStrong
    readonly property color accentBase: colours.accentBase
    readonly property color accentSoft: colours.accentSoft
    readonly property color accentOn: colours.accentOn
    readonly property color accentLive: colours.accentLive
    readonly property color stateStop: colours.stateStop
    readonly property color stateOk: colours.stateOk
    readonly property color stateWarn: colours.stateWarn
    readonly property color codeCommand: colours.codeCommand
    readonly property color codeFlag: colours.codeFlag
    readonly property color codeValue: colours.codeValue
    readonly property real scale: colours.scale
    readonly property string family: "Geist"
    readonly property string mono: "Geist Mono"
    readonly property int caption: Math.round(11 * scale)
    readonly property int label: Math.round(12 * scale)
    readonly property int body: Math.round(13 * scale)
    readonly property int section: Math.round(15 * scale)
    readonly property int title: Math.round(20 * scale)
    readonly property int rowHeight: Math.max(26, label + 10)
    readonly property int listHeight: Math.max(42, body + caption + 14)

    // A command as styled text, coloured by part: the program, its flags, and the values.
    function formatCommand(line, program, flag, value) {
        let first = true
        const chunks = line.match(/\s+|(?:[^\s"'\\]+|\\.|"(?:\\.|[^"\\])*"|'[^']*')+|./g) || []
        return chunks.map(function(word) {
            if (/^\s+$/.test(word)) return word.replace(/\n/g, "<br>").replace(/ /g, "&nbsp;")
            const ink = first ? program : word.startsWith("-") ? flag : value
            first = false
            const safe = word.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
            return "<font color=\"" + ink + "\">" + safe + "</font>"
        }).join("")
    }
    function command(line) { return formatCommand(line, codeCommand, codeFlag, codeValue) }

    property var callbacks: ({})
    function call(method, args, done) {
        const ticket = desk.request(method, args)
        if (done) callbacks[ticket] = done
        return ticket
    }
    function act(area, action, args, done) {
        return call("Act", [area, action, JSON.stringify(args)], done)
    }
    property Connections responses: Connections {
        target: desk
        function onReply(ticket, data) {
            const callback = theme.callbacks[ticket]
            delete theme.callbacks[ticket]
            if (callback) callback(data)
        }
    }
}
