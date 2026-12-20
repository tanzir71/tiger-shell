pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as Controls
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Appearance"
    // A sheet as 5.1: one row of themes, one of pictures, two cards. It grows with its content.
    width: Math.min(1120 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(stack.implicitHeight + pages.height + 18 * 3 + 14, screen.desktopAvailableHeight - 48)
    color: Kit.Theme.surfaceSidebar
    minimumWidth: Math.min(540, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(410, screen.desktopAvailableHeight - 48)
    property var look: ({themes: [], wallpapers: [], textSize: 100, theme: "", wallpaper: ""})
    property string message: ""
    property bool failed: false
    property bool busy: false
    property int revision: 0
    property bool loadouts: false
    property string undoId: ""
    Timer {
        id: expires
        interval: 6000
        onTriggered: root.undoId = ""
    }
    function describe(action, value) {
        if (action === "textSize") return "Text at " + value + "%"
        const list = action === "theme" ? look.themes : look.wallpapers
        return list.find(item => item.id === value)?.name || value
    }

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["look"], function(result) {
            if (ticket !== root.revision) return
            if (result.ok === false) {
                root.message = result.message
                root.failed = true
            } else {
                root.look = result
            }
        })
    }
    function choose(action, value) {
        if (busy) return
        undoId = ""
        expires.stop()
        busy = true
        failed = false
        message = value === "mine" ? "Weaving the picture…" : "Saving…"
        Kit.Theme.act("look", action, {id: value}, function(result) {
            root.failed = !result.ok
            root.message = result.message
            root.busy = false
            if (result.ok && result.putBack && root.visible) {
                root.message = root.describe(action, value) + " is on. Was " + root.describe(action, result.previous) + "."
                root.undoId = result.putBack
                expires.restart()
                Qt.callLater(() => scroll.contentY = Math.max(0, scroll.contentHeight - scroll.height))
            }
        })
    }
    onVisibleChanged: {
        if (visible) refresh()
        else undoId = ""
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "look" && root.visible) root.refresh()
        }
    }

    component Picture: Controls.AbstractButton {
        id: tile
        required property var modelData
        required property string actionName
        required property int index
        readonly property bool isTheme: actionName === "theme"
        readonly property bool current: root.look[actionName] === modelData.id
        // Opaque, so the ring that rounds the picture matches what is behind it.
        readonly property color fill: current || visualFocus ? Kit.Theme.accentSoft :
                                      hovered ? Kit.Theme.surfaceHover : Kit.Theme.surfaceSidebar
        text: modelData.name
        focusPolicy: Qt.StrongFocus
        hoverEnabled: true
        Accessible.name: text + (current ? ", selected" : "")
        width: Math.round(132 * Kit.Theme.scale)
        implicitHeight: preview.height + Kit.Theme.label + 26
        onClicked: root.choose(actionName, modelData.id)
        Keys.onReturnPressed: click()
        onActiveFocusChanged: {
            if (!activeFocus) return
            const y = mapToItem(stack, 0, 0).y
            if (y < scroll.contentY) scroll.contentY = y
            if (y + height > scroll.contentY + scroll.height) scroll.contentY = y + height - scroll.height
        }
        background: Rectangle { radius: 12; color: tile.fill }
        Rectangle {
            id: preview
            x: 6
            y: 6
            width: parent.width - 12
            height: 96
            color: Kit.Theme.surfaceRaised
            Image {
                anchors.fill: parent
                source: tile.modelData.image
                sourceSize.width: 360
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
                retainWhileLoading: true
            }
            // Rounds the picture at 8 without shaders, which the software renderer lacks.
            Rectangle {
                anchors.fill: parent
                anchors.margins: -6
                radius: 14
                color: "transparent"
                border.width: 6
                border.color: tile.fill
            }
            Rectangle {
                visible: tile.isTheme
                x: 8
                y: parent.height - height - 8
                width: 48
                height: 20
                radius: 10
                color: tile.isTheme ? tile.modelData.colours.surfaceWindow : "transparent"
                Row {
                    x: 6
                    y: 5
                    spacing: 3
                    Repeater {
                        model: tile.isTheme ? ["accentBase", "codeFlag", "stateWarn"] : []
                        delegate: Rectangle {
                            required property string modelData
                            width: 10
                            height: 10
                            radius: 5
                            color: tile.modelData.colours[modelData]
                        }
                    }
                }
            }
        }
        Text {
            id: name
            x: 10
            y: preview.y + preview.height + 9
            width: parent.width - 36
            text: tile.text
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: Kit.Theme.textPrimary
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.label
        }
        Kit.Icon {
            visible: tile.current
            anchors.right: parent.right
            anchors.rightMargin: 10
            anchors.verticalCenter: name.verticalCenter
            name: "check"
            edge: 12
            tint: Kit.Theme.accentBase
        }
        Rectangle {
            anchors.bottom: parent.bottom
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width - 18
            height: 2
            color: Kit.Theme.accentBase
            visible: tile.visualFocus
        }
    }

    Row {
        id: pages
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: 18
        spacing: 4
        Kit.Button {
            text: "Themes"
            kind: "tab"
            checked: !root.loadouts
            enabled: !portable.busy
            onClicked: root.loadouts = false
        }
        Kit.Button {
            text: "Loadouts"
            kind: "tab"
            checked: root.loadouts
            enabled: !root.busy
            onClicked: root.loadouts = true
        }
    }
    Loadouts {
        id: portable
        anchors.fill: parent
        anchors.margins: 18
        anchors.topMargin: pages.y + pages.height + 14
        visible: root.loadouts && root.visible
    }
    Flickable {
        id: scroll
        visible: !root.loadouts
        anchors.fill: parent
        anchors.margins: 18
        anchors.topMargin: pages.y + pages.height + 14
        clip: true
        contentWidth: width
        contentHeight: stack.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        Controls.ScrollBar.vertical: Kit.ScrollBar {}
        Column {
            id: stack
            width: parent.width
            spacing: 8
            Flow {
                width: parent.width
                spacing: 4
                Repeater {
                    model: root.look.themes
                    delegate: Picture { actionName: "theme" }
                }
            }
            Flow {
                width: parent.width
                spacing: 4
                Repeater {
                    model: root.look.wallpapers
                    delegate: Picture { actionName: "wallpaper" }
                }
            }
            Flow {
                id: cards
                width: parent.width
                spacing: 8
                readonly property real half: width < 700 ? width : (width - spacing) / 2
                Kit.Tile {
                    width: cards.half
                    height: Math.max(60, implicitHeight)
                    text: "From this stick"
                    glyph: "usb-fill"
                    detail: "Weave a picture in the current theme’s colours."
                    selected: root.look.wallpaper === "mine"
                    onClicked: root.choose("wallpaper", "mine")
                }
                Rectangle {
                    width: cards.half
                    height: Math.max(60, sizes.implicitHeight + 20)
                    radius: 10
                    color: Kit.Theme.surfaceRaised
                    RowLayout {
                        id: sizes
                        anchors.fill: parent
                        anchors.leftMargin: 14
                        anchors.rightMargin: 14
                        spacing: 4
                        Text {
                            Layout.fillWidth: true
                            text: "Text size"
                            color: Kit.Theme.textPrimary
                            font.family: Kit.Theme.family
                            font.pixelSize: Kit.Theme.label
                        }
                        Repeater {
                            model: [100, 110, 125, 150]
                            delegate: Kit.Button {
                                required property int modelData
                                text: modelData + "%"
                                kind: "tab"
                                checked: root.look.textSize === modelData
                                onClicked: root.choose("textSize", modelData)
                                onActiveFocusChanged: if (activeFocus) scroll.contentY = Math.max(0, scroll.contentHeight - scroll.height)
                            }
                        }
                    }
                }
            }
            Kit.RowQuestion {
                visible: !!root.undoId
                width: Math.min(parent.width, implicitWidth)
                reversible: true
                words: root.message
                glyph: "check"
                action: "Put back"
                onAccepted: root.choose("putBack", root.undoId)
            }
            Text {
                width: parent.width
                visible: !root.undoId && !!text
                text: root.message
                textFormat: Text.PlainText
                color: root.failed ? Kit.Theme.stateStop : Kit.Theme.textSecondary
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.label
                wrapMode: Text.Wrap
            }
        }
    }
}
