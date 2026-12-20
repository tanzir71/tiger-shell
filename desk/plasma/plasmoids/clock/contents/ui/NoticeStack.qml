pragma ComponentBehavior: Bound

import QtQuick
import org.kde.notificationmanager as Notices
import plasma.applet.org.kde.plasma.notifications as PlasmaNotices
import "../../../../tigershell" as Tiger

// Plasma 6.7 keeps NotificationPopup instances in Globals.popupInstantiator.
// Style the content, never replace the notification server or its model.
Item {
    id: stack
    readonly property var bridge: parent.bridge
    readonly property var manager: PlasmaNotices.Globals
    readonly property var windows: manager.popupInstantiator
    readonly property int count: windows?.count || 0
    property bool unfolded: false
    onCountChanged: if (count < 4) unfolded = false

    Binding { target: stack.manager; property: "popupSpacing"; value: 8 }
    Binding { target: stack.manager; property: "popupEdgeDistance"; value: 8 }
    Binding { target: stack.manager; property: "popupWidth"; value: Math.round(312 * stack.bridge.scale) }
    Binding { target: stack.manager.popupNotificationsModel; property: "sortMode"; value: Notices.Notifications.SortByDate }
    Binding { target: stack.manager.popupNotificationsModel; property: "sortOrder"; value: Qt.DescendingOrder }

    Component { id: presentation; Tiger.Notice {} }
    function style(win) {
        if (!win?.mainItem || !win.modelInterface) return
        if (win.type === Notices.Notifications.JobType &&
            !/kde.?connect/i.test(win.desktopEntry + " " + win.applicationIconName + " " + win.applicationName)) return
        const original = win.mainItem.children.find(child => child.contentItem?.modelInterface)
        if (!original) return
        presentation.createObject(win.mainItem, {
            bridge: bridge, popup: win, original: original, stack: stack
        })
    }
    signal destroyedStyle()
    Component.onDestruction: destroyedStyle()
    Connections {
        target: stack.windows
        function onObjectAdded(index, object) { stack.style(object) }
    }
}
