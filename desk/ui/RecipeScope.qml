pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "kit" as Kit

ColumnLayout {
    id: root
    required property string recipe
    required property string field
    property var choices: []
    property var practice: ({})
    property string device: ""
    property string errorText: ""
    property int revision: 0
    property bool saving: false
    property bool reviewing: false
    readonly property string site: field === "site" ? address.text.trim() : ""
    readonly property bool example: !!site && !!practice[site]
    readonly property string reason: errorText || (field === "site" && !choices.includes(site)
        ? (site ? "Check permission for this site first." : "Choose a practice site or enter your own.")
        : field === "device" && !device ? "Choose a device seen in Watch." : "")
    signal changed()
    spacing: 6

    function load() {
        const version = ++revision
        choices = []
        practice = {}
        device = address.text = errorText = ""
        if (!field || !visible) return
        Kit.Theme.act("recipes", "choices", {field}, reply => {
            if (version !== root.revision || !root.visible) return
            if (!reply.ok) root.errorText = reply.message
            else if (root.field === "site") {
                root.choices = reply.sites
                root.practice = reply.practice
                address.text = reply.sites[root.recipe === "test-a-form-there" ? 1 : 0] || ""
            } else {
                root.choices = reply.devices
                root.device = reply.devices.some(d => d.mac === reply.device) ? reply.device : ""
            }
            root.changed()
        })
    }
    function mark(checked) {
        if (saving) return
        saving = true
        const version = revision
        Kit.Theme.act("recipes", "markSite", {url: site, mine: checked}, reply => {
            root.saving = false
            if (version !== root.revision) return
            if (!reply.ok) root.errorText = reply.message
            else {
                root.errorText = ""
                root.choices = reply.sites
                address.text = reply.url
            }
            root.changed()
        })
    }
    onVisibleChanged: if (!reviewing && (!visible || !choices.length)) Qt.callLater(load)
    onRecipeChanged: Qt.callLater(load)
    onFieldChanged: Qt.callLater(load)
    Component.onCompleted: Qt.callLater(load)

    RowLayout {
        Layout.fillWidth: true
        Kit.Field {
            id: address
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            visible: root.field === "site"
            enabled: !root.saving
            maximumLength: 300
            placeholderText: "https://example.org"
            Accessible.name: "Site address"
            onTextEdited: { root.errorText = ""; root.changed() }
        }
        Kit.Button {
            Layout.fillWidth: root.field === "device"
            Layout.minimumWidth: 0
            text: root.field === "site" ? "Sites" :
                root.device ? (root.choices.find(d => d.mac === root.device)?.title || "Device") + "   " + root.device :
                root.choices.length ? "Choose a device" : "No devices seen yet"
            glyph: "caret-down"
            enabled: !root.saving && root.choices.length > 0
            onClicked: menu.popup(this, 0, height)
        }
        Kit.Button {
            visible: root.field === "device"
            text: "Refresh"
            onClicked: root.load()
        }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: root.field === "site"
        Text {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.label
            color: Kit.Theme.textSecondary
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            text: root.example ? root.practice[root.site] + " example. Uses saved material on this computer." :
                  "This is my site, or I have written permission to test it."
        }
        Kit.Switch {
            visible: !root.example
            enabled: !!root.site
            working: root.saving
            checked: root.choices.includes(root.site)
            Accessible.name: "This is my site, or I have written permission to test it."
            onAsked: on => root.mark(on)
        }
    }
    Kit.ActionMenu {
        id: menu
        paper: Kit.Theme.surfaceMenu
        ink: Kit.Theme.textPrimary
        muted: Kit.Theme.textTertiary
        accent: Kit.Theme.accentBase
        onAccent: Kit.Theme.accentOn
        textScale: Kit.Theme.scale
        actions: root.choices.map(row => root.field === "site" ?
            {id: row, label: root.practice[row] || row, hint: root.practice[row] ? "Example" : ""} :
            {id: row.mac, label: row.title, hint: row.address})
        onChosen: id => {
            if (root.field === "site") address.text = id
            else root.device = id
            root.errorText = ""
            root.changed()
        }
    }
}
