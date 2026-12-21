pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Flickable {
    id: panel
    required property var host
    readonly property var dataSet: host.dataSet
    clip: true
    contentWidth: width
    contentHeight: content.implicitHeight
    boundsBehavior: Flickable.StopAtBounds
    C.ScrollBar.vertical: C.ScrollBar {}
    component Line: Text {
        font { family: Kit.Theme.family; pixelSize: Kit.Theme.label }
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    component Card: Rectangle {
        id: card
        required property string glyph
        required property string heading
        required property string detail
        property string choice: ""
        property string action: ""
        property bool active: false
        property bool available: true
        width: content.width
        height: Math.max(53, line.implicitHeight + 20)
        radius: 10
        color: Kit.Theme.surfaceRaised
        RowLayout {
            id: line
            anchors { verticalCenter: parent.verticalCenter; left: parent.left; leftMargin: 12; right: parent.right; rightMargin: 10 }
            spacing: 12
            Kit.Icon { name: card.glyph; tint: Kit.Theme.textSecondary }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                Line { Layout.fillWidth: true; text: card.heading; color: Kit.Theme.textPrimary; font.weight: Font.Medium }
                Line { Layout.fillWidth: true; text: card.detail }
            }
            Kit.Button {
                visible: !!card.choice
                text: "Watch this"
                surface: Qt.alpha(Kit.Theme.textPrimary, .08)
                onClicked: panel.host.act("select", {id: card.choice})
            }
            Kit.Switch {
                visible: !card.choice
                Accessible.name: card.heading
                enabled: card.available
                working: panel.host.busy
                checked: card.active
                onAsked: active => panel.host.act(card.action, card.action === "mark" ? {mine: active} : {enabled: active})
            }
        }
    }
    Column {
        id: content
        width: panel.width
        spacing: 6
        Column {
            width: parent.width
            spacing: 2
            Line {
                width: parent.width
                text: panel.host.choose ? "Which one should Watch look at?" :
                      panel.dataSet.mine ? panel.dataSet.network : "Is " + panel.dataSet.network + " yours?"
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                color: Kit.Theme.textPrimary
            }
            Line {
                width: parent.width
                bottomPadding: 10
                font.pixelSize: Kit.Theme.body
                text: panel.host.choose ? (panel.dataSet.options.length === 2 ? "You are on two networks." :
                        "You are on " + panel.dataSet.options.length + " networks.") : panel.dataSet.mine ?
                        "Watch hears most devices when they talk. Asking finds the quiet ones too." :
                        "Watch tells you when something new joins a network you own. It never looks at anyone else’s."
            }
        }
        Repeater {
            model: panel.host.choose ? panel.dataSet.options : []
            Card {
                required property var modelData
                heading: modelData.name
                glyph: modelData.wireless ? "wifi-high" : "network"
                detail: modelData.since ? "Yours since " + Qt.formatDate(new Date(modelData.since), "d MMMM") :
                        "Not marked as yours"
                choice: modelData.id
            }
        }
        Card {
            visible: !panel.host.choose && !panel.dataSet.awaiting
            glyph: panel.dataSet.wireless ? "wifi-high" : "network"
            heading: "I own this network"
            detail: "Or I have written permission to test it."
            active: !!panel.dataSet.mine
            action: "mark"
        }
        Card {
            visible: !!panel.dataSet.mine
            glyph: "arrows-clockwise"
            heading: "Ask every 10 minutes"
            detail: panel.dataSet.tooLarge ? "This network has more than 256 addresses." :
                panel.dataSet.awaiting ? "Waiting for your passphrase…" :
                panel.dataSet.checking ? "Checking now…" : panel.dataSet.checks ? "On" : "Off"
            available: !panel.dataSet.tooLarge || !!panel.dataSet.checks
            active: !!panel.dataSet.checks
            action: "checks"
        }
        Line {
            visible: !!panel.dataSet.mine
            width: parent.width
            topPadding: 8
            text: panel.dataSet.tooLarge ? "Watch can still show devices it hears on this network." :
                  "Each ask is one short message to every address. Nothing on them changes."
            color: Kit.Theme.textTertiary
        }
    }
}
