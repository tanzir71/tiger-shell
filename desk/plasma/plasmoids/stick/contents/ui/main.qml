pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.components as PC
import org.kde.plasma.workspace.dbus as DBus
import org.kde.taskmanager as TaskManager
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Tiger Shell"
    toolTipSubText: "About this stick, settings and power"
    property var windowInfo: ({})
    property int revision: 0
    Tiger.Desk {
        id: desk
        onChanged: area => { if (area === "front") root.refresh() }
    }
    function refresh() {
        const ticket = ++revision
        desk.state("front", data => {
            if (!root || ticket !== root.revision || !retry) return
            if (data.bar) root.windowInfo = data.bar
            else if (data.ok === false && retry.attempts < 8) retry.restart()
        })
    }
    Timer {
        id: retry
        property int attempts: 0
        interval: 2000
        onTriggered: { attempts++; root.refresh() }
    }
    // Plasma's global menu only offers the full row or a compact button.
    // In full mode it hides itself when the window exports no menus.
    readonly property bool compact: !windowInfo.desktop && !windowInfo.own && desk.barSpace < 1400
    function sizeBar() {
        const items = Plasmoid.containment?.applets || []
        for (let i = 0; i < items.length; ++i) {
            const item = items[i]
            if (item.pluginName === "org.kde.plasma.appmenu" && item.configuration.compactView !== compact)
                item.configuration.compactView = compact
            if (item.pluginName === "org.kde.plasma.digitalclock") {
                if (item.configuration.showDate !== desk.showDate) item.configuration.showDate = desk.showDate
                const size = Math.round(9 * desk.scale)
                if (item.configuration.fontSize !== size) item.configuration.fontSize = size
            }
        }
    }
    onCompactChanged: Qt.callLater(sizeBar)
    // Restore the full menu for the next app if the previous one ran out of space.
    onFrontChanged: Qt.callLater(sizeBar)
    Connections {
        target: desk
        function onBarSpaceChanged() { Qt.callLater(root.sizeBar) }
    }
    Connections {
        target: Plasmoid.containment
        function onAppletsChanged() { Qt.callLater(root.sizeBar) }
    }
    Component.onCompleted: { refresh(); Qt.callLater(sizeBar) }
    // The app in front is named in bold before its menus, by the name its dock tile has.
    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
    }
    readonly property var names: ({"org.kde.dolphin": "Files", "org.kde.konsole": "Terminal",
                                   "firefox-esr": "Browser", "org.keepassxc.KeePassXC": "Vault"})
    readonly property string front: {
        if (windowInfo.name) return windowInfo.name
        const index = tasks.activeTask
        if (!index || !index.valid) return windowInfo.id ? windowInfo.id.split(".").pop() : ""
        const id = String(tasks.data(index, TaskManager.AbstractTasksModel.AppId) || "").replace(/\.desktop$/, "")
        if (id === "io.github.tanzir71.tigershell.ui") return windowInfo.id?.split(".").pop() || ""
        return names[id] || String(tasks.data(index, TaskManager.AbstractTasksModel.AppName) || "")
    }
    property string detail: ""
    property string confirmOff: ""
    property bool working: false
    property int request: 0
    onExpandedChanged: {
        if (!root.expanded) {
            request++
            working = false
            confirmOff = ""
            detail = ""
        }
    }

    function choose(control: string) {
        if (working) return
        if (control === "look") {
            root.expanded = false
            desk.call("Toggle", ["look"], () => {})
            return
        }
        if ((control === "power.off" || control === "eject") && confirmOff !== control) {
            confirmOff = control
            detail = "Save your open files first. Press again, then wait for the computer to turn off before removing the stick."
            return
        }
        confirmOff = ""
        const leaving = ({eject: "eject", "power.off": "off", "power.sleep": "sleep"})[control]
        const about = control === "stick.space"
        const ticket = ++request
        const intro = about ? "Tiger Shell on Kali Linux\n" : ""
        detail = intro
        working = true
        DBus.SessionBus.asyncCall({
            service: "io.github.tanzir71.TigerShell",
            path: "/io/github/tanzir71/TigerShell",
            iface: "io.github.tanzir71.TigerShell.Desk",
            member: leaving ? "Act" : about ? "Get" : "Set",
            // The Plasma D-Bus plugin reads the arguments as one structure, so the signature is in brackets.
            signature: leaving ? "(sss)" : about ? "(s)" : "(ss)",
            arguments: leaving ? ["leave", leaving, "{}"] : about ? [control] : [control, ""]
        }, function(reply) {
            if (!root || ticket !== root.request) return
            root.working = false
            const data = JSON.parse(reply.value)
            if (about || !data.ok) root.detail = intro + (data.text || data.message)
            else root.expanded = false
        }, function(reply) {
            if (!root || ticket !== root.request) return
            root.working = false
            root.detail = intro + (reply.error.message || "Start the Tiger Shell service and try again.")
        })
    }

    compactRepresentation: RowLayout {
        spacing: 4
        Layout.preferredWidth: implicitWidth
        PC.ToolButton {
            text: root.toolTipMainText
            display: QQC2.AbstractButton.IconOnly
            icon.name: "tiger-shell"
            // The tiger is 16 pixel art. Any size but a multiple of 16 smears it.
            icon.width: 16
            icon.height: 16
            Layout.preferredWidth: 30
            onClicked: root.expanded = !root.expanded
        }
        PC.Label {
            visible: root.front.length > 0
            Layout.maximumWidth: 160
            Layout.rightMargin: 4
            text: root.front
            textFormat: Text.PlainText
            elide: Text.ElideRight
            font.family: "Geist"
            font.pixelSize: Math.round(12 * desk.scale)
            font.weight: Font.DemiBold
        }
        Repeater {
            model: root.windowInfo.desktop ? ["Open", "Arrange", "Look", "Help"] : []
            delegate: PC.ToolButton {
                required property string modelData
                text: modelData
                font.family: "Geist"
                font.pixelSize: Math.round(12 * desk.scale)
                leftPadding: 8
                rightPadding: 8
                onClicked: {
                    if (text === "Look" || text === "Open")
                        desk.call("Toggle", [text === "Look" ? "look" : "launcher"], () => {})
                    else desk.call("Set", [text === "Help" ? "desk.help" : "desk.arrange", ""], () => {})
                }
            }
        }
    }
    // A menu as in 1.2's: 26 rows that touch, filled on hover with no outline, Geist 12, and a
    // hairline between groups.
    component Hairline: Rectangle {
        Layout.fillWidth: true
        Layout.leftMargin: 8
        Layout.rightMargin: 8
        Layout.topMargin: 4
        Layout.bottomMargin: 4
        implicitHeight: 1
        color: Qt.alpha(desk.ink, .1)
    }
    fullRepresentation: Item {
        id: panel
        // 8 under the bar, every corner round, like the control centre.
        readonly property var popup: Window.window
        onPopupChanged: if (popup && popup.margin !== undefined) popup.margin = 8
        // Plasma adds the 14 px dialog inset. Keep five of those pixels around the menu rows.
        readonly property int inset: popup?.leftPadding ?? 14
        Layout.preferredWidth: Math.round(216 * desk.scale) - 2 * inset
        Layout.preferredHeight: rows.implicitHeight + 10 - 2 * inset
        Layout.minimumWidth: Layout.preferredWidth
        Layout.maximumWidth: Layout.preferredWidth
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumHeight: Layout.preferredHeight
        ColumnLayout {
            id: rows
            x: 5 - panel.inset
            y: 5 - panel.inset
            width: panel.width - 2 * x
            spacing: 0
            Repeater {
                model: [
                    {label: "About this stick", control: "stick.space"},
                    {label: "Storage and copies", control: "stick.backup"},
                    {label: "Look", control: "look"},
                    {label: "Settings", control: "desk.settings"},
                    {label: "Lock", control: "power.lock", group: true, key: "Super L"},
                    {label: "Sleep", control: "power.sleep"},
                    {label: "Save and eject", control: "eject", group: true},
                    {label: "Shut down", control: "power.off"}
                ]
                delegate: ColumnLayout {
                    id: entry
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 0
                    Hairline { visible: !!entry.modelData.group }
                    QQC2.AbstractButton {
                        id: row
                        readonly property bool danger: root.confirmOff === entry.modelData.control
                        readonly property bool lit: hovered || visualFocus || down
                        Layout.fillWidth: true
                        implicitHeight: Math.round(26 * desk.scale)
                        leftPadding: 8
                        rightPadding: 8
                        hoverEnabled: true
                        focusPolicy: Qt.StrongFocus
                        enabled: !root.working
                        text: danger ? "Confirm " + entry.modelData.label.toLowerCase() : entry.modelData.label
                        Accessible.name: text
                        Keys.onReturnPressed: click()
                        Keys.onDownPressed: nextItemInFocusChain(true).forceActiveFocus(Qt.TabFocusReason)
                        Keys.onUpPressed: nextItemInFocusChain(false).forceActiveFocus(Qt.BacktabFocusReason)
                        background: Rectangle {
                            radius: 6
                            color: row.lit ? desk.accent : "transparent"
                        }
                        contentItem: Text {
                            text: row.text
                            textFormat: Text.PlainText
                            font.family: "Geist"
                            font.pixelSize: Math.round(12 * desk.scale)
                            color: row.lit ? desk.onAccent : row.danger ? Kirigami.Theme.negativeTextColor : row.enabled ? desk.ink : desk.muted
                            verticalAlignment: Text.AlignVCenter
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.right: parent.right
                                text: entry.modelData.key || ""
                                font.family: "Geist Mono"
                                font.pixelSize: Math.round(11 * desk.scale)
                                color: row.lit ? desk.onAccent : desk.muted
                            }
                        }
                        onClicked: root.choose(entry.modelData.control)
                    }
                }
            }
            Hairline { visible: root.detail.length > 0 }
            Text {
                Layout.fillWidth: true
                leftPadding: 10
                rightPadding: 10
                bottomPadding: 4
                visible: root.detail.length > 0
                text: root.detail
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font.family: "Geist"
                font.pixelSize: Math.round(12 * desk.scale)
                color: desk.muted
            }
        }
    }
}
