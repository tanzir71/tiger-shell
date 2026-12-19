pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "." as Kit

Rectangle {
    id: root
    required property var dataRecord
    signal dismissed()
    property string error: ""
    property bool busy: false
    implicitWidth: 340
    implicitHeight: content.implicitHeight + 24
    radius: 14
    color: Theme.surfaceMenu
    ColumnLayout {
        id: content
        x: 14
        y: 12
        width: root.width - 28
        spacing: 6
        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: root.dataRecord.title
                textFormat: Text.PlainText
                color: Theme.textPrimary
                font.family: Theme.family
                font.pixelSize: Theme.body
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
            }
            Kit.Button {
                glyph: "x"
                Accessible.name: "Dismiss"
                leftPadding: 6
                rightPadding: 6
                Layout.preferredWidth: 28
                onClicked: root.dismissed()
            }
        }
        Text {
            Layout.fillWidth: true
            text: root.error || root.dataRecord.text
            textFormat: Text.PlainText
            color: root.error ? Theme.stateStop : Theme.textSecondary
            font.family: Theme.family
            font.pixelSize: Theme.label
            wrapMode: Text.Wrap
        }
        Flow {
            Layout.fillWidth: true
            Layout.preferredHeight: childrenRect.height
            spacing: 6
            visible: root.dataRecord.actions.length > 0
            Repeater {
                model: root.dataRecord.actions
                delegate: Kit.Button {
                    required property var modelData
                    text: modelData.title
                    enabled: !root.busy
                    onClicked: {
                        root.busy = true
                        Theme.act("notice", root.dataRecord.id, {action: modelData.id}, function(result) {
                            if (result.ok) root.dismissed()
                            else root.error = result.message
                        })
                    }
                }
            }
        }
    }
}
