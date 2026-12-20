import QtQuick
import org.kde.kirigami as K

Window {
    flags: Qt.BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowTransparentForInput
    color: "transparent"
    visible: outline.active
    x: outline.geometry.x
    y: outline.geometry.y
    width: outline.geometry.width
    height: outline.geometry.height
    Rectangle {
        anchors.fill: parent
        anchors.margins: 10
        radius: 12
        color: Qt.alpha(K.Theme.highlightColor, .17)
    }
}
