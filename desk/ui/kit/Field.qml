import QtQuick
import QtQuick.Controls.Basic as C

C.TextField {
    id: field
    // A magnifier at the left and, once there are words, a way to clear them at the right (R19.5).
    property bool search: false
    // A list's own filter clears with Escape and needs no button (Choice.qml, R22.10).
    property bool clears: search
    implicitHeight: Math.max(32, Theme.body + 14)
    implicitWidth: 220
    leftPadding: search ? 32 : 10
    rightPadding: clears && text.length > 0 ? 30 : 10
    selectByMouse: true
    focusPolicy: Qt.StrongFocus
    // Off: the same fill, fainter words (R19.5).
    color: enabled ? Theme.textPrimary : Theme.textTertiary
    placeholderTextColor: enabled ? Theme.textTertiary : Qt.alpha(Theme.textTertiary, .55)
    selectionColor: Theme.accentBase
    selectedTextColor: Theme.accentOn
    font.family: Theme.family
    font.pixelSize: Theme.body
    Accessible.name: placeholderText
    // Focus shows as the accent cursor, as in 1.3 and 2.6; the field keeps its fill.
    cursorDelegate: Rectangle {
        width: 2
        color: Theme.accentBase
        visible: field.cursorVisible
    }
    background: Rectangle {
        radius: 6
        color: field.enabled ? Theme.surfaceRaised : Qt.alpha(Theme.surfaceRaised, .55)
        Icon {
            visible: field.search
            x: 10
            anchors.verticalCenter: parent.verticalCenter
            name: "magnifying-glass"
            edge: 14
            tint: Theme.textSecondary
        }
    }
    C.AbstractButton {
        visible: field.clears && field.text.length > 0
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        width: 32
        height: parent.height
        focusPolicy: Qt.NoFocus
        Accessible.name: "Clear"
        onClicked: field.clear()
        contentItem: Item {
            Icon { anchors.centerIn: parent; name: "x"; edge: 11; tint: Theme.textSecondary }
        }
    }
}
