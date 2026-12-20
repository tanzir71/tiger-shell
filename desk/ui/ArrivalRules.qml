pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "kit" as Kit

ColumnLayout {
    id: list
    required property var rules
    required property var kinds
    property bool working: false
    property int editIndex: -2
    signal save(var changes)
    spacing: 4
    function reorder(index, to) {
        const next = rules.slice()
        to = Math.max(0, Math.min(to, next.length - 1))
        if (index === to) return
        next.splice(to, 0, next.splice(index, 1)[0])
        save(next)
    }
    function update(next) {
        editIndex = -2
        save(next)
    }
    Repeater {
        model: list.rules
        delegate: Rectangle {
            id: line
            required property var modelData
            required property int index
            Layout.fillWidth: true
            implicitHeight: Math.max(38, sentence.implicitHeight + 14)
            radius: 8
            color: drag.active ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
            z: drag.active ? 1 : 0
            transform: Translate { y: drag.active ? drag.activeTranslation.y : 0 }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 10
                anchors.rightMargin: 8
                spacing: 10
                Item {
                    implicitWidth: 14
                    implicitHeight: 24
                    activeFocusOnTab: true
                    Accessible.name: "Move rule " + (line.index + 1) + " up or down"
                    Keys.onUpPressed: list.reorder(line.index, line.index - 1)
                    Keys.onDownPressed: list.reorder(line.index, line.index + 1)
                    Grid {
                        anchors.centerIn: parent
                        columns: 2
                        spacing: 2
                        Repeater {
                            model: 6
                            delegate: Rectangle { width: 2; height: 2; radius: 1; color: Kit.Theme.textTertiary }
                        }
                    }
                    DragHandler {
                        id: drag
                        target: null
                        enabled: !list.working
                        xAxis.enabled: false
                        cursorShape: Qt.ClosedHandCursor
                        property real distance: 0
                        onActiveTranslationChanged: distance = activeTranslation.y
                        onActiveChanged: {
                            if (active) distance = 0
                            else list.reorder(line.index, line.index + Math.round(distance / (line.height + list.spacing)))
                        }
                    }
                }
                Text {
                    id: sentence
                    Layout.fillWidth: true
                    textFormat: Text.StyledText
                    color: Kit.Theme.textPrimary
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.label
                    wrapMode: Text.Wrap
                    function ink(words, colour) { return "<font color='" + colour + "'>" + words + "</font>" }
                    // Rules are a fixed vocabulary, validated by loadout.validate_rules.
                    text: ink("When ", Kit.Theme.accentBase) + line.modelData.when +
                        ink(" lands on ", Kit.Theme.textSecondary) + (line.modelData.lands === "phone" ? "my phone" : "the stick")
                        + ink(" then ", Kit.Theme.accentBase) + line.modelData.do
                    TapHandler { onTapped: list.editIndex = line.index }
                }
                Kit.Switch {
                    Accessible.name: sentence.text
                    working: list.working
                    checked: line.modelData.enabled !== false
                    onAsked: on => {
                        const next = list.rules.slice()
                        next[line.index] = Object.assign({}, line.modelData, {enabled: on})
                        list.update(next)
                    }
                }
            }
        }
    }
    RowLayout {
        Layout.topMargin: 6
        spacing: 12
        Kit.Button {
            enabled: list.rules.length < 10 && !list.working
            text: "Add a rule"
            onClicked: list.editIndex = -1
        }
        Text {
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.label
            color: Kit.Theme.textSecondary
            text: list.rules.length < 10 ? "Rules never delete anything." : "You can have up to ten rules."
        }
    }
    Loader {
        Layout.fillWidth: true
        active: list.editIndex >= -1
        sourceComponent: ArrivalRule {
            position: list.editIndex
            rules: list.rules
            kinds: list.kinds
            working: list.working
            Component.onCompleted: editing = true
            onCancel: list.editIndex = -2
            onSave: next => list.update(next)
        }
    }
}
