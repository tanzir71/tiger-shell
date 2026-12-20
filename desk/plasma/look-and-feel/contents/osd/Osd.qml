import QtQuick
import org.kde.layershell 1.0 as LayerShell

Window {
    id: pill
    property bool full: false
    property string glyph: ""
    property string label: ""
    property int level: 0
    property int limit: 0
    readonly property real factor: desk.appearance.scale
    readonly property color ink: desk.appearance.islandInk
    color: "transparent"
    visible: false
    width: Math.min(Screen.width - 24, Math.ceil(limit ? 232 * factor : 60 * factor + words.implicitWidth))
    height: Math.round(40 * factor)
    flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | Qt.WindowTransparentForInput
    LayerShell.Window.scope: "tiger-shell"
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.exclusionZone: full ? -1 : 0
    LayerShell.Window.margins.top: full ? 14 : 8
    LayerShell.Window.activateOnShow: false
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone

    function present(icon, text, value, maximum, fullScreen) {
        full = fullScreen
        level = value
        limit = maximum
        glyph = icon.startsWith("audio-volume-") ? (limit ? "speaker-high" : "speaker-slash")
              : icon.startsWith("microphone-sensitivity-") ? (limit ? "microphone" : "microphone-slash")
              : icon === "video-display-brightness" ? "sun" : "keyboard"
        label = limit ? String(level) : glyph === "speaker-slash" ? "Sound is off"
              : glyph === "microphone-slash" ? "Microphone is off"
              : /^(bn|bd|bangla|bengali)\b/i.test(text) ? "বাংলা" : text
        show()
        timeout.restart()
    }
    Timer { id: timeout; interval: 1200; onTriggered: pill.hide() }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: desk.appearance.islandSurface
        Image {
            x: Math.round(16 * pill.factor)
            anchors.verticalCenter: parent.verticalCenter
            width: x
            height: width
            sourceSize.width: width * 2
            source: pill.glyph ? "image://tiger/" + pill.glyph + "/" + pill.ink.toString().slice(-6) : ""
        }
        Rectangle {
            x: Math.round(44 * pill.factor)
            anchors.verticalCenter: parent.verticalCenter
            width: Math.round(134 * pill.factor)
            height: Math.round(4 * pill.factor)
            radius: height / 2
            visible: pill.limit > 0
            color: "#2a2b2f"
            Rectangle {
                height: parent.height
                width: pill.limit ? Math.round(parent.width * pill.level / pill.limit) : 0
                color: pill.ink
                radius: parent.radius
            }
        }
        Text {
            id: words
            anchors.right: parent.right
            anchors.rightMargin: Math.round(16 * pill.factor)
            anchors.verticalCenter: parent.verticalCenter
            width: Math.min(implicitWidth, pill.width - 60 * pill.factor)
            font.family: pill.label === "বাংলা" ? "Noto Sans Bengali" : "Geist"
            font.pixelSize: Math.round((pill.limit ? 11 : 12) * pill.factor)
            color: pill.limit ? desk.appearance.islandMuted : pill.ink
            text: pill.label
            textFormat: Text.PlainText
            elide: Text.ElideRight
        }
    }
}
