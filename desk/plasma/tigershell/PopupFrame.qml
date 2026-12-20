pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.kirigami as K

// One scrollable column for bar popups. Plasma supplies its own frame padding
// and remembers old window sizes, so ask for the measured size on all three hints.
Item {
    id: frame
    required property var bridge
    default property alias contents: column.data
    property int popupWidth: Math.min(Screen.width - 24, Math.round(372 + 260 * (bridge.scale - 1)))
    property int inset: 14
    property alias spacing: column.spacing
    readonly property real innerWidth: popupWidth - 2 * inset
    readonly property int popupHeight: Math.min(Screen.height - 92, column.implicitHeight + inset * 2)
    readonly property var popup: Window.window
    onPopupChanged: if (popup && popup.margin !== undefined) popup.margin = 8
    readonly property real padTop: popup?.topPadding ?? 0
    readonly property real padBottom: popup?.bottomPadding ?? 0
    readonly property real padLeft: popup?.leftPadding ?? 0
    readonly property real padRight: popup?.rightPadding ?? 0
    Layout.preferredWidth: popupWidth - padLeft - padRight
    Layout.preferredHeight: popupHeight - padTop - padBottom
    Layout.minimumWidth: Layout.preferredWidth
    Layout.minimumHeight: Layout.preferredHeight
    Layout.maximumWidth: Layout.preferredWidth
    Layout.maximumHeight: Layout.preferredHeight
    function resetScroll() { scroller.contentY = 0 }
    children: [
        Rectangle {
            x: -frame.padLeft
            y: -frame.padTop
            width: frame.popupWidth
            height: frame.popupHeight
            color: frame.bridge.palette.surfaceMenu || K.Theme.backgroundColor
            radius: 14
            Flickable {
                id: scroller
                anchors.fill: parent
                clip: true
                contentHeight: column.implicitHeight + frame.inset * 2
                contentWidth: width
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: C.ScrollBar { policy: C.ScrollBar.AsNeeded }
                ColumnLayout {
                    id: column
                    x: frame.inset
                    y: frame.inset
                    width: frame.innerWidth
                    spacing: 10
                }
            }
        }
    ]
}
