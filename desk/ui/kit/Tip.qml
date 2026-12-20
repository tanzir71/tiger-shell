import QtQuick
import QtQuick.Controls.Basic as C

// A name on hover (R19.10): 24 high, corner 6, two lines at most and 220 wide, with the keys if there are
// any. After 400 ms in windows; the bar and dock set delay 0. For a name, not for help.
// Use it as a child of the part it names: Kit.Tip { text: "Copy command"; visible: parent.hovered }
C.ToolTip {
    id: tip
    property var keys: []
    delay: 400
    timeout: -1
    margins: 6
    leftPadding: 8
    rightPadding: 8
    topPadding: label.lineCount > 1 ? 6 : 4
    bottomPadding: topPadding
    // Key caps are 18 high and stand 1 px over the words' line, so the tip stays 24.
    contentItem: Item {
        implicitWidth: label.width + (caps.visible ? caps.width + 8 : 0)
        implicitHeight: label.height
        Text {
            id: label
            width: Math.min(implicitWidth, 204 - (caps.visible ? caps.width + 8 : 0))
            text: tip.text
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            font.family: Theme.family
            font.pixelSize: Theme.label
            color: Theme.textPrimary
        }
        Row {
            id: caps
            x: label.width + 8
            visible: tip.keys.length > 0
            anchors.verticalCenter: parent.verticalCenter
            spacing: 4
            Repeater {
                model: tip.keys
                Key {
                    required property string modelData
                    text: modelData
                }
            }
        }
    }
    background: Item {
        Rectangle {
            x: 0
            y: 2
            width: parent.width
            height: parent.height
            radius: 7
            color: Qt.alpha("black", .2)
        }
        Rectangle {
            anchors.fill: parent
            radius: 6
            color: Theme.surfaceMenu
        }
    }
}
