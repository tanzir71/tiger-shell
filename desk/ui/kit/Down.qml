import QtQuick
import QtQuick.Layouts

// The one card for "the desk service stopped" (R19.9), at the top of any window of ours. Window.qml and
// Panel.qml show it over everything while Theme.serviceDown, so no window shows a raw bus message.
Rectangle {
    id: root
    implicitHeight: 55
    radius: 10
    color: Theme.surfaceRaised
    Accessible.role: Accessible.AlertMessage
    Accessible.name: title.text + ". " + line.text
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 10
        spacing: 12
        Icon {
            name: "warning"
            edge: 16
            tint: Theme.stateWarn
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Text {
                id: title
                Layout.fillWidth: true
                text: "The desk service stopped"
                textFormat: Text.PlainText
                font.family: Theme.family
                font.pixelSize: Theme.body
                font.weight: Font.Medium
                color: Theme.textPrimary
                elide: Text.ElideRight
            }
            Text {
                id: line
                Layout.fillWidth: true
                text: Theme.restarting ? "Starting it again. This window comes back when it starts."
                                       : "Your apps and files are fine. This window comes back when it starts."
                textFormat: Text.PlainText
                font.family: Theme.family
                font.pixelSize: Theme.label
                color: Theme.textSecondary
                wrapMode: Text.Wrap
            }
        }
        Button {
            kind: "primary"
            text: Theme.restarting ? "Starting…" : "Start it again"
            enabled: !Theme.restarting
            onClicked: desk.restart()
        }
    }
}
