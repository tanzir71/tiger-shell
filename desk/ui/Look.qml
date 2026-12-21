pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Dialogs
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "Appearance"
    edge: LayerShell.Window.AnchorBottom
    // The native file chooser belongs to the portal, below an ordinary top-layer sheet.
    LayerShell.Window.layer: personal.visible || loadouts.choosing
        ? LayerShell.Window.LayerBottom : LayerShell.Window.LayerTop
    LayerShell.Window.margins.bottom: 78
    LayerShell.Window.margins.right: 0
    LayerShell.Window.exclusionZone: -1
    corner: 14
    fill: page === 3 ? Kit.Theme.surfaceWindow : Kit.Theme.surfaceMenu
    width: Math.min(1120, screen.width - 32)
    height: Math.min(screen.height - 130, topRow.y + topRow.height + 28 + body.contentHeight)

    property int page: 0
    property var look: ({themes: [], wallpapers: [], textSize: 100, theme: "", wallpaper: ""})
    property bool busy: false
    property int revision: 0
    property string undoId: ""
    property string message: ""
    property string failure: ""
    property string failedTitle: ""
    property string lastAction: ""
    property var lastArgs: ({})
    property int progress: -1
    readonly property bool weaving: progress >= 0
    readonly property var items: page === 0 ? look.themes : page === 1 ? wallpapers : [100, 110, 125, 150]
    readonly property var wallpapers: look.wallpapers.filter(item => item.id === look.theme)
        .concat(look.wallpapers.filter(item => item.id !== look.theme))
    readonly property string field: ["theme", "wallpaper", "textSize"][page] || ""
    readonly property real scale: Kit.Theme.scale

    function label(field, id) {
        if (field === "textSize") return "Text at " + id + "%"
        if (id === "mine") return "Your pattern"
        if (String(id).startsWith("local-")) return "Your picture"
        const list = field === "theme" ? look.themes : look.wallpapers
        return list.find(item => item.id === id)?.name || id
    }
    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["look"], function(data) {
            if (ticket !== root.revision) return
            if (data.ok === false) {
                root.failedTitle = "Could not read the desk"
                root.failure = data.message
            } else {
                root.look = data
                if (data.weaving != null) root.progress = data.weaving
                else if (!root.busy) root.progress = -1
            }
        })
    }
    function apply(action, params) {
        if (busy || weaving) return
        const old = look[action]
        lastAction = action
        lastArgs = params
        busy = true
        failure = message = undoId = ""
        expires.stop()
        if (params.id === "mine") progress = 0
        Kit.Theme.act("look", action, params, function(result) {
            root.busy = false
            root.progress = -1
            if (!result.ok) {
                root.failedTitle = action === "theme" ? root.label(action, params.id) + " did not go on" :
                    action === "putBack" ? "Could not put it back" : "Could not save this choice"
                root.failure = result.message || "Check the desktop settings."
                if (action === "theme" && !result.failed && old)
                    root.failure = root.label(action, old) + " is still on. " + root.failure
            } else if (result.putBack && root.visible) {
                root.message = root.label(action, result.value) + " is on. Was " + root.label(action, result.previous) + "."
                root.undoId = result.putBack
                expires.restart()
            }
            root.refresh()
        })
    }
    onPageChanged: {
        body.contentY = 0
        if (page === 3) loadouts.enter()
    }
    onVisibleChanged: {
        if (visible) {
            refresh()
            if (page === 3) loadouts.enter()
        } else {
            undoId = ""
            loadouts.closeSheet()
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "look" && root.visible) root.refresh()
        }
    }
    Timer { id: expires; interval: 6000; onTriggered: root.undoId = "" }
    Timer {
        interval: 240
        running: root.visible && root.weaving
        repeat: true
        onTriggered: Kit.Theme.act("look", "progress", {}, function(data) {
            if (!root.weaving) return
            if (data.weaving != null) root.progress = data.weaving
            else if (!root.busy) root.refresh()
        })
    }
    FileDialog {
        id: personal
        nameFilters: ["Pictures (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)"]
        onAccepted: root.apply("wallpaper", {file: desk.localPath(selectedFile)})
    }

    component Words: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textPrimary
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    Row {
        id: topRow
        x: 16
        y: 14
        spacing: 4
        Repeater {
            model: ["Themes", "Wallpaper", "Text size", "Loadouts"]
            delegate: Kit.Button {
                required property int index
                required property string modelData
                text: modelData
                kind: "tab"
                checked: root.page === index
                onClicked: root.page = index
            }
        }
    }
    Row {
        anchors.right: parent.right
        anchors.rightMargin: 16
        anchors.verticalCenter: topRow.verticalCenter
        spacing: 10
        Row {
            visible: root.page === 0 && root.width > topRow.width + implicitWidth + 100
            spacing: 4
            Words {
                rightPadding: 4
                height: esc.height
                text: "Next theme"
                color: Kit.Theme.textSecondary
            }
            Kit.Key { text: "Meta"; height: esc.height }
            Kit.Key { text: "Shift"; height: esc.height }
            Kit.Key { text: "T"; height: esc.height }
        }
        Kit.Key {
            id: esc
            text: "Escape"
            height: Math.max(18, Kit.Theme.caption + 7)
            visible: root.width > topRow.width + 84
            TapHandler { onTapped: root.hide() }
        }
    }
    Flickable {
        id: body
        x: 16
        y: topRow.y + topRow.height + 12
        width: parent.width - 32
        height: Math.max(1, parent.height - y - 16)
        contentWidth: width
        contentHeight: root.page === 3 ? loadouts.implicitHeight : choices.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        C.ScrollBar.vertical: Kit.ScrollBar {}
        Loadouts {
            id: loadouts
            visible: root.page === 3
            width: body.width
        }
        Column {
            id: choices
            visible: root.page !== 3
            width: body.width
            spacing: 12
            Grid {
                id: grid
                width: parent.width
                spacing: root.page === 1 ? 4 : root.page === 2 ? 10 : 13
                columns: Math.max(1, Math.min(root.page === 1 ? 8 : 4,
                    Math.floor((width + spacing) / ((root.page === 1 ? 102 : 178) * root.scale + spacing))))
                Repeater {
                    model: root.page === 3 ? [] : root.items
                    delegate: C.AbstractButton {
                        id: tile
                        required property var modelData
                        readonly property bool sizeSample: typeof modelData === "number"
                        readonly property bool themeSample: !!modelData.colours
                        readonly property var value: sizeSample ? modelData : modelData.id
                        readonly property bool current: root.look[root.field] === value
                        readonly property color base: current || visualFocus ? Kit.Theme.accentSoft :
                            hovered ? Kit.Theme.surfaceHover : sizeSample ? Kit.Theme.surfaceRaised : root.fill
                        width: (grid.width - (grid.columns - 1) * grid.spacing) / grid.columns
                        height: sizeSample ? Math.max(104, sample.implicitHeight + 51) :
                            (themeSample ? 156 : 112) + Kit.Theme.label - 12
                        text: sizeSample ? value + "%" : modelData.name || ""
                        Accessible.checked: current
                        onClicked: root.apply(root.field, {id: value})
                        Keys.onReturnPressed: click()
                        onActiveFocusChanged: if (activeFocus) {
                            if (y < body.contentY) body.contentY = y
                            if (y + height > body.contentY + body.height) body.contentY = y + height - body.height
                        }
                        background: Rectangle { radius: 10; color: tile.base }
                        contentItem: Item {
                            Image {
                                id: picture
                                visible: !tile.sizeSample
                                x: 6
                                y: 6
                                width: parent.width - 12
                                height: tile.themeSample ? 120 : 76
                                source: tile.sizeSample ? "" : tile.modelData.image || ""
                                sourceSize.width: 440
                                fillMode: Image.PreserveAspectCrop
                                asynchronous: true
                                Rectangle {
                                    anchors.fill: parent
                                    anchors.margins: -5
                                    radius: 12
                                    color: "transparent"
                                    border.width: 5
                                    border.color: tile.base
                                }
                                Rectangle {
                                    visible: tile.themeSample
                                    x: 10
                                    y: parent.height - 28
                                    width: 41
                                    height: 18
                                    radius: 6
                                    color: tile.value === "padma" ? "white" : "#b8060a0e"
                                    Row {
                                        anchors.centerIn: parent
                                        spacing: 4
                                        Repeater {
                                            model: tile.themeSample ? ["accentBase", "codeFlag", "stateWarn"] : []
                                            delegate: Rectangle {
                                                required property string modelData
                                                width: 7
                                                height: 7
                                                radius: 4
                                                color: tile.modelData.colours?.[modelData] || "transparent"
                                            }
                                        }
                                    }
                                }
                            }
                            Words {
                                id: sample
                                visible: tile.sizeSample
                                x: 16
                                y: 12
                                width: parent.width - 32
                                text: "Which devices are on my network?"
                                font.pixelSize: tile.sizeSample ? Math.round(13 * Number(tile.value) / 100) : 13
                                wrapMode: Text.WordWrap
                                elide: Text.ElideNone
                            }
                            Words {
                                x: tile.sizeSample ? 16 : 10
                                y: parent.height - height - (tile.sizeSample ? 14 : 7)
                                height: Kit.Theme.label + 4
                                width: parent.width - x - 28
                                color: tile.sizeSample ? Kit.Theme.textSecondary : Kit.Theme.textPrimary
                                text: tile.text
                            }
                            Kit.Icon {
                                name: "check"
                                tint: Kit.Theme.accentBase
                                edge: 14
                                visible: tile.current
                                x: parent.width - (tile.sizeSample ? 30 : 24)
                                y: parent.height - (tile.sizeSample ? 29 : 22)
                            }
                        }
                    }
                }
            }
            Flow {
                id: cards
                visible: root.page === 1
                width: parent.width
                spacing: 10
                readonly property bool stacked: width < 750 * root.scale
                readonly property real first: stacked ? width : Math.round((width - spacing) * .547)
                LookAction {
                    width: cards.first
                    heading: root.weaving ? "Weaving…" : root.look.wallpaper === "mine" ? "Yours is on" : "Weave one for this stick"
                    detail: root.weaving ? "About 20 seconds. You can close this." : root.look.wallpaper === "mine"
                        ? "Pattern " + root.look.pattern + ". No other stick has it." : "A picture no other stick has, in this theme’s colours."
                    glyph: root.look.wallpaper === "mine" && !root.weaving ? "check" : "usb"
                    action: root.look.wallpaper === "mine" ? "Weave again" : "Weave"
                    progress: root.progress
                    onChosen: root.apply("wallpaper", root.look.wallpaper === "mine" ? {id: "mine", again: true} : {id: "mine"})
                }
                LookAction {
                    width: cards.stacked ? cards.width : cards.width - cards.first - cards.spacing
                    glyph: "image"
                    heading: "Use your own"
                    detail: "A picture from this computer."
                    action: "Choose…"
                    onChosen: if (!root.busy) personal.open()
                }
            }
            LookAction {
                visible: !!root.failure
                width: parent.width
                glyph: "warning"
                heading: root.failedTitle
                detail: root.failure
                action: "Try again"
                onChosen: {
                    root.failure = ""
                    if (root.lastAction) root.apply(root.lastAction, root.lastArgs)
                    else root.refresh()
                }
            }
            Kit.RowQuestion {
                width: parent.width
                visible: !!root.undoId
                words: root.message
                glyph: "check"
                reversible: true
                action: "Put it back"
                onAccepted: root.apply("putBack", {id: root.undoId})
            }
        }
    }
}
