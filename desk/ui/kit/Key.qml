import QtQuick

Rectangle {
    property alias text: label.text
    implicitWidth: label.implicitWidth + 12
    implicitHeight: label.implicitHeight + 6
    radius: 4
    color: Theme.surfaceHover
    Text {
        id: label
        anchors.centerIn: parent
        font.family: Theme.mono
        font.pixelSize: Theme.caption
        textFormat: Text.PlainText
        color: Theme.textSecondary
    }
}
