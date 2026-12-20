pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Kit.Window {
    id: root
    title: "Arrivals"
    width: Math.min(890 * Kit.Theme.scale, screen.desktopAvailableWidth - 32)
    height: Math.min(600 * Kit.Theme.scale, screen.desktopAvailableHeight - 48)
    minimumWidth: Math.min(590, screen.desktopAvailableWidth - 32)
    minimumHeight: Math.min(400, screen.desktopAvailableHeight - 48)
    property var dataSet: ({items: [], rules: [], kinds: []})
    property string selected: ""
    property string confirming: ""
    property string note: ""
    property bool busy: false
    property bool failed: false
    property bool editing: false
    property bool locating: false
    property int revision: 0
    function refresh() {
        const version = ++revision
        Kit.Theme.call("State", ["arrivals"], function(result) {
            if (version !== root.revision) return
            if (result.ok === false) {
                root.note = result.message
                root.failed = true
                return
            }
            root.dataSet = result
            const index = result.items.findIndex(r => r.id === root.selected)
            if (index < 0) root.selected = result.items.length ? result.items[0].id : ""
            if (root.locating) {
                root.locating = false
                Qt.callLater(function() { entries.positionViewAtIndex(Math.max(0, index), ListView.Beginning) })
            }
        })
    }
    function reveal(key) {
        selected = key
        locating = true
        editing = false
        confirming = ""
        show()
        raise()
        requestActivate()
        refresh()
    }
    function change(action, args) {
        if (busy) return
        busy = true
        failed = false
        confirming = ""
        note = action === "check" ? "Checking the file…" : "Working…"
        Kit.Theme.act("arrivals", action, args, function(result) {
            root.busy = false
            root.failed = !result.ok
            root.note = result.message
            root.refresh()
        })
    }
    function size(bytes) {
        if (bytes < 1024) return bytes + " B"
        if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KB"
        return (bytes / 1048576).toFixed(1) + " MB"
    }
    function save(rules) {
        change("rules", {before: dataSet.rules, rules: rules})
    }
    onVisibleChanged: {
        if (visible) refresh()
        else {
            confirming = ""
            note = ""
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "arrivals" || area === "phone")) root.refresh()
        }
    }
    component Label: Text {
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        wrapMode: Text.Wrap
    }
    component Mark: Rectangle {
        required property bool here
        required property string label
        radius: 10
        implicitWidth: caption.implicitWidth + 20
        implicitHeight: caption.implicitHeight + 8
        color: here ? Kit.Theme.accentSoft : Kit.Theme.surfaceSidebar
        Label {
            id: caption
            anchors.centerIn: parent
            color: parent.here ? Kit.Theme.textPrimary : Kit.Theme.textTertiary
            font.pixelSize: Kit.Theme.caption
            text: (parent.here ? "● " : "○ ") + parent.label
            Accessible.name: parent.label + (parent.here ? ", present" : ", no known copy")
        }
    }
    component Choice: C.ComboBox {
        id: choice
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        implicitWidth: Math.max(108, contentItem.implicitWidth + 44)
        implicitHeight: Kit.Theme.rowHeight + 6
        palette.text: Kit.Theme.textPrimary
        palette.buttonText: Kit.Theme.textPrimary
        palette.windowText: Kit.Theme.textPrimary
        palette.window: Kit.Theme.surfaceMenu
        palette.base: Kit.Theme.surfaceMenu
        palette.highlight: Kit.Theme.accentSoft
        palette.highlightedText: Kit.Theme.textPrimary
        background: Rectangle {
            color: choice.visualFocus ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
            radius: 6
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 20
        spacing: 14
        RowLayout {
            spacing: 8
            Kit.Button { text: "Arrivals"; kind: "tab"; checked: !root.editing; onClicked: root.editing = false }
            Kit.Button { text: "Rules"; kind: "tab"; checked: root.editing; onClicked: root.editing = true }
            Item { Layout.fillWidth: true }
            Label {
                font.pixelSize: Kit.Theme.label
                color: Kit.Theme.textSecondary
                text: root.dataSet.items.filter(r => r.canRemove).length + " confirmed on both"
            }
        }
        Label {
            Layout.fillWidth: true
            visible: root.note.length > 0
            text: root.note
            color: root.failed ? Kit.Theme.stateStop : Kit.Theme.textSecondary
        }
        ListView {
            id: entries
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !root.editing
            clip: true
            spacing: 0
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            model: root.dataSet.items
            Label {
                anchors.centerIn: parent
                width: parent.width - 48
                horizontalAlignment: Text.AlignHCenter
                visible: !entries.count
                text: "New downloads and files from your phone will appear here."
                color: Kit.Theme.textSecondary
            }
            delegate: Rectangle {
                id: entry
                required property var modelData
                readonly property var row: modelData
                readonly property bool expanded: root.selected === row.id
                width: entries.width
                height: content.implicitHeight + (expanded ? 32 : 6)
                radius: 12
                color: expanded ? Kit.Theme.surfaceRaised : "transparent"
                ColumnLayout {
                    id: content
                    anchors.centerIn: parent
                    width: parent.width - (entry.expanded ? 32 : 0)
                    spacing: 10
                    RowLayout {
                        Kit.Row {
                            Layout.fillWidth: true
                            glyph: /photo|screenshot|image|picture/i.test(entry.row.kind) ? "image" : "file-text"
                            typeSize: Kit.Theme.label
                            text: entry.row.name
                            detail: "Landed on the " + entry.row.source + ", " + Qt.formatDateTime(new Date(entry.row.when), "d MMM, hh:mm")
                                + ". " + root.size(entry.row.size)
                            onClicked: {
                                root.selected = entry.expanded ? "" : entry.row.id
                                root.confirming = ""
                                root.note = ""
                            }
                        }
                        Mark { here: entry.row.phone; label: "Phone" }
                        Mark { here: entry.row.stick; label: "Stick" }
                    }
                    Label {
                        Layout.fillWidth: true
                        visible: entry.expanded
                        text: root.confirming === entry.row.id ? "Move this copy to the bin? Check that the phone still has it." :
                            entry.row.canRemove ? "The phone confirmed the same fingerprint." :
                            entry.row.stick ? "No matching receipt from the phone yet." :
                            entry.row.phone ? "Ask the phone for a copy." : "No current copy found."
                        color: Kit.Theme.textSecondary
                        font.pixelSize: Kit.Theme.label
                    }
                    Flow {
                        Layout.fillWidth: true
                        Layout.preferredHeight: implicitHeight
                        visible: entry.expanded
                        enabled: !root.busy
                        spacing: 8
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: (entry.row.stick || entry.row.phone) && !entry.row.canRemove
                            text: entry.row.phone ? "Keep on both" : "Send to phone"
                            kind: "primary"
                            onClicked: root.change(entry.row.phone ? "keep" : "send", {id: entry.row.id})
                        }
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: entry.row.stick && !entry.row.phone
                            text: "Offer for 5 minutes"
                            onClicked: root.change("offer", {id: entry.row.id})
                        }
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: entry.row.stick
                            text: "Open here"
                            onClicked: root.change("open", {id: entry.row.id})
                        }
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: entry.row.stick
                            text: "Check it"
                            onClicked: root.change("check", {id: entry.row.id})
                        }
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: entry.row.canRemove
                            text: root.confirming === entry.row.id ? "Move to bin" : "Remove from here"
                            kind: "stop"
                            onClicked: {
                                if (root.confirming === entry.row.id) root.change("remove", {id: entry.row.id, confirmed: true})
                                else root.confirming = entry.row.id
                            }
                        }
                        Kit.Button {
                            surface: Kit.Theme.surfaceHover
                            visible: root.confirming === entry.row.id
                            text: "Cancel"
                            onClicked: root.confirming = ""
                        }
                    }
                }
            }
        }
        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: root.editing
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            contentHeight: rules.implicitHeight
            C.ScrollBar.vertical: Kit.ScrollBar {}
            ColumnLayout {
                id: rules
                width: parent.width - 16
                spacing: 14
                enabled: !root.busy
                Label {
                    Layout.fillWidth: true
                    text: "The first matching rule wins. Without a rule, the desk asks you. Copies go to your main phone. Rules never remove files."
                }
                Flow {
                    Layout.fillWidth: true
                    Layout.preferredHeight: implicitHeight
                    spacing: 8
                    Label { text: "When"; height: kind.height; verticalAlignment: Text.AlignVCenter }
                    Choice { id: kind; model: root.dataSet.kinds; Accessible.name: "Kind of file" }
                    Label { text: "lands on the"; height: kind.height; verticalAlignment: Text.AlignVCenter }
                    Choice { id: source; model: ["phone", "stick"]; Accessible.name: "Device" }
                    Choice {
                        id: outcome
                        Accessible.name: "Action"
                        model: ["ask me", "do nothing", "keep a copy on the " + (source.currentIndex === 0 ? "stick" : "phone")]
                    }
                    Kit.Button {
                        text: "Save rule"
                        kind: "primary"
                        onClicked: {
                            const rule = {when: kind.currentText, lands: source.currentText, do: outcome.currentText}
                            root.save([rule].concat(root.dataSet.rules.filter(r => r.when !== rule.when || r.lands !== rule.lands)))
                        }
                    }
                }
                Label {
                    Layout.fillWidth: true
                    text: "Saving puts the rule first and replaces any rule for the same kind and device."
                    color: Kit.Theme.textSecondary
                }
                Repeater {
                    model: root.dataSet.rules
                    delegate: RowLayout {
                        id: line
                        required property var modelData
                        required property int index
                        Layout.fillWidth: true
                        Label {
                            Layout.fillWidth: true
                            text: "When " + line.modelData.when + " lands on the " + line.modelData.lands + ", " + line.modelData.do + "."
                        }
                        Kit.Button {
                            text: "Remove rule"
                            onClicked: root.save(root.dataSet.rules.filter((r, i) => i !== line.index))
                        }
                    }
                }
            }
        }
    }
}
