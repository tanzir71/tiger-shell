pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import org.kde.kirigami as K
import org.kde.plasma.core as PlasmaCore

PlasmaCore.Dialog {
    id: menu
    required property var bridge
    signal opening()
    signal choose(string action, string key, string name)
    property var rows: []
    readonly property real textScale: bridge.scale
    location: PlasmaCore.Types.TopEdge
    type: PlasmaCore.Dialog.PopupMenu
    hideOnWindowDeactivate: true
    backgroundHints: PlasmaCore.Dialog.NoBackground
    visible: false

    function openList() {
        if (visible) { visible = false; return }
        opening()
        bridge.state("workspaces", data => {
            if (!Array.isArray(data)) {
                menu.rows = [{label: data.message, disabled: true}]
            } else {
                const current = data.find(row => row.current)
                menu.rows = data.map(row => ({label: row.name, key: row.id, checked: row.current, action: "go"}))
                    .concat([{label: "New workspace", action: "new", name: "Workspace " + (data.length + 1),
                              divider: true, disabled: data.length >= 20},
                             {label: "Rename this one…", action: "name", key: current.id, name: current.name},
                             {label: "Remove this one", action: "remove", key: current.id, disabled: data.length === 1},
                             {label: "Super N keeps into…", action: "sheets", divider: true}])
            }
            list.currentIndex = -1
            menu.visible = true
            menu.requestActivate()
            list.forceActiveFocus()
        })
    }
    function select(row) {
        if (!row || row.disabled) return
        if (row.action === "sheets") {
            bridge.act("notes", "menu", {}, data => {
                if (!data.ok) {
                    menu.rows = [{label: data.message, disabled: true}]
                    return
                }
                const choices = ["", ...data.sheets].map(n => ({label: n || "Today’s sheet",
                    checked: data.selected === n, key: data.workspace, name: n, action: "choose"}))
                menu.rows = [{label: "Super N keeps into", disabled: true}].concat(choices, [
                    {label: "New sheet…", action: "newSheet", key: data.workspace, divider: true},
                    {label: "Open it in Slate     Super Shift N", action: "open", divider: true},
                    {label: "Review sheet", action: "review"}])
                list.currentIndex = -1
                list.contentY = 0
            })
            return
        }
        visible = false
        choose(row.action, row.key || "", row.name || "")
    }
    mainItem: Item {
        width: Math.round(230 * menu.textScale)
        height: Math.min(Math.round(menu.rows.length * 26 * menu.textScale + 36), Screen.height - 95)
        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 6
            anchors.bottomMargin: 2
            radius: 10
            color: menu.bridge.palette.surfaceMenu || menu.bridge.raised
            ListView {
                id: list
                anchors.fill: parent
                anchors.margins: 5
                clip: true
                model: menu.rows
                boundsBehavior: Flickable.StopAtBounds
                Keys.onEscapePressed: menu.visible = false
                Keys.onReturnPressed: menu.select(menu.rows[currentIndex])
                Keys.onSpacePressed: menu.select(menu.rows[currentIndex])
                C.ScrollBar.vertical: C.ScrollBar {}
                delegate: Item {
                    id: entry
                    required property int index
                    required property var modelData
                    readonly property int gap: modelData.divider ? 9 : 0
                    width: list.width
                    height: Math.round(26 * menu.textScale) + gap
                    Rectangle {
                        visible: entry.gap > 0
                        x: 8
                        width: parent.width - 16
                        y: 4
                        height: 1
                        color: menu.bridge.palette.lineHairline || menu.bridge.muted
                    }
                    C.AbstractButton {
                        id: button
                        y: entry.gap
                        width: parent.width
                        height: parent.height - y
                        hoverEnabled: true
                        enabled: !entry.modelData.disabled
                        focusPolicy: Qt.NoFocus
                        Accessible.name: entry.modelData.label
                        Accessible.role: Accessible.MenuItem
                        Accessible.checked: !!entry.modelData.checked
                        onHoveredChanged: if (hovered) list.currentIndex = entry.index
                        onClicked: menu.select(entry.modelData)
                        readonly property bool lit: enabled && list.currentIndex === entry.index
                        background: Rectangle { radius: 6; color: button.lit ? menu.bridge.accent : "transparent" }
                        contentItem: Item {
                            K.Icon {
                                x: 8
                                anchors.verticalCenter: parent.verticalCenter
                                visible: !!entry.modelData.checked
                                source: menu.bridge.icon("check")
                                isMask: true
                                color: button.lit ? menu.bridge.onAccent : menu.bridge.accent
                                width: 14
                                height: 14
                            }
                            Text {
                                x: ["go", "choose", "newSheet"].includes(entry.modelData.action) ? 30 : 8
                                width: parent.width - x - 8
                                anchors.verticalCenter: parent.verticalCenter
                                text: entry.modelData.label
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                font.family: "Geist"
                                font.pixelSize: Math.round(12 * menu.textScale)
                                color: !button.enabled ? menu.bridge.muted : button.lit ? menu.bridge.onAccent : menu.bridge.ink
                            }
                        }
                    }
                }
            }
        }
    }
}
