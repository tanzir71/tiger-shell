import QtQuick
import QtQuick.Controls.Basic as C

// Reparent the live sidebar here so searches, selection and scroll position survive a resize.
C.Popup {
    required property bool compact
    popupType: C.Popup.Item
    width: Math.min(parent.width, Theme.grow(256))
    height: parent.height
    padding: 0
    margins: 0
    modal: true
    focus: true
    closePolicy: C.Popup.CloseOnEscape | C.Popup.CloseOnPressOutside
    onCompactChanged: if (!compact) close()
    C.Overlay.modal: Rectangle { color: Qt.alpha("#000000", .45) }
    background: Rectangle { color: Theme.surfaceSidebar }
}
