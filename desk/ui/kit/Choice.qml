pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C

// A drop-down list (R22.9-12). It opens over its own row in the menu shape, the current choice lit.
// From 9 choices a field on top filters as you type, and 8 rows show before it scrolls. A choice that
// can't be taken is grey with its reason at the right, not in a tip. With nothing to choose, one grey line.
// The model is a list of words, or of {id, title, text, why}: text is said at the right, why greys it and says why.
// value is the chosen id; picked(id) says a choice was made.
C.ComboBox {
    id: control
    // The one grey line when there is nothing to choose.
    property string emptyText: "Nothing to choose yet"
    // "focus" shows that look without the keyboard: tests/states/Parts.qml.
    property string preview: ""
    readonly property bool marked: visualFocus || preview === "focus"
    readonly property var items: (model || []).map(item => typeof item === "object" ?
        {id: item.id ?? item.title, title: String(item.title ?? ""), text: item.text || "", why: item.why || ""} :
        {id: String(item), title: String(item), text: "", why: ""})
    property var value
    signal picked(var id)
    onValueChanged: {
        const i = items.findIndex(item => item.id === value)
        if (i >= 0 && i !== currentIndex) currentIndex = i
    }
    onCurrentIndexChanged: if (items[currentIndex] && items[currentIndex].id !== value) value = items[currentIndex].id
    readonly property bool filters: items.length > 8
    // A column for the tick is kept when the list is short and nothing in it is grey or has words at the right.
    readonly property bool ticks: !filters && items.every(item => !item.why && !item.text)
    // What is typed in the field on top. Setting it also fills the field.
    property string filter: ""
    function fits(item, words) { return !words || item.title.toLowerCase().includes(words.toLowerCase()) }
    readonly property var shown: items.map((item, i) => i).filter(i => fits(items[i], filter))
    property int lit: -1
    textRole: typeof (model || [])[0] === "object" ? "title" : ""
    onModelChanged: filter = ""
    onFilterChanged: {
        if (filterField.text !== filter) filterField.text = filter
        lit = items.findIndex(item => !item.why && fits(item, filter))
    }
    implicitWidth: 220
    implicitHeight: Theme.grow(20) + 8
    leftPadding: 8
    rightPadding: 28
    font.family: Theme.family
    font.pixelSize: Theme.label
    displayText: items[currentIndex] ? items[currentIndex].title : ""
    function step(by) {
        const at = shown.indexOf(lit)
        for (let n = 1; n <= shown.length; ++n) {
            const i = shown[(at + by * n + shown.length * n) % shown.length]
            if (!items[i].why) {
                lit = i
                list.positionViewAtIndex(shown.indexOf(i), ListView.Contain)
                return
            }
        }
    }
    function take(i) {
        if (i < 0 || !items[i] || items[i].why) return
        currentIndex = i
        value = items[i].id
        activated(i)
        picked(value)
        popup.close()
    }
    background: Rectangle {
        radius: 6
        color: control.marked || control.popup.visible ? Theme.accentSoft : Theme.surfaceRaised
    }
    contentItem: Text {
        text: control.displayText
        textFormat: Text.PlainText
        font: control.font
        color: control.enabled ? Theme.textPrimary : Theme.textTertiary
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Icon {
        x: control.width - width - 8
        anchors.verticalCenter: parent.verticalCenter
        name: "caret-up-down"
        edge: 12
        tint: Theme.textSecondary
    }
    popup: C.Popup {
        x: -5
        y: 0
        width: Math.min(control.width + 10, 502, Screen.width - 64)
        padding: 5
        topPadding: 5
        bottomPadding: 5
        // With nothing to show, leave one grey line as tall as a row.
        implicitHeight: topPadding + bottomPadding + (control.filters ? filterField.height + 4 : 0) +
                        Math.max(1, Math.min(control.shown.length, 8)) * Theme.rowHeight
        modal: false
        focus: true
        closePolicy: C.Popup.CloseOnEscape | C.Popup.CloseOnPressOutside
        onAboutToShow: {
            control.filter = ""
            control.lit = control.currentIndex
            list.positionViewAtIndex(Math.max(0, control.shown.indexOf(control.lit)), ListView.Contain)
        }
        onOpened: if (control.filters) filterField.forceActiveFocus()
        background: Item {
            Rectangle {
                x: -1
                y: 3
                width: parent.width + 2
                height: parent.height
                radius: 11
                color: Qt.alpha("black", .22)
            }
            Rectangle {
                anchors.fill: parent
                radius: 10
                color: Theme.surfaceMenu
            }
        }
        contentItem: Column {
            id: column
            spacing: 4
            Field {
                id: filterField
                visible: control.filters
                width: parent.width
                height: Theme.grow(28) + 4
                search: true
                clears: false
                font.pixelSize: Theme.body
                placeholderText: "Type to find"
                Accessible.name: "Find a choice"
                onTextEdited: control.filter = text
                Keys.onDownPressed: control.step(1)
                Keys.onUpPressed: control.step(-1)
                Keys.onReturnPressed: control.take(control.lit)
                Keys.onEnterPressed: control.take(control.lit)
            }
            Text {
                visible: control.shown.length === 0
                width: parent.width
                leftPadding: 8
                topPadding: 5
                bottomPadding: 5
                text: control.items.length ? "Nothing matches" : control.emptyText
                textFormat: Text.PlainText
                font: control.font
                color: Theme.textTertiary
                elide: Text.ElideRight
            }
            ListView {
                id: list
                visible: control.shown.length > 0
                width: parent.width
                height: Math.min(contentHeight, 8 * Theme.rowHeight)
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                model: control.shown
                focus: !control.filters
                keyNavigationEnabled: false
                Keys.onDownPressed: control.step(1)
                Keys.onUpPressed: control.step(-1)
                Keys.onReturnPressed: control.take(control.lit)
                Keys.onEnterPressed: control.take(control.lit)
                C.ScrollBar.vertical: ScrollBar {}
                delegate: C.AbstractButton {
                    id: row
                    required property int modelData
                    readonly property var item: control.items[modelData] || ({title: "", text: "", why: ""})
                    readonly property bool on: control.lit === modelData
                    width: list.width
                    height: Theme.rowHeight
                    enabled: !item.why
                    hoverEnabled: true
                    focusPolicy: Qt.NoFocus
                    Accessible.name: item.title + (item.why ? ", " + item.why : item.text ? ", " + item.text : "")
                    onHoveredChanged: if (hovered && enabled) control.lit = modelData
                    onClicked: control.take(modelData)
                    background: Rectangle {
                        radius: 6
                        color: row.on ? Theme.accentBase : "transparent"
                    }
                    Icon {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        visible: control.ticks && row.modelData === control.currentIndex
                        name: "check"
                        edge: 14
                        tint: Theme.accentBase
                    }
                    Text {
                        x: control.ticks ? 30 : 8
                        width: parent.width - x - (side.visible ? side.implicitWidth + 16 : 8)
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.item.title
                        textFormat: Text.PlainText
                        font: control.font
                        color: row.on ? Theme.accentOn : row.enabled ? Theme.textPrimary : Theme.textTertiary
                        elide: Text.ElideRight
                    }
                    Text {
                        id: side
                        visible: text.length > 0
                        x: parent.width - implicitWidth - 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.item.why || row.item.text
                        textFormat: Text.PlainText
                        font.family: Theme.mono
                        font.pixelSize: Theme.caption
                        color: row.on ? Theme.accentOn : row.enabled ? Theme.textSecondary : Theme.textTertiary
                    }
                }
            }
        }
    }
}
