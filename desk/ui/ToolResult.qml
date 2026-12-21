pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

C.AbstractButton {
    id: row
    required property var modelData
    required property int index
    required property var terms
    required property bool expanded
    required property bool starter
    required property int rowHeight
    signal menuRequested(real x, real y)
    readonly property bool heading: !!modelData.heading
    readonly property bool selected: ListView.isCurrentItem
    readonly property bool tight: width < Kit.Theme.grow(510)
    readonly property string status: heading ? "" : modelData.review?.topic ? (starter ? "Start here" : "Local review") :
        modelData.installed === false ? "Not installed" :
        starter ? "Start here" : modelData.recipes ? modelData.recipes + (modelData.recipes === 1 ? " recipe" : " recipes") : ""
    height: heading ? Kit.Theme.rowHeight : Math.max(rowHeight, summary.implicitHeight + 14)
    focusPolicy: Qt.StrongFocus
    hoverEnabled: true
    readonly property string description: modelData.review?.topic ? modelData.parts[2][1] : modelData.does || ""
    Accessible.name: heading ? modelData.heading + " " + modelData.count + (expanded ? " expanded" : " collapsed") :
        [modelData.name, description, modelData.difficulty, status].join(". ")
    background: Rectangle {
        radius: 10
        color: row.selected && !row.heading ? Kit.Theme.accentSoft :
               row.hovered || row.visualFocus ? Kit.Theme.surfaceHover : "transparent"
        border.width: row.visualFocus ? 2 : 0
        border.color: Kit.Theme.accentBase
    }
    function requestMenu(x, y) {
        const point = row.mapToItem(null, x, y)
        menuRequested(point.x, point.y)
    }
    TapHandler {
        enabled: !row.heading
        acceptedButtons: Qt.RightButton
        onTapped: eventPoint => row.requestMenu(eventPoint.position.x, eventPoint.position.y)
    }
    Keys.onMenuPressed: requestMenu(32, height / 2)
    component Words: Text {
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        elide: Text.ElideRight
    }
    Row {
        visible: row.heading
        x: 4
        spacing: 6
        anchors.verticalCenter: parent.verticalCenter
        Kit.Icon {
            name: row.expanded ? "caret-down" : "caret-right"
            edge: 14
            anchors.verticalCenter: parent.verticalCenter
            tint: Kit.Theme.textSecondary
        }
        Words { text: row.modelData.heading || ""; color: row.expanded ? Kit.Theme.textPrimary : Kit.Theme.textSecondary }
        Words { text: row.modelData.count || ""; font.pixelSize: Kit.Theme.caption; color: Kit.Theme.textTertiary }
    }
    // StyledText only sees escaped catalogue text. User input never becomes markup.
    function highlight(name) {
        const lower = name.toLowerCase()
        const term = terms.find(w => lower.includes(w))
        function escape(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;") }
        if (!term) return escape(name)
        const pos = lower.indexOf(term)
        return escape(name.slice(0, pos)) + '<font color="' + Kit.Theme.accentBase + '">' +
               escape(name.slice(pos, pos + term.length)) + "</font>" + escape(name.slice(pos + term.length))
    }
    GridLayout {
        id: summary
        visible: !row.heading
        anchors.verticalCenter: parent.verticalCenter
        x: 14
        width: row.width - 28
        columns: 4
        columnSpacing: 10
        rowSpacing: 4
        Words {
            Layout.row: 0
            Layout.column: 0
            Layout.columnSpan: row.tight ? 2 : 1
            Layout.preferredWidth: row.tight ? 0 : Kit.Theme.grow(110)
            Layout.fillWidth: row.tight
            Layout.minimumWidth: 0
            text: row.highlight(row.modelData.name || "")
            textFormat: Text.StyledText
            elide: Text.ElideMiddle
            Kit.Tip { text: row.modelData.name || ""; visible: parent.truncated && (row.hovered || row.visualFocus) }
            font.pixelSize: Kit.Theme.body
            font.weight: Font.Medium
        }
        ColumnLayout {
            Layout.row: row.tight ? 1 : 0
            Layout.column: row.tight ? 0 : 1
            Layout.columnSpan: row.tight ? 4 : 1
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            spacing: 2
            Words {
                Layout.fillWidth: true
                text: row.description
                maximumLineCount: 2
                wrapMode: Text.Wrap
            }
            Words {
                Layout.fillWidth: true
                font.pixelSize: Kit.Theme.caption
                color: Kit.Theme.textSecondary
                readonly property var other: row.modelData.instead?.[0]
                text: row.modelData.limit || (other ? other.name + " · " + other.why : "")
                wrapMode: Text.Wrap
                visible: !!text
            }
        }
        Row {
            Layout.row: 0
            Layout.column: 2
            visible: row.modelData.level > 0
            spacing: 4
            Repeater {
                model: 3
                delegate: Rectangle {
                    required property int index
                    width: 5
                    height: 5
                    radius: 3
                    color: index < row.modelData.level ? Kit.Theme.accentBase : Kit.Theme.lineStrong
                }
            }
        }
        Words {
            Layout.row: 0
            Layout.column: 3
            Layout.preferredWidth: Kit.Theme.grow(82)
            horizontalAlignment: Text.AlignRight
            text: row.status
            color: row.modelData.installed === false ? Kit.Theme.stateWarn :
                   row.starter ? Kit.Theme.stateOk : Kit.Theme.textTertiary
            font.pixelSize: Kit.Theme.caption
        }
    }
}
