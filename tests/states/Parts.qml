pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C
import "../../desk/ui/kit" as Kit

// The shared parts of sheet R19, laid out as its pictures, built from desk/ui/kit. tests/states/R19.json
// opens one page at a time. Pressed, Off and Busy are set from here. Hover and focus can only be set from
// inside a part: one with a "preview" property ("hover" or "focus") shows it, any other looks as at rest.
Window {
    id: root
    property string page: "controls"
    readonly property var columns: ["Rest", "Hover", "Pressed", "Focus", "Off", "Busy"]
    readonly property var left: [120, 205.5, 290.5, 376, 461.5, 546.5]
    // The rows of small parts (icon, tick, slider) are on a wider grid in the picture.
    readonly property var wide: [120, 212, 304, 396, 488, 580]
    title: "Parts"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    width: 644
    height: ({controls: 456, fields: 309, rows: 298, empty: 326, tips: 80, scroll: 112, down: 83, keys: 54})[page] || 456
    function look(item, column) {
        if ("preview" in item && (column === "Hover" || column === "Focus")) item.preview = column.toLowerCase()
    }
    Rectangle {
        anchors.fill: parent
        radius: 12
        color: Kit.Theme.surfaceWindow
    }
    component Caption: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.caption
        color: Kit.Theme.textTertiary
        textFormat: Text.PlainText
    }
    component Label: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
    }

    Item {
        anchors.fill: parent
        visible: root.page === "controls"
        Repeater {
            model: root.columns
            Caption { required property string modelData; required property int index; x: root.left[index]; y: 23; text: modelData }
        }
        Repeater {
            model: ["Main button", "Button", "Stop", "Link", "Icon", "Tab", "Switch", "Tick", "Slider"]
            Item {
                id: line
                required property string modelData
                required property int index
                y: 50 + index * 44
                width: root.width
                height: 28
                Label { x: 20; anchors.verticalCenter: parent.verticalCenter; text: line.modelData }
                Repeater {
                    model: root.columns
                    Loader {
                        id: cell
                        required property string modelData
                        required property int index
                        readonly property string column: modelData
                        x: (["Icon", "Tick", "Slider"].includes(line.modelData) ? root.wide : root.left)[index]
                        anchors.verticalCenter: parent.verticalCenter
                        sourceComponent: ({"Main button": button, "Button": button, "Stop": button, "Link": button,
                                           "Icon": button, "Tab": button, "Switch": toggle, "Tick": tick, "Slider": slider})[line.modelData] || null
                        readonly property string row: line.modelData
                        onLoaded: root.look(item, column)
                    }
                }
            }
        }
        Component {
            id: button
            Kit.Button {
                readonly property string column: parent ? parent.column : ""
                readonly property string row: parent ? parent.row : ""
                readonly property bool busy: column === "Busy"
                kind: ({"Main button": "primary", "Stop": "stop", "Link": "link", "Tab": "tab", "Icon": "icon"})[row] || "quiet"
                glyph: row === "Icon" ? "magnifying-glass" : ""
                visible: !(busy && (row === "Link" || row === "Icon"))
                text: row === "Icon" ? "" : row === "Link" ? "Change" : row === "Tab" ? (busy ? "Chosen" : "Photos") :
                      row === "Stop" ? (busy ? "Deleting…" : "Delete") :
                      row === "Button" ? (busy ? "Copying…" : "Copy") : (busy ? "Saving…" : "Save")
                checked: row === "Tab" && busy
                enabled: column !== "Off" && !(busy && row !== "Tab")
                down: column === "Pressed"
            }
        }
        Component {
            id: toggle
            Kit.Switch {
                readonly property string column: parent ? parent.column : ""
                checked: ["Hover", "Pressed", "Busy"].includes(column)
                enabled: column !== "Off"
                down: column === "Pressed"
                working: column === "Busy"
                waiting: column === "Busy"
            }
        }
        Component {
            id: tick
            Kit.Tick {
                readonly property string column: parent ? parent.column : ""
                visible: column !== "Busy"
                checkState: column === "Pressed" ? Qt.PartiallyChecked :
                            ["Hover", "Focus"].includes(column) ? Qt.Checked : Qt.Unchecked
                enabled: column !== "Off"
            }
        }
        Component {
            id: slider
            Kit.Slider {
                readonly property string column: parent ? parent.column : ""
                visible: column !== "Busy"
                implicitWidth: 76
                value: 60
                enabled: column !== "Off"
                preview: column === "Pressed" ? "pressed" : ""
            }
        }
    }

    Item {
        anchors.fill: parent
        visible: root.page === "fields"
        Repeater {
            model: [
                {caption: "Rest", hint: "Name this device", text: ""},
                {caption: "Typing", hint: "Name this device", text: "Pi in the cup", focus: true},
                {caption: "Filled", hint: "Name this device", text: "Pi in the cupboard"},
                {caption: "Chosen by keyboard: text is selected", hint: "Name this device", text: "Pi in the cupboard", select: true},
                {caption: "Needs fixing: amber line under it, no red border", hint: "Name this device", text: "Pi/cupboard", wrong: "Names can’t have a slash."},
                {caption: "Off", hint: "Name this device", text: "", off: true},
                {caption: "Search, with a way to clear", hint: "Search", text: "firmware"},
                {caption: "Bangla, in Noto Sans Bengali", hint: "", text: "রান্নাঘরের ফোন"}
            ]
            Item {
                id: slot
                required property var modelData
                required property int index
                x: index % 2 ? 332 : 20
                y: 18 + Math.floor(index / 2) * 67 + (index >= 6 ? 21 : 0)
                width: 292
                height: 60
                Caption { text: slot.modelData.caption }
                Kit.Field {
                    id: field
                    y: 19
                    width: parent.width
                    placeholderText: slot.modelData.hint
                    text: slot.modelData.text
                    enabled: !slot.modelData.off
                    persistentSelection: !!slot.modelData.select
                    search: slot.modelData.caption.startsWith("Search")
                    Component.onCompleted: {
                        if (slot.modelData.select) selectAll()
                        if (slot.modelData.focus) Qt.callLater(() => { field.forceActiveFocus(); field.cursorPosition = field.length })
                    }
                }
                Text {
                    visible: !!slot.modelData.wrong
                    y: field.y + field.height + 5
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.label
                    color: Kit.Theme.stateWarn
                    text: slot.modelData.wrong || ""
                }
            }
        }
    }

    Column {
        x: 20
        y: 18
        width: root.width - 40
        spacing: 2
        visible: root.page === "rows"
        Repeater {
            model: [
                {title: "Rest", detail: "router-update.bin"},
                {title: "Hover", detail: "surface.hover", look: "Hover", action: "Open"},
                {title: "Chosen", detail: "accent.soft, accent icon", chosen: true, hint: "Enter"},
                {title: "Focus", detail: "Chosen, with a 3 px mark at the left", look: "Focus", chosen: true},
                {title: "Off", detail: "Reason goes here, not in a tip", off: true},
                {title: "Waiting", detail: "Nothing spins", status: "Copying, 61%"}
            ]
            Kit.Row {
                required property var modelData
                width: parent.width
                text: modelData.title
                detail: modelData.detail
                glyph: "file-text"
                hint: modelData.hint || ""
                status: modelData.status || ""
                offer: modelData.action || ""
                selected: !!modelData.chosen
                enabled: !modelData.off
                Component.onCompleted: root.look(this, modelData.look || "")
            }
        }
    }

    Item {
        anchors.fill: parent
        visible: root.page === "empty"
        Repeater {
            model: [
                {glyph: "tray", title: "Nothing here yet", text: "One line on how it fills up.", action: "One way to start"},
                {glyph: "magnifying-glass", title: "Nothing matches \u201czebra\u201d", text: "The nearest word, or another place.", action: "Look there"},
                {glyph: "info", title: "It needs something first", text: "Say what, and do it from here.", action: "Do it", primary: true},
                {failed: true, title: "It did not work", text: "What happened. What is still fine.", action: "Try again"}
            ]
            Kit.Empty {
                required property var modelData
                required property int index
                x: (index % 2 ? 332 : 20) + (292 - width) / 2
                y: index < 2 ? 34 : 184
                glyph: modelData.glyph || (modelData.failed ? "warning" : "tray")
                failed: !!modelData.failed
                primary: !!modelData.primary || !!modelData.failed
                title: modelData.title
                text: modelData.text
                action: modelData.action
            }
        }
    }

    Item {
        id: tips
        anchors.fill: parent
        visible: root.page === "tips"
        Kit.Tip { parent: tips; x: 20; y: 18; delay: 0; closePolicy: C.Popup.NoAutoClose; visible: root.page === "tips"; text: "Wireshark" }
        Kit.Tip { parent: tips; x: 103.5; y: 18; delay: 0; closePolicy: C.Popup.NoAutoClose; visible: root.page === "tips"; text: "Clipboard"; keys: ["Meta", "V"] }
        Kit.Tip { parent: tips; x: 264.5; y: 18; delay: 0; closePolicy: C.Popup.NoAutoClose; visible: root.page === "tips"; text: "Two lines at most, 220 wide. For a name, not for help." }
    }

    Rectangle {
        x: 14
        y: 14
        width: root.width - 28
        height: 84
        radius: 8
        color: Kit.Theme.surfaceRaised
        visible: root.page === "scroll"
        Flickable {
            id: scrolled
            anchors.fill: parent
            clip: true
            contentHeight: 178
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar { shown: true }
            Column {
                x: 14
                y: 10
                spacing: 16
                Label { text: "A row is cut at the foot on purpose, so you can see there is more." }
                Label { text: "Never cut a row exactly between two rows." }
            }
        }
    }

    Kit.Down {
        x: 14
        y: 14
        width: root.width - 28
        visible: root.page === "down"
    }

    Row {
        x: 20
        anchors.verticalCenter: parent.verticalCenter
        spacing: 18
        visible: root.page === "keys"
        Repeater {
            // As KDE writes them: the caps say Super and Enter.
            model: [["Meta", "Space"], ["Meta", "Shift", "T"], ["Ctrl", "Alt", "Up"], ["Print"], ["Return"], ["Esc"]]
            Row {
                id: group
                required property var modelData
                spacing: 4
                Repeater {
                    model: group.modelData
                    Kit.Key { required property string modelData; text: modelData }
                }
            }
        }
    }
}
