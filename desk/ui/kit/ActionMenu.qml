pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import "Sizing.js" as Sizing

// Installed beside Desk.qml too. The island and the desk supply their own palette.
C.Menu {
    id: menu
    required property color paper
    required property color ink
    required property color muted
    required property color accent
    required property color onAccent
    required property real textScale
    required property var actions
    property int edge: 200
    signal chosen(string action)
    // A layer-shell panel has no global origin for a second Wayland window.
    popupType: C.Popup.Item
    padding: 5
    spacing: 0
    width: Sizing.grow(edge, textScale, Math.min(502, Screen.width - 64))
    margins: 5
    background: Item {
        Rectangle {
            x: -1; y: 3
            width: parent.width + 2
            height: parent.height
            radius: 11
            color: Qt.alpha("#03080f", .22)
        }
        Rectangle { anchors.fill: parent; radius: 10; color: menu.paper }
    }
    Instantiator {
        model: menu.actions
        onObjectAdded: (index, item) => menu.insertItem(index, item)
        onObjectRemoved: (index, item) => menu.removeItem(item)
        delegate: C.MenuItem {
            id: item
            required property var modelData
            text: modelData.label
            enabled: !modelData.disabled
            readonly property int gap: modelData.divider ? 9 : 0
            implicitHeight: Sizing.grow(24, menu.textScale) + 2 + gap
            width: menu.availableWidth
            topPadding: gap
            bottomPadding: 0
            leftPadding: 8
            rightPadding: 8
            onTriggered: menu.chosen(modelData.id)
            background: Item {
                Rectangle {
                    visible: item.gap > 0
                    x: 8; y: 4
                    width: parent.width - 16
                    height: 1
                    color: Qt.alpha(menu.ink, .1)
                }
                Rectangle {
                    y: item.gap
                    width: parent.width
                    height: parent.height - y
                    radius: 6
                    color: item.enabled && item.highlighted ? menu.accent : "transparent"
                }
            }
            contentItem: Item {
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - hint.width - 6
                    elide: Text.ElideRight
                    text: item.text
                    textFormat: Text.PlainText
                    color: !item.enabled ? menu.muted : item.highlighted ? menu.onAccent : menu.ink
                    font.family: "Geist"
                    font.pixelSize: Math.round(12 * menu.textScale)
                }
                Text {
                    id: hint
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    text: item.modelData.key || ""
                    textFormat: Text.PlainText
                    color: item.enabled && item.highlighted ? menu.onAccent : menu.muted
                    font.family: "Geist Mono"
                    font.pixelSize: Math.round(11 * menu.textScale)
                }
            }
        }
    }
}
