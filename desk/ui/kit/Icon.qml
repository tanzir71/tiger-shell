import QtQuick

Image {
    property string name
    property color tint: Theme.textPrimary
    property int edge: Math.max(16, Theme.body + 3)
    width: edge
    height: edge
    sourceSize.width: edge * 2
    sourceSize.height: edge * 2
    source: name ? "image://tiger/" + name + "/" + tint.toString().slice(-6) : ""
    fillMode: Image.PreserveAspectFit
    Accessible.ignored: true
}
