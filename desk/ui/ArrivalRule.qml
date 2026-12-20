pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "kit" as Kit

Rectangle {
    id: panel
    required property var rules
    required property var kinds
    property int position: -1
    property var example: null
    property string device: "phone"
    property string kind: "a photo or PDF"
    property string outcome: "keep a copy on the stick"
    property bool editing: false
    property bool working: false
    readonly property var current: rules[position] || null
    readonly property bool active: !!current && current.enabled !== false
    readonly property string keep: device === "phone" ? "keep a copy on the stick" : "keep a copy on the phone"
    readonly property int matchIndex: rules.findIndex(r => r.when === kind && r.lands === device)
    readonly property var other: rules.find((r, i) => i !== position && r.enabled !== false && r.lands === device &&
        r.when !== kind && (r.when === "a file" || kind === "a file" ||
        ([kind, r.when].includes("a photo or PDF") && ![kind, r.when].includes("a screenshot"))))
    signal save(var next)
    signal cancel()
    signal listRequested()
    radius: 12
    color: Kit.Theme.surfaceRaised
    implicitHeight: body.implicitHeight + 24
    function title(value) { return value.charAt(0).toUpperCase() + value.slice(1) }
    function change() { editing = true }
    function reset() {
        device = current?.lands || example?.source || "phone"
        kind = current?.when || (example ? ({photo:"a photo", screenshot:"a screenshot", pdf:"a PDF"})[example.kind] || "a file"
                                         : "a photo or PDF")
        outcome = current?.do || keep
    }
    function submit(enabled) {
        const entry = {when: kind, lands: device, do: outcome, enabled: enabled}
        const result = rules.filter((r, i) => i !== matchIndex && i !== position)
        result.splice(editing ? 0 : Math.max(position, 0), 0, entry)
        save(result)
    }
    onCurrentChanged: if (!editing) reset()
    onExampleChanged: if (!editing) reset()
    Component.onCompleted: reset()
    component Word: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        height: source.height
        verticalAlignment: Text.AlignVCenter
    }
    component Choice: Kit.Choice {
        id: selector
        required property string glyph
        implicitWidth: Math.min(body.width, textWidth.implicitWidth + 56)
        height: Math.max(28, Kit.Theme.label + 12)
        leftPadding: 30
        rightPadding: 26
        background: Rectangle { radius: 6; color: selector.marked ? Kit.Theme.accentSoft : Qt.alpha(Kit.Theme.textPrimary, .08) }
        Kit.Icon { x: 10; anchors.verticalCenter: parent.verticalCenter; name: selector.glyph; edge: 14; tint: Kit.Theme.textSecondary }
        indicator: Kit.Icon {
            x: selector.width - width - 8
            anchors.verticalCenter: parent.verticalCenter
            name: "caret-down"
            edge: 12
            tint: Kit.Theme.textSecondary
        }
        Text {
            id: textWidth
            font: selector.font
            text: selector.displayText
            visible: false
        }
    }
    ColumnLayout {
        id: body
        x: 12
        y: 12
        width: parent.width - 24
        spacing: 10
        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Text {
                Layout.fillWidth: true
                font.family: Kit.Theme.family
                font.weight: Font.Medium
                font.pixelSize: Kit.Theme.body
                text: "Do it every time"
                color: Kit.Theme.textPrimary
                TapHandler { onTapped: panel.listRequested() }
            }
            Kit.Switch {
                visible: !panel.editing
                Layout.preferredHeight: 18
                Accessible.name: "Do it every time"
                checked: panel.active
                working: panel.working
                onAsked: on => panel.submit(on)
            }
            Kit.Button {
                visible: panel.editing && !!panel.current
                text: "Remove rule"
                kind: "stop"
                onClicked: panel.save(panel.rules.filter((r, i) => i !== panel.position))
            }
            Kit.Button {
                visible: panel.editing
                text: "Save"
                kind: "primary"
                enabled: !panel.working && (panel.matchIndex < 0 || panel.matchIndex === panel.position)
                onClicked: panel.submit(true)
            }
            Kit.Button {
                visible: panel.editing
                text: "Cancel"
                surface: Qt.alpha(Kit.Theme.textPrimary, .08)
                onClicked: {
                    panel.editing = false
                    panel.reset()
                    panel.cancel()
                }
            }
        }
        Flow {
            Layout.fillWidth: true
            Layout.preferredHeight: implicitHeight
            spacing: 8
            Word { text: "When"; color: Kit.Theme.accentBase }
            Choice {
                glyph: panel.kind === "a PDF" || panel.kind === "a file" ? "file-text" : "image"
                model: panel.kinds.map(k => ({id: k, title: panel.title(k)}))
                currentIndex: panel.kinds.indexOf(panel.kind)
                Accessible.name: "Kind of file"
                onPicked: id => { panel.kind = id; panel.change() }
            }
            Word { text: "lands on" }
            Choice {
                id: source
                glyph: panel.device === "phone" ? "device-mobile" : "usb"
                model: [{id: "phone", title: "My phone"}, {id: "stick", title: "The stick"}]
                currentIndex: panel.device === "phone" ? 0 : 1
                Accessible.name: "Where it lands"
                onPicked: id => {
                    panel.device = id
                    if (panel.outcome.startsWith("keep a copy")) panel.outcome = panel.keep
                    panel.change()
                }
            }
            Word { text: "then"; color: Kit.Theme.accentBase }
            Choice {
                glyph: panel.device === "phone" ? "usb" : "device-mobile"
                property var actions: [panel.keep, "ask me", "do nothing"]
                model: actions.map(k => ({id:k, title:panel.title(k)}))
                currentIndex: actions.indexOf(panel.outcome)
                Accessible.name: "What to do"
                onPicked: id => { panel.outcome = id; panel.change() }
            }
        }
        Text {
            Layout.fillWidth: true
            visible: panel.editing && !!text
            wrapMode: Text.Wrap
            textFormat: Text.PlainText
            color: Kit.Theme.stateWarn
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.label
            text: panel.matchIndex >= 0 && panel.matchIndex !== panel.position ?
                "There is already a rule for this. Change it in the list." :
                panel.other ? "Your other rule, " + panel.title(panel.other.when) + ", also covers " +
                (panel.kind === "a photo" ? "photos" : panel.kind === "a PDF" ? "PDFs" : "some of these files") +
                ". This one will win." : ""
        }
    }
}
