pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import "kit" as Kit

Rectangle {
    id: root
    required property var row
    required property bool busy
    signal leave()
    signal join()
    readonly property bool downgrade: row.locked === true && row.newLocked === false
    color: Qt.alpha(Kit.Theme.textPrimary, .065)
    radius: 8
    implicitHeight: Math.ceil(body.implicitHeight) + 19

    function address(mac) {
        return mac ? (mac.slice(0, 6) + "…:" + mac.slice(-2)).toLowerCase() : "Unknown"
    }
    function lock(value) {
        return typeof value === "boolean" ? value ? "Yes" : "No" : "Unknown"
    }
    component Cell: Text {
        property bool small: false
        textFormat: Text.PlainText
        font.family: Kit.Theme.family
        font.pixelSize: small ? Kit.Theme.caption : Kit.Theme.label
        color: small ? Kit.Theme.textSecondary : Kit.Theme.textPrimary
        wrapMode: Text.Wrap
        lineHeightMode: Text.FixedHeight
        lineHeight: font.pixelSize + (small ? 3 : 4)
        Layout.fillWidth: true
    }
    component Label: Cell {
        small: true
        color: Kit.Theme.textTertiary
        Layout.preferredWidth: 64 * Kit.Theme.scale
        Layout.fillWidth: false
    }
    component Address: Cell {
        id: addressCell
        required property string mac
        small: true
        Layout.preferredWidth: 1
        font.family: Kit.Theme.mono
        activeFocusOnTab: !!mac
        Accessible.name: mac
        text: reveal.hovered || activeFocus ? mac.toLowerCase() : root.address(mac)
        HoverHandler { id: reveal }
        TapHandler { onTapped: addressCell.forceActiveFocus() }
    }
    ColumnLayout {
        id: body
        x: 12
        y: 8
        width: parent.width - 24
        spacing: 8
        GridLayout {
            columns: 3
            columnSpacing: 12
            rowSpacing: 8
            Layout.fillWidth: true
            Item {}
            Cell {
                small: true
                Layout.preferredWidth: 122
                text: "The one you know"
            }
            Cell { small: true; Layout.preferredWidth: 134; text: "This one" }
            Label { text: "Router" }
            Address { mac: root.row.known || ""; color: Kit.Theme.textPrimary }
            Address { mac: root.row.unknown || ""; color: Kit.Theme.stateWarn }
            Label { text: "Locked" }
            Cell { Layout.preferredWidth: 1; text: root.lock(root.row.locked) }
            Cell {
                Layout.preferredWidth: 1
                text: root.lock(root.row.newLocked)
                color: root.downgrade ? Kit.Theme.stateWarn : Kit.Theme.textPrimary
            }
            Label { text: "Signal" }
            Cell { Layout.preferredWidth: 1; text: root.row.signal || "Unknown" }
            Cell { Layout.preferredWidth: 1; text: root.row.newSignal || "Unknown" }
        }
        Cell {
            color: Kit.Theme.textSecondary
            text: root.downgrade
                ? "The old one was locked and this one is not. Leave it, unless the " +
                  (/^cafe\b/i.test(root.row.name) ? "cafe" : "owner") + " tells you it changed."
                : "This router is different. Check with the owner before joining."
        }
        RowLayout {
            spacing: 6
            Kit.Button { kind: "primary"; text: "Leave it"; enabled: !root.busy; onClicked: root.leave() }
            Kit.Button {
                kind: "stop"
                surface: Qt.alpha(Kit.Theme.textPrimary, .045)
                text: "Join anyway"
                enabled: !root.busy
                onClicked: root.join()
            }
        }
    }
}
