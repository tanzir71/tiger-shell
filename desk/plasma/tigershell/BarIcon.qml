pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as C
import QtQuick.Layouts
import org.kde.kirigami as K

C.AbstractButton {
    id: indicator
    required property var desk
    required property string glyph
    required property string hint
    property color ink: desk.ink
    property color words: ink
    property bool mono: false
    property bool symbolic: false
    implicitWidth: contentItem.implicitWidth + 12
    implicitHeight: Math.min(30, Math.round(24 * desk.scale))
    leftPadding: 6
    rightPadding: 6
    hoverEnabled: true
    Accessible.name: hint
    background: Rectangle {
        radius: 6
        color: indicator.visualFocus ? indicator.desk.palette.surfaceHover || indicator.desk.raised : "transparent"
    }
    contentItem: RowLayout {
        spacing: 5
        K.Icon {
            source: indicator.symbolic ? indicator.glyph : indicator.desk.icon(indicator.glyph)
            isMask: true
            color: indicator.ink
            Layout.preferredWidth: Math.min(20, Math.round(15 * indicator.desk.scale))
            Layout.preferredHeight: Layout.preferredWidth
        }
        Text {
            visible: !!text
            text: indicator.text
            textFormat: Text.PlainText
            color: indicator.words
            font.family: indicator.mono ? "Geist Mono" : "Geist"
            font.pixelSize: Math.round(12 * indicator.desk.scale)
        }
    }
    BarHint { button: indicator; bridge: indicator.desk; text: indicator.hint }
}
