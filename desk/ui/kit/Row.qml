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
    // Row glyphs are grey in the pictures; the accent marks only the chosen row.
    property color glyphInk: Theme.textSecondary
    property int corner: 6
    // The glyph on a 26 raised tile, as the launcher's results in 1.3.
    property bool tile: false
    property int inset: 10
    property int typeSize: Theme.body
    // The whole detail shows beside the list (the launcher's preview), so one line is enough here.
    property bool previewed: false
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
        spacing: row.tile ? 12 : 8
        Rectangle {
            visible: row.glyph.length > 0
            color: row.tile ? Theme.surfaceRaised : "transparent"
            radius: 7
            Layout.preferredWidth: row.tile ? 26 : mark.edge
            Layout.preferredHeight: row.tile ? 26 : mark.edge
            Icon {
                id: mark
                anchors.centerIn: parent
                name: row.glyph
                edge: row.tile ? 14 : Math.max(16, Theme.body + 3)
                tint: row.selected && !row.tile ? Theme.accentBase : row.enabled ? row.glyphInk : Theme.textTertiary
            }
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
                objectName: row.previewed ? "previewed" : ""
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
            color: Theme.textTertiary
        }
    }
}
