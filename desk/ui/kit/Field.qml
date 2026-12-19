import QtQuick
import QtQuick.Controls.Basic as C

C.TextField {
    id: field
    implicitHeight: Math.max(32, Theme.body + 14)
    implicitWidth: 220
    leftPadding: 10
    rightPadding: 10
    selectByMouse: true
    focusPolicy: Qt.StrongFocus
    color: Theme.textPrimary
    placeholderTextColor: Theme.textTertiary
    selectionColor: Theme.accentBase
    selectedTextColor: Theme.accentOn
    font.family: Theme.family
    font.pixelSize: Theme.body
    Accessible.name: placeholderText
    background: Rectangle {
        radius: 6
        color: field.activeFocus ? Theme.accentSoft : Theme.surfaceRaised
    }
}
