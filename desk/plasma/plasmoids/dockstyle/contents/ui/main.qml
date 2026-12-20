pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import QtQml.Models
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as K
import "../../../../tigershell" as Tiger

// Appearance only. Plasma owns the model, delegates, launcher actions, drops and window switching.
PlasmoidItem {
    id: root
    preferredRepresentation: fullRepresentation
    Plasmoid.constraintHints: PlasmaCore.Applet.CanFillArea
    toolTipMainText: ""
    toolTipSubText: ""
    fullRepresentation: Item {
        Layout.minimumWidth: 0
        Layout.preferredWidth: 0
        Layout.maximumWidth: 0
    }
    property Item manager
    property var missing: []
    property bool watchNotice: false
    property string failure: ""
    property var sending: ({})
    property string recipient: ""
    Timer { id: clearFailure; interval: 10000; onTriggered: root.failure = "" }
    readonly property var labels: ({
        "org.kde.konsole": "Terminal", "org.kde.dolphin": "Files", "firefox-esr": "Browser",
        "org.wireshark.Wireshark": "Wireshark", "kali-burpsuite": "Burp Suite"
    })
    Tiger.Desk {
        id: desk
        onNoticeArea: area => { if (area === "devices") root.watchNotice = true }
        onShowWindow: name => { if (name === "watch") root.watchNotice = false }
        onChanged: area => {
            if (area === "setup") root.refresh()
            if (area === "phone") root.phone()
        }
    }
    function refresh() {
        desk.state("setup", data => {
            root.missing = data.missing || []
            root.watchNotice = !!data.watchNotice
            root.failure = data.failed || ""
            if (root.failure) clearFailure.restart()
        })
    }
    function phone() {
        desk.state("phone", data => {
            root.sending = data.sending || {}
            const phone = (data.devices || []).find(d => d.id === data.main && d.paired && d.reachable && d.permissions?.files)
            root.recipient = phone?.id || ""
        })
    }
    // Plasma 6 exposes taskList and tasksModel on the native applet in this panel.
    // If that contract changes, leave its own labels and markers untouched.
    function findManager(item) {
        if (!item) return null
        if (item.iconsOnly && item.taskList && item.tasksModel) return item
        for (const child of item.children) {
            const found = findManager(child)
            if (found) return found
        }
        return null
    }
    Component.onCompleted: { refresh(); phone() }
    Timer {
        id: locate
        property int attempts: 0
        interval: 350
        running: !root.manager && attempts < 30
        repeat: true
        onTriggered: {
            root.manager = root.findManager(root.Window.window?.contentItem)
            ++attempts
        }
    }
    // Keep one set of bindings for each native delegate's lifetime. Rebuilding
    // every binding on insert would restore the old tooltip over the new one.
    property var styles: []
    function attach() {
        const list = manager?.taskList
        if (!list) return
        styles = styles.filter(style => style?.tile?.parent === list)
        for (const tile of list.children) {
            if (tile.tasksRoot !== manager || !tile.model || tile.inPopup) continue
            if (!styles.some(style => style.tile === tile))
                styles.push(decoration.createObject(tile, {tile: tile}))
        }
    }
    onManagerChanged: if (manager) Qt.callLater(attach)
    Connections {
        target: root.manager?.taskList || null
        function onChildrenChanged() { Qt.callLater(root.attach) }
    }
    Component.onDestruction: {
        for (const style of styles) if (typeof style?.destroy === "function") style.destroy()
    }
    Component {
        id: decoration
        Item {
            id: style
            required property Item tile
            anchors.fill: parent
            readonly property var task: tile?.model
            readonly property string app: tile?.appId || ""
            readonly property string name: root.labels[app] || tile?.appName || task?.display || app
            readonly property bool unavailable: root.missing.includes(app)
            readonly property bool phone: app.endsWith(".phone")
            readonly property bool sending: phone && root.sending.percent !== undefined
            readonly property bool group: !!task?.IsGroupParent
            readonly property bool alert: (root.watchNotice && app.endsWith(".watch"))
                                          || !!task?.IsDemandingAttention || !!tile?.smartLauncherItem?.urgent
            readonly property bool progress: !!tile?.smartLauncherItem?.progressVisible
            readonly property bool starting: !!task?.IsStartup
            readonly property Item spinner: {
                if (starting && tile) {
                    for (const box of tile.children)
                        for (const overlay of box.children)
                            if (overlay.item instanceof T.BusyIndicator) return overlay
                }
                return null
            }
            property bool byPointer: false
            readonly property bool focusMark: !!tile?.activeFocus && !byPointer && !tracker.hovered
            readonly property bool show: (tracker.hovered || files.containsDrag || !!problem)
                                         && !tile?.contextMenu && !root.manager?.groupDialog
            readonly property Item frame: tile ? Array.from(tile.children).find(
                child => child.basePrefix !== undefined && child.imagePath === "widgets/tasks") || null : null
            property string problem: ""
            readonly property string status: problem ? problem : unavailable ? name + " is not installed"
                    : files.containsDrag ? files.hint
                    : sending ? "Sending, " + root.sending.percent + "%"
                    : phone && root.sending.unknown ? "Check the phone connection"
                    : alert && app.endsWith(".watch") ? "Watch: a new device"
                    : progress ? (app.endsWith(".phone") ? "Sending, " : name + ", ") + tile.smartLauncherItem.progress + "%"
                    : name
            readonly property string prefix: root.failure === app && app ? "failed" : starting ? ""
                                             : focusMark ? "keyboard" : group ? "multiple" : ""
            Binding {
                target: style.spinner
                property: "visible"
                value: false
                when: !!style.spinner
            }
            Binding {
                target: style.tile
                property: "active"
                value: false
                when: !!style.tile
            }
            Binding {
                target: style.frame
                property: "prefix"
                value: style.starting ? "" : style.prefix || style.frame?.basePrefix || ""
                when: !!style.frame
            }
            Binding {
                target: style.tile
                property: "opacity"
                value: style.unavailable ? 0.4 : 0.5
                when: !!style.tile && (style.unavailable || style.starting)
            }
            Connections {
                target: style.tile
                function onActiveFocusChanged() { if (!style.tile.activeFocus) style.byPointer = false }
            }
            HoverHandler {
                id: tracker
                onHoveredChanged: if (hovered) style.byPointer = true
            }
            Rectangle {
                visible: tracker.hovered || files.containsDrag
                anchors.centerIn: parent
                width: Math.max(0, Math.min(parent.width, parent.height) - 4)
                height: width
                radius: 14
                color: Qt.alpha(desk.ink, .07)
            }
            Timer { id: clearProblem; interval: 4500; onTriggered: style.problem = "" }
            DropArea {
                id: files
                anchors.fill: parent
                enabled: style.phone && !style.unavailable
                keys: ["text/uri-list"]
                property string hint
                property string targetId
                onEntered: event => {
                    targetId = root.recipient
                    const count = event.urls.length
                    hint = !targetId ? "Connect a phone with Files access"
                                     : count === 1 ? "Send 1 file" : "Send " + count + " files"
                    event.accepted = count > 0
                }
                onDropped: event => {
                    if (!targetId || targetId !== root.recipient || !event.urls.length) return
                    const paths = []
                    for (const url of event.urls) {
                        const value = url.toString()
                        if (!value.startsWith("file:///")) return
                        paths.push(decodeURIComponent(value.slice(7)))
                    }
                    event.accept(Qt.CopyAction)
                    desk.act("phone", "send", {id: targetId, files: paths}, answer => {
                        if (!answer.ok && style) {
                            style.problem = answer.message
                            clearProblem.restart()
                        }
                    })
                }
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height - 2
                width: 36
                height: 2
                radius: 1
                visible: style.sending && !style.progress
                color: desk.palette.lineStrong || desk.muted
                Rectangle {
                    width: Math.round(parent.width * (root.sending.percent || 0) / 100)
                    height: 2
                    radius: 1
                    color: desk.accent
                }
            }
            Rectangle {
                visible: style.alert
                x: parent.width - 14
                y: 4
                width: 10
                height: 10
                radius: 5
                color: desk.palette.stateWarn || desk.warning
            }
            Timer {
                id: expand
                running: style.show && style.group
                interval: 400
                onTriggered: style.showGroup = true
            }
            property bool showGroup: false
            onShowChanged: if (!show) showGroup = false
            Loader {
                active: style.show
                sourceComponent: Component {
                    PlasmaCore.Dialog {
                        id: popup
                        visualParent: style.tile
                        location: PlasmaCore.Types.BottomEdge
                        type: PlasmaCore.Dialog.Tooltip
                        backgroundHints: PlasmaCore.Dialog.NoBackground
                        outputOnly: true
                        visible: style.show
                        mainItem: Item {
                            width: style.showGroup ? Math.round(236 * desk.scale) : Math.min(360, Math.ceil(label.implicitWidth) + 16)
                            height: surface.height + 8
                            Rectangle {
                                id: surface
                                width: parent.width
                                height: style.showGroup ? titles.height + 54 : Math.round(24 * desk.scale)
                                radius: style.showGroup ? 10 : 6
                                color: desk.palette.surfaceMenu || desk.raised
                                K.Icon {
                                    visible: style.showGroup
                                    x: 12
                                    y: 12
                                    width: 22
                                    height: 22
                                    source: style.task?.decoration || ""
                                }
                                Text {
                                    id: label
                                    x: style.showGroup ? 42 : 8
                                    y: ((style.showGroup ? 44 : parent.height) - height) / 2
                                    width: parent.width - x - 8
                                    text: style.status
                                    textFormat: Text.PlainText
                                    font.family: "Geist"
                                    font.pixelSize: Math.round((style.showGroup ? 13 : 12) * desk.scale)
                                    font.weight: style.showGroup ? Font.DemiBold : Font.Normal
                                    color: desk.ink
                                    elide: Text.ElideRight
                                }
                                Column {
                                    id: titles
                                    y: 42
                                    width: parent.width
                                    Repeater {
                                        model: DelegateModel {
                                            model: style.showGroup ? root.manager?.tasksModel : null
                                            rootIndex: style.tile.modelIndex()
                                            delegate: Item {
                                                id: windowRow
                                                required property var model
                                                required property int index
                                                visible: index < 8
                                                width: titles.width
                                                height: Math.round(26 * desk.scale)
                                                Text {
                                                    x: 20
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: age.x - x - 8
                                                    font.family: "Geist"
                                                    font.pixelSize: Math.round(12 * desk.scale)
                                                    color: desk.ink
                                                    textFormat: Text.PlainText
                                                    text: windowRow.model.display || ""
                                                    elide: Text.ElideRight
                                                }
                                                Text {
                                                    id: age
                                                    anchors.right: parent.right
                                                    anchors.rightMargin: 20
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    font.family: "Geist Mono"
                                                    font.pixelSize: Math.round(11 * desk.scale)
                                                    color: desk.palette.textTertiary || desk.muted
                                                    text: {
                                                        const stamp = windowRow.model.LastActivated
                                                        const seconds = (Date.now() - new Date(stamp).getTime()) / 1000
                                                        return !stamp || seconds >= 60 || !(seconds >= 0) ? "idle"
                                                            : seconds.toFixed(1) + " s ago"
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
