pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

ColumnLayout {
    id: panel
    required property var viewModel
    spacing: 6
    component Label: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.caption
        color: Kit.Theme.textSecondary
        elide: Text.ElideRight
    }
    Label { visible: !panel.viewModel.compact; text: "Moving now"; color: Kit.Theme.textTertiary }
    ListView {
        id: list
        Layout.fillWidth: true
        Layout.fillHeight: true
        implicitHeight: contentHeight
        spacing: 6
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        model: panel.viewModel.transfers
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Rectangle {
            id: row
            required property var modelData
            readonly property string stateName: modelData.status
            readonly property bool moving: stateName === "moving"
            readonly property string actionName: modelData.action || ""
            width: list.width
            height: Math.max(panel.viewModel.compact ? 56 : 40, words.implicitHeight + 12)
            radius: 8
            color: Kit.Theme.surfaceRaised
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 10
                spacing: 12
                Kit.Icon {
                    name: /\.(png|jpe?g|webp)$/i.test(row.modelData.name) ? "image" : "file-text"
                    tint: Kit.Theme.textSecondary
                }
                ColumnLayout {
                    id: words
                    spacing: row.moving ? 6 : 1
                    Layout.fillWidth: true
                    Label {
                        Layout.fillWidth: true
                        color: Kit.Theme.textPrimary
                        font.pixelSize: Kit.Theme.label
                        text: row.modelData.name + (row.modelData.direction === "to" ? " to the phone" : " from the phone")
                    }
                    Rectangle {
                        visible: row.moving
                        radius: 2
                        color: Kit.Theme.lineStrong
                        Layout.fillWidth: true
                        implicitHeight: 3
                        Rectangle {
                            height: parent.height
                            width: parent.width * row.modelData.progress
                            radius: 2
                            color: Kit.Theme.accentBase
                        }
                    }
                    Label {
                        Layout.fillWidth: true
                        visible: !!text
                        text: row.modelData.why || ""
                        wrapMode: Text.Wrap
                        color: Kit.Theme.stateStop
                    }
                }
                Label {
                    color: row.stateName === "here" ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                    text: {
                        const data = row.modelData
                        if (row.moving) return (data.done || Math.round(data.progress * 100) + "%") + " of " + data.size
                        const status = {waiting: "Waiting", stopped: "Stopped", sending: "Sending", review: "Sent to review",
                            handed: "Check the phone", here: "Here, " + Qt.formatTime(new Date((data.time || 0)*1000), "hh:mm")}
                        return [data.size, status[row.stateName]].filter(Boolean).join(" · ")
                    }
                }
                Kit.Button {
                    visible: !!row.actionName
                    text: row.actionName === "retry" ? "Try again" : row.actionName === "stop" ? "Stop" : "Show"
                    surface: Kit.Theme.surfaceHover
                    onClicked: panel.viewModel.action(row.actionName, {job: row.modelData.id})
                }
            }
        }
    }
}
