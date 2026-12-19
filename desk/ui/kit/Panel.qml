import QtQuick
import QtQuick.Window as Windows
import org.kde.layershell 1.0 as LayerShell

Windows.Window {
    id: root
    property bool interactive: true
    property bool escapeCloses: true
    property int edge: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorRight
    property int gap: 8
    property int leftGap: 0
    property color fill: Theme.surfaceMenu
    property int corner: 10
    color: "transparent"
    visible: false
    width: 372
    height: 400
    flags: Qt.FramelessWindowHint | Qt.Tool
    LayerShell.Window.scope: "tiger-shell"
    LayerShell.Window.anchors: edge
    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.margins.top: gap
    LayerShell.Window.margins.left: leftGap
    LayerShell.Window.margins.right: 10
    LayerShell.Window.exclusionZone: 0
    LayerShell.Window.activateOnShow: interactive
    LayerShell.Window.keyboardInteractivity: interactive ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                       : LayerShell.Window.KeyboardInteractivityNone
    function toggle() {
        if (visible) hide()
        else show()
    }
    Rectangle { anchors.fill: parent; color: root.fill; radius: root.corner; z: -1 }
    Shortcut {
        enabled: root.visible && root.interactive && root.escapeCloses
        sequence: "Escape"
        onActivated: root.hide()
    }
}
