import QtQuick

Rectangle {
    // A key name as KDE writes it. The cap says Super, never Meta, and arrows as words (R19.12).
    property string text: ""
    readonly property string words: ({Meta: "Super", Return: "Enter", Escape: "Esc", Up: "Up", Down: "Down",
                                      Left: "Left", Right: "Right", "↑": "Up", "↓": "Down", "←": "Left", "→": "Right",
                                      Control: "Ctrl", Del: "Delete", Ins: "Insert"})[text] || text
    implicitWidth: label.implicitWidth + 12
    implicitHeight: label.implicitHeight + 6
    radius: 4
    // See-through, as in 2.3 and 1.3, so a key cap shows on a raised tile as well as on a window.
    color: Qt.alpha(Theme.textPrimary, .09)
    Text {
        id: label
        anchors.centerIn: parent
        font.family: Theme.mono
        font.pixelSize: Theme.caption
        textFormat: Text.PlainText
        color: Theme.textSecondary
        text: parent.words
    }
}
