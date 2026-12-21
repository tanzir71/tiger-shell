pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Flickable {
    id: panel
    required property var host
    readonly property var record: host.device || ({})
    property bool forgetting: false
    clip: true
    contentWidth: width
    contentHeight: Math.max(height, details.implicitHeight + 14 + actions.implicitHeight)
    boundsBehavior: Flickable.StopAtBounds
    C.ScrollBar.vertical: C.ScrollBar {}
    function edit() {
        nameField.text = record.label || ""
        forgetting = false
        contentY = 0
    }
    function focusName() {
        nameField.forceActiveFocus()
        nameField.selectAll()
    }
    function date(value) {
        if (!value) return ""
        const date = new Date(value)
        return (date.toDateString() === new Date().toDateString() ? "Today" : Qt.formatDate(date, "d MMM yyyy")) +
            ", " + Qt.formatTime(date, "hh:mm")
    }
    function save() {
        const label = nameField.text.trim() || record.name || record.title
        host.act("save", {mac: record.mac, label: label})
    }
    component Words: Text {
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        elide: Text.ElideRight
    }
    Column {
        id: details
        width: panel.width
        spacing: 2
        Words {
            width: parent.width
            text: panel.record.title || ""
            font.pixelSize: Kit.Theme.title
            font.weight: Font.DemiBold
        }
        Words {
            width: parent.width
            color: Kit.Theme.textSecondary
            font.pixelSize: Kit.Theme.body
            text: panel.record.isNew ? panel.record.name ? "A new device. It calls itself this." : "A new device." :
                  panel.record.name ? "Calls itself " + panel.record.name : "A known device."
            bottomPadding: 12
        }
        Repeater {
            model: [
                ["First seen", panel.date(panel.record.first)],
                ["Address", panel.record.address],
                ["Made by", panel.record.maker || "Unknown"],
                ["Seen", panel.record.last ? (panel.record.count === 1 ? "Once" : (panel.record.count || 1) + " times") +
                    ", last at " + Qt.formatTime(new Date(panel.record.last), "hh:mm") : ""]
            ]
            RowLayout {
                required property var modelData
                required property int index
                id: pair
                width: details.width
                height: Math.max(22, Kit.Theme.label + 10)
                spacing: 0
                Words { Layout.preferredWidth: 110 * Kit.Theme.scale; color: Kit.Theme.textTertiary; text: pair.modelData[0] }
                Words {
                    Layout.fillWidth: true
                    text: pair.modelData[1] || ""
                    font.family: pair.index === 1 ? Kit.Theme.mono : Kit.Theme.family
                }
            }
        }
        Words { topPadding: 6; bottomPadding: 4; text: "What is it?"; font.weight: Font.Medium }
        RowLayout {
            width: parent.width
            spacing: 6
            Kit.Field {
                id: nameField
                Layout.fillWidth: true
                Layout.minimumWidth: 40
                placeholderText: "Name it, like “Pi in the cupboard”"
                maximumLength: 60
                onAccepted: panel.save()
            }
            Kit.Button {
                text: panel.record.isNew ? "I know it" : "Save"
                kind: "primary"
                onClicked: panel.save()
            }
        }
        Words {
            width: parent.width
            visible: !!text
            topPadding: 12
            text: panel.record.hint || (panel.record.isNew && panel.host.dataSet.wireless ?
                "Not yours? Change the Wi-Fi password. Then everything has to ask again." : "")
            color: Kit.Theme.textSecondary
            wrapMode: Text.Wrap
        }
    }
    RowLayout {
        id: actions
        y: panel.contentHeight - height
        width: panel.width
        spacing: 6
        Kit.Button {
            visible: !panel.forgetting
            text: "Look closer"
            onClicked: panel.host.act("look", {mac: panel.record.mac})
        }
        Kit.Button {
            visible: !panel.forgetting
            text: "Forget it"
            kind: "link"
            onClicked: panel.forgetting = true
        }
        Kit.RowQuestion {
            visible: panel.forgetting
            Layout.fillWidth: true
            glyph: "trash"
            words: "Forget this entry and its name?"
            action: "Forget"
            onAccepted: { panel.forgetting = false; panel.host.act("forget", {mac: panel.record.mac}) }
            onKept: panel.forgetting = false
        }
        Item { visible: !panel.forgetting; Layout.fillWidth: true }
    }
}
