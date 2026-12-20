import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts

C.AbstractButton {
    id: row
    property string detail: ""
    property string glyph: ""
    property string appIcon: ""
    property string hint: ""
    property bool selected: checked
    property color surface: "transparent"
    property color ink: Theme.textPrimary
    // Row glyphs are grey in the pictures; the accent marks only the chosen row.
    property color glyphInk: Theme.textSecondary
    property int corner: 6
    // The glyph on a 26 raised tile, as the launcher's results in 1.3.
    property bool tile: false
    property int tileSize: 26
    property int inset: 10
    property int typeSize: Theme.body
    // The whole detail shows beside the list (the launcher's preview), so one line is enough here.
    property bool previewed: false
    // A button for the row's second job: it shows under the pointer or with focus (R19.6), or always.
    property string offer: ""
    property bool offerAlways: false
    signal acted()
    // What the row is waiting for, such as "Copying, 61%". Nothing spins.
    property string status: ""
    // "hover" or "focus" shows that look without the pointer or the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool lit: hovered || preview === "hover"
    readonly property bool marked: visualFocus || preview === "focus"
    implicitWidth: 280
    // 42 with two lines, 30 with one.
    implicitHeight: detail.length > 0 ? Theme.listHeight : Math.max(30, Theme.body + 12)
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
        color: row.down || row.selected || row.marked ? Theme.accentSoft :
               row.lit ? Theme.surfaceHover : row.surface
        Rectangle {
            visible: row.marked
            height: Math.min(26, parent.height - 8)
            width: 3
            radius: 2
            color: Theme.accentBase
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    contentItem: RowLayout {
        spacing: row.tile ? 12 : 10
        Rectangle {
            visible: row.glyph.length > 0
            color: row.tile ? Theme.surfaceRaised : "transparent"
            radius: 7
            Layout.preferredWidth: row.tile ? row.tileSize : mark.edge
            Layout.preferredHeight: row.tile ? row.tileSize : mark.edge
            Icon {
                id: mark
                visible: !row.appIcon
                anchors.centerIn: parent
                name: row.glyph
                edge: row.tile ? Math.round(row.tileSize * .54) : Math.max(16, Theme.body + 3)
                tint: !row.enabled ? Theme.textTertiary : (row.selected || row.marked) && !row.tile ? Theme.accentBase : row.glyphInk
            }
            Image {
                visible: !!row.appIcon
                anchors.fill: parent
                source: row.appIcon ? "image://tiger/app/" + row.appIcon : ""
            }
        }
        ColumnLayout {
            spacing: 2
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
            visible: row.status.length > 0
            text: row.status
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.label
            color: Theme.textSecondary
        }
        Text {
            visible: row.hint.length > 0 && !actionButton.visible && !row.status
            text: row.hint
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.caption
            color: Theme.textTertiary
        }
        Button {
            id: actionButton
            visible: row.offer.length > 0 && row.enabled && (row.offerAlways || row.lit || row.marked)
            text: row.offer
            focusPolicy: Qt.NoFocus
            onClicked: row.acted()
        }
    }
}
