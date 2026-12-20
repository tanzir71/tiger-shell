pragma ComponentBehavior: Bound

import QtQuick
import "kit" as Kit

Kit.Panel {
    id: root
    property string program: ""
    property bool canReopen: false
    property bool reopen: false
    property bool details: false
    readonly property real factor: Kit.Theme.scale
    title: program + " closed by itself"
    width: Math.min(screen.width - 24, Math.round(340 * factor))
    height: actions.y + actions.height + 12
    corner: 14
    gap: 14
    interactive: false
    showDownCard: false
    onVisibleChanged: if (!visible) Qt.quit()
    Timer {
        interval: 15000
        running: root.visible && !hover.hovered
        onTriggered: root.hide()
    }
    HoverHandler { id: hover }
    Rectangle {
        x: 14; y: 12
        width: 26; height: 26
        color: Kit.Theme.surfaceRaised
        radius: 7
        Kit.Icon {
            anchors.centerIn: parent
            name: "warning"
            edge: 14
            tint: Kit.Theme.stateWarn
        }
    }
    Text {
        id: heading
        x: 50; y: 12
        width: stamp.x - x - 6
        text: root.title
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        font.weight: Font.DemiBold
        wrapMode: Text.Wrap
    }
    Text {
        id: stamp
        anchors.right: parent.right
        anchors.rightMargin: 14
        y: 14
        text: "now"
        color: Kit.Theme.textTertiary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.caption
    }
    Text {
        id: explanation
        x: 50
        y: heading.y + heading.height + 3
        width: parent.width - x - 14
        text: root.details ? "The app stopped after an error. Unsaved changes may be lost."
                           : "What you saved is safe. Open it again to carry on."
        color: Kit.Theme.textSecondary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        wrapMode: Text.Wrap
    }
    Flow {
        id: actions
        x: 50
        y: Math.max(58, explanation.y + explanation.height + 9)
        width: parent.width - x - 14
        spacing: 6
        Kit.Button {
            visible: root.canReopen
            text: "Open again"
            surface: Kit.Theme.surfaceHover
            onClicked: { root.reopen = true; root.hide() }
        }
        Kit.Button {
            text: root.details ? "Close" : "What happened"
            surface: Kit.Theme.surfaceHover
            onClicked: {
                if (root.details) root.hide()
                else root.details = true
            }
        }
    }
}
