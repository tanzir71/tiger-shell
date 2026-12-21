pragma ComponentBehavior: Bound

import QtQuick
import "kit" as Kit

Rectangle {
    id: card
    required property string glyph
    required property string heading
    required property string detail
    required property string action
    property int progress: -1
    signal chosen()
    radius: 10
    implicitHeight: Math.max(52, words.implicitHeight + 20)
    color: Kit.Theme.surfaceRaised
    Kit.Icon {
        name: card.glyph
        tint: Kit.Theme.textSecondary
        edge: 16
        x: 14
        anchors.verticalCenter: parent.verticalCenter
    }
    Column {
        id: words
        x: 42
        anchors.verticalCenter: parent.verticalCenter
        width: Math.max(1, (button.visible ? button.x : counter.x) - x - 10)
        spacing: 1
        Text {
            width: parent.width
            text: card.heading
            font.family: Kit.Theme.family
            font.weight: Font.Medium
            font.pixelSize: Kit.Theme.label
            color: Kit.Theme.textPrimary
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
        }
        Text {
            width: parent.width
            text: card.detail
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.caption
            color: Kit.Theme.textSecondary
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
        }
    }
    Kit.Button {
        id: button
        visible: card.progress < 0
        text: card.action
        surface: Kit.Theme.surfaceHover
        x: parent.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        onClicked: card.chosen()
    }
    Text {
        id: counter
        visible: card.progress >= 0
        text: card.progress + "%"
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
        x: parent.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
    }
}
