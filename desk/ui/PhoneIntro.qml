pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import "kit" as Kit

Item {
    id: root
    required property var host
    component Words: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
    }
    Rectangle {
        id: side
        visible: root.host.welcome
        width: visible ? Math.min(Kit.Theme.grow(276), root.width * .33) : 0
        height: parent.height
        color: Kit.Theme.surfaceSidebar
        Column {
            anchors.centerIn: parent
            spacing: 8
            Rectangle {
                width: 72; height: 72; radius: 20
                color: Kit.Theme.surfaceHover
                anchors.horizontalCenter: parent.horizontalCenter
                Image { anchors.centerIn: parent; width: 40; height: 40; source: "image://tiger/app/tiger-shell" }
            }
            Words { anchors.horizontalCenter: parent.horizontalCenter; text: "This desk is called"; color: Kit.Theme.textSecondary }
            Words { anchors.horizontalCenter: parent.horizontalCenter; text: root.host.info.desk || "This desk"; font.weight: Font.DemiBold; font.pixelSize: Kit.Theme.section }
            Words { anchors.horizontalCenter: parent.horizontalCenter; text: "Look for this name on the phone."; color: Kit.Theme.textSecondary; font.pixelSize: Kit.Theme.label }
        }
    }
    ColumnLayout {
        visible: root.host.welcome
        x: side.width + 22; y: 20
        width: parent.width - x - 22
        spacing: 12
        Words { text: "Connect a phone, if you want one"; font.pixelSize: Kit.Theme.title; font.weight: Font.DemiBold }
        Words { text: "The desk does everything without it. A phone adds these."; color: Kit.Theme.textSecondary }
        Repeater {
            model: [["keyboard","A trackpad and a keyboard, also in Bangla"],["folder","Files both ways, without a cable"],["microphone","A microphone, for a computer without one"]]
            delegate: RowLayout {
                required property var modelData
                spacing: 12
                Kit.Icon { name: modelData[0]; tint: Kit.Theme.textSecondary }
                Words { text: modelData[1] }
            }
        }
        Words { Layout.fillWidth: true; text: root.host.note; color: Kit.Theme.stateWarn }
    }
    RowLayout {
        visible: root.host.welcome
        x: side.width + 22; y: root.height - height - 20
        width: root.width - x - 20
        Kit.Button { kind: "link"; text: "Take Phone out of the dock"; onClicked: root.host.change("unpin", {}) }
        Item { Layout.fillWidth: true }
        Kit.Button { kind: "primary"; text: "Pair a phone"; enabled: !root.host.busy; onClicked: root.host.pair() }
    }
    ColumnLayout {
        visible: !root.host.welcome
        anchors.centerIn: parent
        spacing: 10
        Kit.Icon { Layout.alignment: Qt.AlignHCenter; name: "device-mobile"; edge: 24; tint: Kit.Theme.textSecondary }
        Words { Layout.alignment: Qt.AlignHCenter; text: "The phone link is off"; font.weight: Font.DemiBold }
        Words {
            Layout.alignment: Qt.AlignHCenter
            text: root.host.failed ? root.host.note : "Nothing listens, and nothing is sent. " + (root.host.info.savedName || "Your phone") + " stays paired."
            color: root.host.failed ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
        }
        Kit.Button {
            Layout.alignment: Qt.AlignHCenter
            kind: "primary"; text: "Turn it on"
            enabled: !root.host.busy
            onClicked: root.host.change("link", {enabled:true})
        }
    }
    Kit.Button {
        x: 16; y: 14
        visible: !root.host.welcome
        text: "Arrivals"
        kind: "tab"
        onClicked: root.host.showArrivals()
    }
}
