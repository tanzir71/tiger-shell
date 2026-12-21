pragma ComponentBehavior: Bound
import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: sheetData.title ? (sheetData.title === sheetData.today && rows[0]?.kind === "heading"
            ? rows[0].text : sheetData.title) + " · " + sheetData.workspace : "Notes"
    width: Math.min(860, screen.desktopAvailableWidth - 48)
    height: Math.min(560, screen.desktopAvailableHeight - 48)
    minimumWidth: 330
    minimumHeight: 220
    property var sheetData: ({})
    property string viewing: ""
    property int revision: 0
    property string filter: ""
    property string errorText: ""
    readonly property bool compact: width < Kit.Theme.grow(600)
    readonly property var rows: sheetData.rows || []
    function present() {
        if (visible) read("")
        else show()
        raise()
        requestActivate()
    }
    function read(sheet) {
        const version = ++revision
        viewing = sheet
        filter = errorText = ""
        Kit.Theme.act("notes", "read", {sheet}, reply => {
            if (version !== root.revision || !root.visible) return
            root.sheetData = reply.ok ? reply : {}
            root.errorText = reply.ok ? "" : reply.message
            page.contentY = 0
        })
    }
    onVisibleChanged: {
        if (visible) read("")
        else { ++revision; sheetData = {}; viewing = "" }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (!root.visible) return
            if (area === "workspaces") root.read("")
            else if (area === "notes") root.read(root.viewing)
        }
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
    }
    component Caption: Words {
        color: Kit.Theme.textSecondary
        font.pixelSize: Kit.Theme.label
    }
    RowLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            visible: !root.compact
            Layout.preferredWidth: Kit.Theme.grow(200)
            Layout.fillHeight: true
            color: Kit.Theme.surfaceSidebar
            Flickable {
                anchors.fill: parent
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                contentWidth: width
                contentHeight: side.implicitHeight + 40
                C.ScrollBar.vertical: Kit.ScrollBar {}
                ColumnLayout {
                    id: side
                    x: 8; y: 18
                    width: parent.width - 16
                    spacing: 2
                    Caption { text: "Notes"; Layout.leftMargin: 10; Layout.bottomMargin: 5 }
                    Repeater {
                        model: root.sheetData.sheets || []
                        Kit.Row {
                            required property string modelData
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            text: modelData === root.sheetData.today ? "Today" : modelData
                            glyph: modelData === root.sheetData.today ? "notebook" : "file-text"
                            selected: !root.filter && modelData === root.sheetData.title
                            onClicked: root.read(modelData)
                        }
                    }
                    Caption { text: "Kept"; Layout.leftMargin: 10; Layout.topMargin: 16; Layout.bottomMargin: 5 }
                    Repeater {
                        model: ["Pictures", "Long results"]
                        Kit.Row {
                            required property string modelData
                            Layout.fillWidth: true
                            Layout.minimumWidth: 0
                            text: modelData
                            glyph: text === "Pictures" ? "image" : "file-text"
                            selected: root.filter === text
                            hint: root.rows.filter(r => text === "Pictures" ? r.kind === "image" : !!r.link).length.toString()
                            onClicked: root.filter = selected ? "" : text
                        }
                    }
                }
            }
        }
        Flickable {
            id: page
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumWidth: 0
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            contentWidth: width
            contentHeight: stack.implicitHeight + 50
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: stack
                x: root.compact ? 16 : 32
                width: page.width - x * 2
                y: root.compact ? 20 : 26
                spacing: 14
                Words { visible: !!root.errorText; text: root.errorText; color: Kit.Theme.stateWarn }
                Words { visible: !root.rows.length && !root.errorText; text: "Press Super N to keep a result in this sheet." }
                Repeater {
                    model: root.rows.filter(r => !root.filter || (root.filter === "Pictures" ? r.kind === "image" : !!r.link))
                    ColumnLayout {
                        id: item
                        required property var modelData
                        readonly property var row: modelData
                        Layout.fillWidth: true
                        Layout.minimumWidth: 0
                        spacing: 0
                        Words {
                            visible: ["text", "heading"].includes(item.row.kind)
                            text: item.row.text
                            font.weight: item.row.kind === "heading" ? Font.DemiBold : Font.Normal
                            font.pixelSize: item.row.kind === "heading" ? Kit.Theme.title : Kit.Theme.body
                        }
                        RowLayout {
                            visible: item.row.kind === "voice" || item.row.kind === "image"
                            spacing: 12
                            Kit.Icon { visible: item.row.kind === "voice"; name: "microphone"; tint: Kit.Theme.textSecondary }
                            Image {
                                visible: item.row.kind === "image"
                                source: visible ? item.row.url || "" : ""
                                Layout.preferredWidth: Math.min(240, stack.width / 2)
                                Layout.preferredHeight: 112
                                sourceSize: Qt.size(480, 224)
                                fillMode: Image.PreserveAspectFit
                                horizontalAlignment: Image.AlignLeft
                                asynchronous: true
                                cache: false
                            }
                            Words { text: item.row.kind === "voice" ? "“" + item.row.text + "”" : item.row.text }
                            Caption { Layout.fillWidth: false; text: item.row.time || "" }
                        }
                        Kit.Button {
                            visible: item.row.kind === "file"
                            kind: "link"; text: item.row.text
                            onClicked: Qt.openUrlExternally(item.row.url)
                        }
                        Rectangle {
                            visible: item.row.kind === "code"
                            Layout.fillWidth: true
                            implicitHeight: block.implicitHeight + 12
                            radius: 8
                            color: Kit.Theme.surfaceRaised
                            ColumnLayout {
                                id: block
                                width: parent.width
                                spacing: 6
                                Rectangle {
                                    Layout.fillWidth: true
                                    color: Kit.Theme.surfaceTerminal
                                    radius: 9
                                    implicitHeight: header.implicitHeight + 20
                                    RowLayout {
                                        id: header
                                        anchors.centerIn: parent
                                        width: parent.width - 24
                                        Words {
                                            text: item.row.command || "Selection"
                                            font.family: Kit.Theme.mono
                                            font.pixelSize: Kit.Theme.label
                                            color: Kit.Theme.codeCommand
                                        }
                                        Caption { Layout.fillWidth: false; font.pixelSize: Kit.Theme.caption; text: item.row.time || "" }
                                    }
                                }
                                Caption {
                                    Layout.leftMargin: 12; Layout.rightMargin: 12
                                    font.family: Kit.Theme.mono
                                    lineHeight: 1.12
                                    text: item.row.text
                                }
                                Kit.Button {
                                    visible: !!item.row.link
                                    Layout.leftMargin: 6
                                    Layout.preferredHeight: Kit.Theme.grow(15)
                                    kind: "link"; text: item.row.label || ""
                                    onClicked: Qt.openUrlExternally(item.row.link)
                                }
                                RowLayout {
                                    visible: !!item.row.result
                                    Layout.leftMargin: 12
                                    Kit.Icon { name: item.row.result?.startsWith("Exit") ? "warning" : "check"; tint: result.color }
                                    Caption {
                                        id: result
                                        font.pixelSize: Kit.Theme.caption
                                        color: item.row.result?.startsWith("Exit") ? Kit.Theme.stateWarn : Kit.Theme.stateOk
                                        text: item.row.result || ""
                                    }
                                }
                            }
                        }
                    }
                }
                Kit.Button {
                    visible: !root.compact || root.viewing !== "" || !!root.errorText
                    text: "Open it in Slate"
                    onClicked: Kit.Theme.act("notes", "open", {sheet: root.viewing}, reply => {
                        if (!reply.ok) root.errorText = reply.message
                    })
                }
            }
        }
    }
}
