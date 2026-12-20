import QtQuick

// The one shape for "nothing here", "nothing matches", "it needs something first" and "it did not work"
// (R19.7): an icon, one line, one sentence, one button. The window centres it only when the whole pane is empty.
Column {
    id: root
    property string glyph: failed ? "warning" : "tray"
    property bool failed: false
    property string title: ""
    property string text: ""
    property string action: ""
    // Filled when the button is the way forward, quiet when it is one way among others.
    property bool primary: failed
    signal acted()
    spacing: 0
    Accessible.role: Accessible.StaticText
    Accessible.name: title + ". " + text
    Icon {
        anchors.horizontalCenter: parent.horizontalCenter
        name: root.glyph
        edge: 22
        tint: root.failed ? Theme.stateWarn : Theme.textTertiary
    }
    Item { width: 1; height: 10 }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(implicitWidth, root.width || implicitWidth)
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        text: root.title
        textFormat: Text.PlainText
        font.family: Theme.family
        font.pixelSize: Theme.body
        font.weight: Font.Medium
        color: Theme.textPrimary
    }
    Item { width: 1; height: 3; visible: root.text.length > 0 }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(implicitWidth, root.width || implicitWidth)
        visible: root.text.length > 0
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        text: root.text
        textFormat: Text.PlainText
        font.family: Theme.family
        font.pixelSize: Theme.label
        color: Theme.textSecondary
    }
    Item { width: 1; height: 12; visible: root.action.length > 0 }
    Button {
        anchors.horizontalCenter: parent.horizontalCenter
        visible: root.action.length > 0
        text: root.action
        kind: root.primary ? "primary" : "quiet"
        onClicked: root.acted()
    }
}
