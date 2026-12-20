pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Item {
    id: content
    required property var viewModel
    readonly property bool messages: viewModel.tab === 3
    component Line: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        elide: Text.ElideRight
    }
    ListView {
        id: threads
        width: content.messages ? Math.min(220 * Kit.Theme.scale, content.width * .4) : content.width
        height: parent.height
        model: content.visible ? content.viewModel.items : []
        spacing: content.messages ? 0 : 6
        clip: true
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Rectangle {
            id: entry
            required property var modelData
            readonly property bool chosen: content.messages && content.viewModel.thread === modelData.id
            width: threads.width
            height: Math.max(content.messages ? 44 : 48, labels.implicitHeight + 12)
            radius: 8
            color: chosen ? Kit.Theme.accentSoft : !content.messages || pointer.hovered || activeFocus ?
                Kit.Theme.surfaceRaised : "transparent"
            activeFocusOnTab: content.messages
            function choose() {
                if (!content.messages || chosen) return
                content.viewModel.thread = modelData.id
                content.viewModel.refresh()
            }
            Accessible.name: modelData.name
            Accessible.onPressAction: choose()
            Keys.onReturnPressed: choose()
            HoverHandler { id: pointer }
            TapHandler { onTapped: entry.choose() }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                spacing: 12
                Kit.Icon { visible: !content.messages; name: "bell"; tint: Kit.Theme.textSecondary }
                ColumnLayout {
                    id: labels
                    Layout.fillWidth: true
                    spacing: 1
                    Line {
                        Layout.fillWidth: true
                        text: entry.modelData.name + (entry.modelData.app ? " on " + entry.modelData.app : "")
                    }
                    Line {
                        Layout.fillWidth: true
                        text: entry.modelData.text || ""
                        font.pixelSize: content.messages ? Kit.Theme.caption : Kit.Theme.label
                        wrapMode: content.messages ? Text.NoWrap : Text.Wrap
                        maximumLineCount: content.messages ? 1 : 8
                        color: Kit.Theme.textSecondary
                    }
                }
                Line {
                    visible: !!entry.modelData.date
                    font.pixelSize: Kit.Theme.caption
                    color: Kit.Theme.textTertiary
                    text: visible ? Qt.formatTime(new Date(entry.modelData.date * 1000), "hh:mm") : ""
                }
            }
        }
    }
    ColumnLayout {
        visible: content.messages
        anchors.left: threads.right
        anchors.leftMargin: 18
        anchors.right: parent.right
        height: parent.height
        spacing: 8
        ListView {
            id: conversation
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            clip: true
            model: content.visible && content.viewModel.result.thread === content.viewModel.thread ?
                content.viewModel.result.conversation || [] : []
            onCountChanged: Qt.callLater(positionViewAtEnd)
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: Item {
                id: message
                required property var modelData
                width: conversation.width
                height: bubble.height
                Rectangle {
                    id: bubble
                    x: message.modelData.sent ? parent.width - width : 0
                    width: Math.min(parent.width * .9, words.implicitWidth + 24)
                    height: words.implicitHeight + 16
                    radius: 10
                    color: message.modelData.sent ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
                    Line {
                        id: words
                        width: parent.width - 24
                        anchors.centerIn: parent
                        text: message.modelData.text
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
        Line {
            Layout.fillWidth: true
            font.pixelSize: Kit.Theme.caption
            color: Kit.Theme.textTertiary
            text: "To reply, open Messages on your phone."
        }
    }
}
