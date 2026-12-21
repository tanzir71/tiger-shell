pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window as Windows
import QtQuick.Layouts
import QtQml as Qml
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Windows.Window {
    id: root
    title: "Phone screen sharing"
    flags: Qt.FramelessWindowHint | Qt.Tool
    color: "transparent"
    width: Kit.Theme.grow(300)
    height: Kit.Theme.grow(55)
    LayerShell.Window.scope: "tiger-phone-view"
    LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
    LayerShell.Window.layer: LayerShell.Window.LayerOverlay
    LayerShell.Window.margins.top: 42
    LayerShell.Window.margins.right: 14
    LayerShell.Window.exclusionZone: -1
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.activateOnShow: false

    property var session: ({})
    property bool painted: false
    visible: !!session.id
    function refresh() {
        Kit.Theme.call("State", ["phoneextras"], data => {
            const next = data.view || ({})
            if (next.id !== root.session.id) root.painted = false
            root.session = next
        })
    }
    Component.onCompleted: refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "phoneextras") root.refresh()
        }
    }
    onFrameSwapped: if (visible) painted = true
    Timer {
        running: root.visible && root.painted
        triggeredOnStart: true
        repeat: true
        interval: 800
        onTriggered: Kit.Theme.act("phoneextras", "visible", {id:root.session.id}, result => {
            if (!result.ok) root.refresh()
        })
    }
    Rectangle {
        anchors.fill: parent
        radius: 14
        color: Kit.Theme.surfaceMenu
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 14
            anchors.rightMargin: 12
            spacing: 10
            Rectangle { width: 9; height: 9; radius: 5; color: Kit.Theme.stateRecord }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text {
                    Layout.fillWidth: true
                    text: "Shown on " + (root.session.name || "phone")
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.body
                    font.weight: Font.DemiBold
                    color: Kit.Theme.textPrimary
                }
                Text {
                    text: "Since " + (root.session.since || "")
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.textSecondary
                }
            }
            Kit.Button {
                text: "Stop"
                Accessible.name: "Stop showing the desk on the phone"
                onClicked: {
                    root.painted = false
                    Kit.Theme.act("phoneextras", "stop", {id:root.session.id}, () => root.refresh())
                }
            }
        }
    }
}
