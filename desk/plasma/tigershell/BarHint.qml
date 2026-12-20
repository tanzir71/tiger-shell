pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Templates as T
import org.kde.plasma.core as PlasmaCore

Loader {
    id: tip
    required property var bridge
    required property T.AbstractButton button
    required property string text
    readonly property bool wanted: !!text && button.visible && (button.hovered || button.visualFocus)
    active: false
    onWantedChanged: if (!wanted) active = false
    Timer {
        running: tip.wanted
        interval: 450
        onTriggered: tip.active = true
    }
    sourceComponent: Component {
        PlasmaCore.Dialog {
            visualParent: tip.button
            location: PlasmaCore.Types.TopEdge
            type: PlasmaCore.Dialog.Tooltip
            backgroundHints: PlasmaCore.Dialog.NoBackground
            outputOnly: true
            visible: tip.wanted
            mainItem: Item {
                width: label.implicitWidth + 16
                height: label.implicitHeight + 20
                Rectangle {
                    width: parent.width
                    height: label.implicitHeight + 8
                    anchors.bottom: parent.bottom
                    color: tip.bridge.palette.surfaceMenu || tip.bridge.raised
                    radius: 6
                    Text {
                        id: label
                        anchors.centerIn: parent
                        text: tip.text
                        textFormat: Text.PlainText
                        font.family: "Geist"
                        font.pixelSize: Math.round(12 * tip.bridge.scale)
                        color: tip.bridge.ink
                    }
                }
            }
        }
    }
}
