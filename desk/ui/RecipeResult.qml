pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

ColumnLayout {
    id: root
    required property var result
    required property bool listeners
    readonly property var lines: result.lines || []
    readonly property bool running: result.phase === "running"
    readonly property bool done: result.phase === "done"
    readonly property bool longResult: !running && lines.length > 20
    readonly property int lineHeight: Kit.Theme.grow(20)
    property bool expanded: false
    spacing: 16
    onResultChanged: expanded = false
    RowLayout {
        visible: !root.running && !!root.result.summary
        Layout.fillWidth: true
        spacing: 8
        Kit.Icon {
            visible: !root.done
            name: root.result.phase === "denied" ? "lock-simple" : "warning"
            edge: 14
            tint: Kit.Theme.stateWarn
        }
        Text {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            font.family: Kit.Theme.family
            font.pixelSize: root.done ? Kit.Theme.body : Kit.Theme.label
            font.weight: root.done ? Font.Medium : Font.Normal
            lineHeightMode: Text.FixedHeight
            lineHeight: Kit.Theme.grow(root.done ? 18 : 16)
            text: root.result.summary || ""
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            color: root.done ? Kit.Theme.textPrimary : Kit.Theme.stateWarn
        }
    }
    Rectangle {
        Layout.fillWidth: true
        visible: root.running || root.lines.length > 0
        color: Kit.Theme.surfaceTerminal
        radius: 8
        implicitHeight: output.height + 24 + (root.running ? 22 : more.visible ? 24 : 0)
        ListView {
            id: output
            x: 14
            y: 12
            width: parent.width - 28
            height: root.running ? root.lineHeight * 2 :
                root.longResult && !root.expanded ? root.lineHeight * 4 :
                Math.min(root.lineHeight * 12, Math.max(root.lineHeight * root.lines.length, contentHeight))
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: root.longResult && !root.expanded ? root.lines.slice(0, 20) : root.lines
            C.ScrollBar.vertical: Kit.ScrollBar {}
            onModelChanged: if (root.running) Qt.callLater(positionViewAtEnd)
            delegate: Text {
                id: row
                required property int index
                required property string modelData
                readonly property bool highlight: root.done && root.listeners && index > 0 && width > Kit.Theme.grow(320)
                width: ListView.view.width - 8
                leftPadding: highlight ? program.implicitWidth : 0
                text: highlight ? modelData.slice(15) : modelData
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                lineHeightMode: Text.FixedHeight
                lineHeight: root.lineHeight
                height: Math.max(root.lineHeight, implicitHeight)
                font.family: Kit.Theme.mono
                font.pixelSize: Kit.Theme.label
                color: root.done && root.listeners && index === 0 ? Kit.Theme.textTertiary :
                    root.running || root.done ? Kit.Theme.textSecondary : Kit.Theme.textTertiary
                Text {
                    id: program
                    visible: row.highlight
                    text: visible ? row.modelData.slice(0, 15) : ""
                    textFormat: Text.PlainText
                    lineHeightMode: Text.FixedHeight
                    lineHeight: root.lineHeight
                    font: row.font
                    color: Kit.Theme.textPrimary
                }
            }
        }
        Kit.Button {
            id: more
            visible: root.longResult
            x: 8
            y: output.y + output.height
            text: root.expanded ? "Show fewer" : "Show all " + root.lines.length + " lines"
            kind: "link"
            onClicked: {
                root.expanded = !root.expanded
                output.positionViewAtBeginning()
            }
        }
        RowLayout {
            visible: root.running
            x: 14
            width: output.width
            y: output.y + output.height + 8
            spacing: 10
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 3
                radius: 2
                color: Kit.Theme.lineStrong
                Rectangle {
                    height: 3
                    radius: 2
                    color: Kit.Theme.accentBase
                    width: Math.min(1, (root.result.elapsed || 0) / 30) * parent.width
                }
            }
            Text {
                text: (root.result.elapsed || 0) + " s"
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.grow(11)
                color: Kit.Theme.textTertiary
            }
        }
    }
}
