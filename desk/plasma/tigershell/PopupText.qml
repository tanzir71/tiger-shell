import QtQuick

Text {
    required property var bridge
    property int pixels: 12
    font.family: "Geist"
    font.pixelSize: Math.round(pixels * bridge.scale)
    textFormat: Text.PlainText
    color: bridge.palette.textPrimary || bridge.ink
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
