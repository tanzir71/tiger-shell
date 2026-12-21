pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts

Rectangle {
    id: row
    required property string words
    required property string glyph
    required property string action
    property bool reversible: false
    signal accepted()
    signal kept()

    radius: 10
    implicitWidth: Theme.grow(392, Math.min(502, Screen.width - 64))
    implicitHeight: Math.max(48, layout.implicitHeight + 20)
    color: Theme.surfaceRaised
    RowLayout {
        id: layout
        anchors.verticalCenter: parent.verticalCenter
        x: 12
        width: parent.width - 20
        spacing: 10
        Icon { name: row.glyph; tint: row.reversible ? Theme.stateOk : Theme.stateStop }
        Text {
            Layout.fillWidth: true
            text: row.words
            textFormat: Text.PlainText
            color: Theme.textPrimary
            font.family: Theme.family
            font.pixelSize: Theme.body
            wrapMode: Text.Wrap
        }
        Button {
            text: row.action
            kind: row.reversible ? "quiet" : "stop"
            surface: Qt.alpha(Theme.textPrimary, .08)
            onClicked: row.accepted()
        }
        Button {
            visible: !row.reversible
            text: "Keep"
            surface: Qt.alpha(Theme.textPrimary, .08)
            onClicked: row.kept()
        }
    }
}
