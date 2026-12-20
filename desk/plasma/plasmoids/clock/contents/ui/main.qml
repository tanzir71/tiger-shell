pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as C
import org.kde.kirigami as K
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.clock as Time
import org.kde.notificationmanager as Notices
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: Qt.formatDate(now, "dddd d MMMM yyyy")
    toolTipSubText: "Calendar, notices and Quiet"
    Tiger.Desk { id: desk }
    Time.Clock { id: clock; trackSeconds: false }
    Notices.Settings { id: settings; live: true }
    // The tray still hosts the server. Its "Always hidden" setting alone
    // would put a second, unrelated history button in the overflow menu.
    readonly property var tray: Plasmoid.containment?.applets.find(a => a.pluginName === "org.kde.plasma.systemtray") || null
    readonly property var serverApplet: tray?.applets.find(a => a.pluginName === "org.kde.plasma.notifications") || null
    function hideDuplicate() {
        if (serverApplet && serverApplet.status !== PlasmaCore.Types.HiddenStatus)
            serverApplet.status = PlasmaCore.Types.HiddenStatus
    }
    onServerAppletChanged: Qt.callLater(hideDuplicate)
    // Keep Plasma's popup windows, timers, history and inhibition. If its
    // private applet module changes, only this optional styling falls back.
    Loader {
        active: !!root.serverApplet
        property var bridge: desk
        source: "NoticeStack.qml"
    }
    Connections {
        target: root.serverApplet
        function onStatusChanged() { Qt.callLater(root.hideDuplicate) }
    }
    readonly property date now: clock.dateTime
    readonly property color ink: desk.palette.textPrimary || desk.ink
    readonly property color secondary: desk.palette.textSecondary || desk.secondary
    readonly property color tertiary: desk.palette.textTertiary || desk.muted
    readonly property color accent: desk.palette.accentBase || desk.accent
    readonly property color accentInk: desk.palette.accentOn || desk.onAccent
    readonly property color surface: desk.palette.surfaceRaised || desk.raised
    readonly property color hover: desk.palette.surfaceHover || desk.chosen
    readonly property date until: settings.notificationsInhibitedUntil
    readonly property bool timed: until > now
    readonly property bool quiet: timed || Notices.Server.inhibited
    readonly property string quietText: {
        if (!quiet) return "Off"
        if (!timed) return "Paused by the system"
        const end = until.getFullYear() >= 9999 ? "Until I turn it off" : "Until " + Qt.formatTime(until, "HH:mm")
        return end + (settings.criticalPopupsInDoNotDisturbMode ? ". Warnings still show." : "")
    }
    property bool choosing: false
    property bool showAll: false
    property int offset: 0
    onExpandedChanged: {
        offset = 0
        showAll = choosing = false
    }
    function setQuiet(duration) {
        const end = new Date()
        if (duration === "hour") end.setTime(end.getTime() + 3600000)
        if (duration === "morning") {
            if (end.getHours() >= 8) end.setDate(end.getDate() + 1)
            end.setHours(8, 0, 0, 0)
        }
        if (duration === "forever") end.setFullYear(9999, 0, 1)
        if (duration === "off") settings.notificationsInhibitedUntil = undefined
        else settings.notificationsInhibitedUntil = end
        settings.save()
        choosing = false
    }
    component Words: Text {
        property int pixels: 12
        font.family: "Geist"
        font.pixelSize: Math.round(pixels * desk.scale)
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        color: root.ink
    }
    component Action: C.AbstractButton {
        id: action
        implicitHeight: Math.round(26 * desk.scale)
        implicitWidth: implicitContentWidth + leftPadding + rightPadding
        padding: 0
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        background: Rectangle {
            radius: 6
            color: action.hovered || action.down ? root.hover : "transparent"
            border.color: root.accent
            border.width: action.visualFocus ? 1 : 0
        }
        contentItem: Words {
            text: action.text
            horizontalAlignment: Text.AlignHCenter
            color: root.accent
        }
    }
    compactRepresentation: Action {
        id: timeButton
        text: Qt.formatDateTime(root.now, desk.showDate ? "ddd d MMM  HH:mm" : "HH:mm")
        horizontalPadding: 3
        Layout.minimumWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
        Layout.maximumHeight: 30
        onClicked: root.expanded = !root.expanded
        contentItem: Words {
            text: timeButton.text
            pixels: 13
            font.weight: Font.Medium
            horizontalAlignment: Text.AlignHCenter
        }
    }
    fullRepresentation: Tiger.PopupFrame {
        id: view
        bridge: desk
        spacing: 10
        readonly property int rowSize: Math.round(30 * desk.scale)
        readonly property date month: new Date(root.now.getFullYear(), root.now.getMonth() + root.offset, 1, 12)
        readonly property int lead: (month.getDay() + 6) % 7
        readonly property int weeks: Math.ceil((lead + new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()) / 7)
        readonly property int noticeHeight: Math.round(48 * desk.scale)
        readonly property bool more: history.count > 4
        Connections {
            target: root
            function onExpandedChanged() { if (root.expanded) view.resetScroll() }
        }
        Keys.onEscapePressed: event => {
            if (root.choosing) root.choosing = false
            else if (root.showAll) root.showAll = false
            else root.expanded = false
            event.accepted = true
        }
        Item {
            Layout.fillWidth: true
            implicitHeight: Math.round(64 * desk.scale) + view.rowSize * view.weeks
            RowLayout {
                x: 6
                width: parent.width - 6
                spacing: 0
                Action {
                    Layout.fillWidth: true
                    Accessible.name: "Go to today"
                    onClicked: root.offset = 0
                    contentItem: Words {
                        text: root.offset ? Qt.formatDate(view.month, "MMMM yyyy") : Qt.formatDate(root.now, "dddd d MMMM")
                        pixels: 15
                        font.weight: Font.DemiBold
                    }
                }
                Repeater {
                    model: [-1, 1]
                    delegate: Action {
                        id: arrow
                        required property int modelData
                        implicitWidth: implicitHeight
                        Accessible.name: modelData < 0 ? "Previous month" : "Next month"
                        onClicked: root.offset += modelData
                        contentItem: Item {
                            K.Icon {
                                anchors.centerIn: parent
                                width: Math.round(14 * desk.scale)
                                height: width
                                source: desk.icon(arrow.modelData < 0 ? "caret-left" : "caret-right")
                                isMask: true
                                color: root.secondary
                            }
                        }
                    }
                }
            }
            Grid {
                id: calendar
                x: 18
                y: Math.round(35 * desk.scale)
                width: parent.width - 36
                columns: 7
                Repeater {
                    model: ["M", "T", "W", "T", "F", "S", "S"]
                    delegate: Words {
                        required property string modelData
                        width: calendar.width / 7
                        height: Math.round(29 * desk.scale)
                        horizontalAlignment: Text.AlignHCenter
                        text: modelData
                        pixels: 11
                        color: root.tertiary
                    }
                }
                Repeater {
                    model: 7 * view.weeks
                    delegate: Item {
                        id: day
                        required property int index
                        readonly property date dateValue: new Date(view.month.getFullYear(), view.month.getMonth(), index - view.lead + 1, 12)
                        readonly property bool current: dateValue.getMonth() === view.month.getMonth()
                        readonly property bool today: dateValue.toDateString() === root.now.toDateString()
                        width: calendar.width / 7
                        height: view.rowSize
                        Accessible.role: Accessible.StaticText
                        Accessible.name: Qt.formatDate(dateValue, "dddd d MMMM yyyy")
                        Rectangle {
                            anchors.centerIn: parent
                            width: Math.round(28 * desk.scale)
                            height: Math.round(26 * desk.scale)
                            radius: 6
                            visible: day.today
                            color: root.accent
                        }
                        Words {
                            anchors.centerIn: parent
                            text: day.dateValue.getDate()
                            color: day.today ? root.accentInk : day.current ? root.ink : root.tertiary
                        }
                    }
                }
            }
        }
        Notices.Notifications {
            id: history
            showNotifications: true
            showJobs: false
            showExpired: true
            showDismissed: true
            showAddedDuringInhibition: true
            blacklistedDesktopEntries: settings.historyBlacklistedApplications
            blacklistedNotifyRcNames: settings.historyBlacklistedServices
            sortMode: Notices.Notifications.SortByDate
            sortOrder: Qt.DescendingOrder
            groupMode: Notices.Notifications.GroupDisabled
        }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 24 + Math.round(16 * desk.scale) + recent.height + (view.more ? allButton.height : 0)
            radius: 12
            color: root.surface
            RowLayout {
                id: heading
                x: 12
                y: 12
                width: parent.width - 24
                height: Math.round(16 * desk.scale)
                Words {
                    Layout.fillWidth: true
                    text: !history.count ? "Nothing since you signed in."
                        : root.showAll || recent.itemAtIndex(0)?.earlier ? "Earlier" : "Earlier today"
                    font.weight: history.count ? Font.Medium : Font.Normal
                    color: history.count ? root.ink : root.secondary
                }
                Action {
                    visible: history.count > 0
                    text: "Clear"
                    implicitHeight: heading.height
                    onClicked: {
                        history.clear(Notices.Notifications.ClearExpired)
                        root.showAll = false
                    }
                }
            }
            ListView {
                id: recent
                x: 12
                y: heading.y + heading.height + 2
                width: parent.width - 24
                height: Math.min(root.showAll ? 7 : 4, history.count) * view.noticeHeight
                clip: true
                interactive: root.showAll && history.count > 7
                boundsBehavior: Flickable.StopAtBounds
                model: history
                C.ScrollBar.vertical: C.ScrollBar { policy: recent.interactive ? C.ScrollBar.AsNeeded : C.ScrollBar.AlwaysOff }
                delegate: Action {
                    id: notice
                    required property int index
                    required property var model
                    readonly property date when: model.updated || model.created
                    readonly property bool earlier: when.toDateString() !== root.now.toDateString()
                    readonly property string titleText: model.summary || model.applicationName || ""
                    readonly property string appIcon: {
                        const icon = model.applicationIconName || model.iconName || ""
                        // The monochrome bar glyph and full-colour app icon can share a name.
                        if (/^tiger-(phone|watch|nabbit|ingle|saydraft|shell|shortcut|slate|toolbox|vault)$/.test(icon))
                            return "file:///usr/share/icons/TigerShell/64x64/apps/" + icon + ".png"
                        return /^[\w.-]+$/.test(icon) ? icon : desk.icon("bell")
                    }
                    // Never ask the renderer to load remote content from notification markup.
                    readonly property string detail: (model.body || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ")
                        .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, "\"").replace(/&amp;/g, "&").trim()
                    width: recent.width
                    height: view.noticeHeight
                    horizontalPadding: 4
                    Accessible.name: titleText + ". " + detail
                    onClicked: {
                        if (model.hasDefaultAction) {
                            history.invokeDefaultAction(history.index(index, 0))
                            root.expanded = false
                        } else info.visible = !info.visible
                    }
                    C.ToolTip {
                        id: info
                        timeout: 6000
                        contentItem: Words {
                            text: notice.detail || notice.titleText
                            wrapMode: Text.Wrap
                            elide: Text.ElideNone
                        }
                        width: Math.min(implicitWidth, view.innerWidth)
                    }
                    contentItem: RowLayout {
                        spacing: 10
                        Item {
                            Layout.preferredWidth: Math.round(22 * desk.scale)
                            Layout.preferredHeight: Layout.preferredWidth
                            Image {
                                id: tile
                                anchors.fill: parent
                                source: notice.appIcon.startsWith("file:") ? notice.appIcon : ""
                                mipmap: true
                            }
                            K.Icon {
                                anchors.fill: parent
                                visible: tile.status !== Image.Ready
                                source: notice.appIcon.startsWith("file:") ? desk.icon("bell") : notice.appIcon
                            }
                        }
                        ColumnLayout {
                            spacing: 1
                            Layout.fillWidth: true
                            Words { Layout.fillWidth: true; font.weight: Font.Medium; text: notice.titleText }
                            Words {
                                Layout.fillWidth: true
                                text: notice.detail
                                visible: !!text
                                pixels: 11
                                color: root.secondary
                            }
                        }
                        Words {
                            pixels: 11
                            color: root.tertiary
                            text: notice.earlier ? Qt.formatDate(notice.when, "d MMM") : Qt.formatTime(notice.when, "HH:mm")
                        }
                    }
                }
            }
            Action {
                id: allButton
                anchors.top: recent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                visible: view.more
                text: root.showAll ? "Show less" : "Show all"
                onClicked: {
                    root.showAll = !root.showAll
                    recent.positionViewAtBeginning()
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: quietRow.height + (root.choosing ? options.implicitHeight + 10 : 0)
            radius: 12
            color: root.surface
            Action {
                id: quietRow
                width: parent.width
                height: 24 + Math.round(31 * desk.scale)
                horizontalPadding: 12
                Accessible.name: "Quiet. " + root.quietText
                onClicked: root.choosing = !root.choosing
                contentItem: RowLayout {
                    spacing: 10
                    K.Icon {
                        source: desk.icon(root.quiet ? "bell-slash" : "bell")
                        isMask: true
                        color: root.secondary
                        Layout.preferredWidth: Math.round(16 * desk.scale)
                        Layout.preferredHeight: Layout.preferredWidth
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Words { text: "Quiet"; font.weight: Font.Medium }
                        Words { Layout.fillWidth: true; text: root.quietText; color: root.secondary; pixels: 11 }
                    }
                    Rectangle {
                        Layout.preferredWidth: Math.round(30 * desk.scale)
                        Layout.preferredHeight: Math.round(18 * desk.scale)
                        radius: height / 2
                        color: root.quiet ? root.accent : Qt.tint(root.surface, Qt.alpha(root.ink, .2))
                        Rectangle {
                            width: parent.height - 4
                            height: width
                            x: root.quiet ? parent.width - width - 2 : 2
                            y: 2
                            radius: width / 2
                            color: root.quiet ? root.accentInk : root.ink
                        }
                    }
                }
            }
            ColumnLayout {
                id: options
                visible: root.choosing
                anchors.top: quietRow.bottom
                width: parent.width
                spacing: 2
                Repeater {
                    model: [["hour", "1 hour"], ["morning", "Until morning (08:00)"], ["forever", "Until I turn it off"], ["off", "Turn Quiet off"]]
                    delegate: Action {
                        id: choice
                        required property var modelData
                        Layout.fillWidth: true
                        horizontalPadding: 38
                        visible: modelData[0] !== "off" || root.timed
                        text: modelData[1]
                        onClicked: root.setQuiet(modelData[0])
                        contentItem: Words { text: choice.text }
                    }
                }
            }
        }
    }
}
