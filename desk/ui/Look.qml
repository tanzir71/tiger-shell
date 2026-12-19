pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Effects
import QtQuick.Controls.Basic as Controls
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Appearance"
    width: Math.min(840, screen.desktopAvailableWidth - 32)
    height: Math.min(530 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(540, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(410, screen.desktopAvailableHeight - 48)
    property var look: ({themes: [], wallpapers: [], textSize: 100, theme: "", wallpaper: ""})
    property string message: ""
    property bool failed: false
    property bool busy: false
    property int revision: 0
    property bool loadouts: false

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
        busy = true
        failed = false
        message = value === "mine" ? "Weaving the picture…" : "Saving…"
        Kit.Theme.act("look", action, {id: value}, function(result) {
            root.failed = !result.ok
            root.message = result.message
            root.busy = false
        })
    }
    onVisibleChanged: if (visible) refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "look" && root.visible) root.refresh()
        }
    }

    component Heading: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.section
        font.weight: Font.DemiBold
        color: Kit.Theme.textPrimary
    }
    component Picture: Controls.AbstractButton {
        id: tile
        required property var modelData
        required property string actionName
        required property int index
        readonly property bool isTheme: actionName === "theme"
        readonly property bool current: root.look[actionName] === modelData.id
        text: modelData.name
        focusPolicy: Qt.StrongFocus
        hoverEnabled: true
        Accessible.name: text + (current ? ", selected" : "")
        implicitHeight: preview.height + Kit.Theme.label + 24
        onClicked: root.choose(actionName, modelData.id)
        Keys.onReturnPressed: click()
        onActiveFocusChanged: {
            if (!activeFocus) return
            const y = mapToItem(stack, 0, 0).y
            if (y < scroll.contentY) scroll.contentY = y
            if (y + height > scroll.contentY + scroll.height) scroll.contentY = y + height - scroll.height
        }
        background: Rectangle {
            radius: 12
            color: tile.current || tile.visualFocus ? Kit.Theme.accentSoft :
                   tile.hovered ? Kit.Theme.surfaceHover : "transparent"
        }
        Rectangle {
            id: preview
            x: 6
            y: 6
            width: parent.width - 12
            height: tile.isTheme ? 96 : 62
            color: Kit.Theme.surfaceRaised
            radius: 8
            Image {
                anchors.fill: parent
                source: tile.modelData.image
                sourceSize.width: 480
                asynchronous: true
                fillMode: Image.PreserveAspectCrop
                retainWhileLoading: true
                // The software renderer has no shaders. Show the picture with square corners there.
                layer.enabled: GraphicsInfo.api !== GraphicsInfo.Software
                layer.effect: MultiEffect {
                    maskEnabled: true
                    maskSource: cutout
                }
            }
            Rectangle {
                id: cutout
                anchors.fill: parent
                radius: preview.radius
                visible: false
                layer.enabled: true
            }
            Row {
                x: 8
                y: parent.height - 20
                spacing: 4
                visible: tile.isTheme
                Repeater {
                    model: tile.isTheme ? ["accentBase", "codeFlag", "codeValue"] : []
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
        Text {
            x: 8
            y: preview.y + preview.height + 5
            width: parent.width - 32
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
            anchors.bottom: parent.bottom
            anchors.margins: 6
            name: "check"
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
        spacing: 6
        Kit.Button {
            text: "Themes"
            checked: !root.loadouts
            enabled: !portable.busy
            onClicked: root.loadouts = false
        }
        Kit.Button {
            text: "Loadouts"
            checked: root.loadouts
            enabled: !root.busy
            onClicked: root.loadouts = true
        }
    }
    Loadouts {
        id: portable
        anchors.fill: parent
        anchors.margins: 22
        anchors.topMargin: pages.y + pages.height + 16
        visible: root.loadouts && root.visible
    }
    Flickable {
        id: scroll
        visible: !root.loadouts
        anchors.fill: parent
        anchors.margins: 22
        anchors.topMargin: pages.y + pages.height + 12
        anchors.bottomMargin: 46
        clip: true
        contentWidth: width
        contentHeight: stack.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        Controls.ScrollBar.vertical: Controls.ScrollBar {}
        Column {
            id: stack
            width: parent.width - 10
            spacing: 10
            Grid {
                id: themes
                width: parent.width
                columns: width < 580 ? 2 : 4
                spacing: 8
                Repeater {
                    model: root.look.themes
                    delegate: Picture {
                        actionName: "theme"
                        width: (themes.width + themes.spacing) / themes.columns - themes.spacing
                    }
                }
            }
            Heading { text: "Wallpaper" }
            Kit.Tile {
                width: parent.width
                text: "From this stick"
                glyph: "usb-fill"
                detail: "Weave a picture in the current theme’s colours."
                selected: root.look.wallpaper === "mine"
                onClicked: root.choose("wallpaper", "mine")
            }
            Grid {
                id: pictures
                width: parent.width
                columns: width < 720 || Kit.Theme.scale > 1.1 ? 4 : 8
                spacing: 4
                Repeater {
                    model: root.look.wallpapers
                    delegate: Picture {
                        actionName: "wallpaper"
                        width: (pictures.width + pictures.spacing) / pictures.columns - pictures.spacing
                    }
                }
            }
            Flow {
                width: parent.width
                spacing: 8
                Heading { text: "Text size"; height: 32; verticalAlignment: Text.AlignVCenter; rightPadding: 8 }
                Repeater {
                    model: [100, 110, 125, 150]
                    delegate: Kit.Button {
                        required property int modelData
                        text: modelData + "%"
                        kind: root.look.textSize === modelData ? "primary" : "quiet"
                        onClicked: root.choose("textSize", modelData)
                        onActiveFocusChanged: if (activeFocus) scroll.contentY = Math.max(0, scroll.contentHeight - scroll.height)
                    }
                }
            }
        }
    }
    Text {
        visible: !root.loadouts
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 16
        text: root.message
        textFormat: Text.PlainText
        color: root.failed ? Kit.Theme.stateStop : Kit.Theme.textSecondary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        wrapMode: Text.Wrap
    }
}
