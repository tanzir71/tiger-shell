import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts

C.AbstractButton {
    id: row
    property string detail: ""
    property string glyph: ""
    property string hint: ""
    property bool selected: checked
    property color surface: "transparent"
    property color ink: Theme.textPrimary
    property int corner: 6
    property int inset: 10
    property int typeSize: Theme.body
    implicitWidth: 280
    implicitHeight: Theme.listHeight
    padding: 0
    leftPadding: inset
    rightPadding: inset
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    Accessible.name: text
    Accessible.description: detail
    Keys.onReturnPressed: click()
    background: Rectangle {
        radius: row.corner
        color: row.down || row.selected || row.visualFocus ? Theme.accentSoft :
               row.hovered ? Theme.surfaceHover : row.surface
        Rectangle {
            visible: row.visualFocus
            height: parent.height - 12
            width: 3
            radius: 1
            color: Theme.accentBase
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    contentItem: RowLayout {
        spacing: 8
        Icon {
            name: row.glyph
            visible: name.length > 0
            tint: row.selected ? Theme.accentBase : row.ink
            Layout.preferredWidth: edge
            Layout.preferredHeight: edge
        }
        ColumnLayout {
            spacing: 1
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: row.text
                textFormat: Text.PlainText
                font.family: Theme.family
                font.pixelSize: row.typeSize
                color: row.enabled ? row.ink : Theme.textTertiary
                elide: Text.ElideRight
            }
            Text {
                Layout.fillWidth: true
                visible: row.detail.length > 0
                text: row.detail
                textFormat: Text.PlainText
                font.family: Theme.family
                font.pixelSize: Theme.caption
                color: Theme.textSecondary
                elide: Text.ElideRight
            }
        }
        Text {
            visible: row.hint.length > 0
            text: row.hint
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.caption
            color: Theme.textSecondary
        }
    }
}
