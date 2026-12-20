pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.layershell 1.0 as LayerShell
import "kit" as Kit

Kit.Panel {
    id: root
    title: "X-ray"
    edge: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft
    leftGap: screen.width > 720 ? 88 : 8
    gap: 4
    width: Math.min(520 * Kit.Theme.scale, screen.width - leftGap - 12)
    height: Math.min(260 * Kit.Theme.scale + footer.implicitHeight + 24, screen.height - 96)
    escapeCloses: false
    property var rows: []
    property string app: ""
    property string message: ""
    property bool sending: false
    property int revision: 0
    readonly property var selected: rows[list.currentIndex]

    function refresh() {
        const ticket = ++revision
        Kit.Theme.call("State", ["xray"], function(data) {
            if (root.revision !== ticket) return
            if (!data.enabled) {
                root.hide()
                root.rows = []
                root.app = ""
                root.message = ""
                return
            }
            const same = data.app === root.app
            const index = list.currentIndex
            root.rows = data.rows
            root.app = data.app
            root.message = ""
            list.currentIndex = same && index >= 0 ? index : 0
            if (!same) list.positionViewAtBeginning()
            if (!root.visible) {
                root.show()
                list.forceActiveFocus()
            }
        })
    }
    Component.onCompleted: refresh()
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (area === "xray" || (root.visible && area === "front")) root.refresh()
        }
    }
    Shortcut {
        enabled: root.visible
        sequence: "Escape"
        onActivated: Kit.Theme.call("Set", ["xray", "off"], function(result) {
            if (!result.ok) root.message = result.message
        })
    }
    function copyLine() {
        if (!selected) return
        desk.copy(selected.command)
        message = "Copied"
    }
    function putLine() {
        if (!selected || sending) return
        sending = true
        Kit.Theme.call("Put", [selected.command], function(result) {
            root.sending = false
            root.message = result.message
        })
    }
    component Words: Text {
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        elide: Text.ElideRight
    }
    ListView {
        id: list
        anchors.fill: parent
        anchors.margins: 5
        anchors.bottomMargin: footer.implicitHeight + 22
        model: root.rows
        clip: true
        focus: true
        activeFocusOnTab: true
        boundsBehavior: Flickable.StopAtBounds
        keyNavigationEnabled: true
        onCurrentIndexChanged: root.message = ""
        Keys.onReturnPressed: copy.forceActiveFocus(Qt.TabFocusReason)
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: C.AbstractButton {
            id: entry
            required property var modelData
            required property int index
            readonly property bool selected: index === list.currentIndex
            width: list.width
            height: Math.max(28, Kit.Theme.body + 12)
            leftPadding: 10
            rightPadding: 10
            hoverEnabled: true
            focusPolicy: Qt.NoFocus
            Accessible.name: modelData.title + ": " + modelData.command
            onClicked: {
                list.currentIndex = index
                list.forceActiveFocus()
            }
            background: Rectangle {
                radius: 6
                color: entry.selected ? Kit.Theme.accentBase : entry.hovered ? Kit.Theme.surfaceHover : "transparent"
            }
            contentItem: RowLayout {
                spacing: 10
                Words {
                    Layout.maximumWidth: list.width * .42
                    text: entry.modelData.title
                    color: entry.selected ? Kit.Theme.accentOn : Kit.Theme.textPrimary
                }
                Words {
                    Layout.fillWidth: true
                    horizontalAlignment: Text.AlignRight
                    font.family: Kit.Theme.mono
                    font.pixelSize: Kit.Theme.label
                    // Coloured by part as in 1.2; one colour on the chosen row's accent.
                    textFormat: entry.selected ? Text.PlainText : Text.StyledText
                    text: entry.selected ? entry.modelData.command : Kit.Theme.command(entry.modelData.command)
                    elide: Text.ElideRight
                    wrapMode: Text.NoWrap
                    color: entry.selected ? Kit.Theme.accentOn : Kit.Theme.codeCommand
                }
            }
        }
    }
    ColumnLayout {
        id: footer
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 14
        spacing: 8
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Kit.Theme.lineHairline }
        Words {
            Layout.fillWidth: true
            text: root.selected?.command || ""
            font.family: Kit.Theme.mono
            font.pixelSize: Kit.Theme.label
            wrapMode: Text.Wrap
            elide: Text.ElideNone
            visible: implicitWidth > list.width * .55
        }
        Words {
            Layout.fillWidth: true
            color: Kit.Theme.textSecondary
            font.pixelSize: Kit.Theme.label
            text: root.message || root.selected?.explain || ""
            wrapMode: Text.Wrap
            elide: Text.ElideNone
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            readonly property bool readOnlyLine: root.selected?.changes === "Nothing"
            Kit.Icon {
                visible: !!root.selected
                name: parent.readOnlyLine ? "shield-check" : "warning"
                tint: parent.readOnlyLine ? Kit.Theme.stateOk : Kit.Theme.stateWarn
                edge: Kit.Theme.label + 2
            }
            Words {
                Layout.fillWidth: true
                color: parent.readOnlyLine ? Kit.Theme.stateOk : Kit.Theme.stateWarn
                text: !root.selected ? "" : parent.readOnlyLine ? "Only reads" : "Changes: " + root.selected.changes
                font.pixelSize: Kit.Theme.label
                wrapMode: Text.Wrap
                elide: Text.ElideNone
            }
            Kit.Button { id: copy; kind: "link"; text: "Copy"; onClicked: root.copyLine() }
            Kit.Button { kind: "link"; text: "Put in Terminal"; enabled: !root.sending; onClicked: root.putLine() }
        }
    }
}
