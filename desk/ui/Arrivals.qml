pragma ComponentBehavior: Bound

import QtQuick
import QtQuick as Q
import QtQml as Qml
import QtQuick.Controls.Basic as C
import QtQuick.Layouts
import "kit" as Kit

Item {
    id: root
    required property var viewModel
    property var dataSet: ({items: [], rules: [], kinds: []})
    property string selected: ""
    property string confirming: ""
    property bool allRules: false
    property bool locating: false
    property bool busy: false
    property int revision: 0
    readonly property var main: viewModel.host.paired.find(d => d.id === dataSet.main)
    readonly property int total: dataSet.items.filter(r => r.stick && r.confirmed).length
    readonly property string summary: total + (total === 1 ? " file" : " files") + " on both" +
        (dataSet.checked ? ", checked " + Qt.formatTime(new Date(dataSet.checked), "hh:mm") : "")
    readonly property bool noPhone: allRules && !main
    readonly property bool empty: !allRules && !dataSet.items.length

    function toggle() {
        if (visible) hide()
        else reveal("")
    }
    function hide() { if (visible) viewModel.host.hide() }
    function reveal(key) {
        allRules = false
        selected = key
        locating = true
        confirming = ""
        viewModel.host.note = ""
        viewModel.host.showArrivals()
        refresh()
    }
    function refresh() {
        if (!visible) return
        const version = ++revision
        Kit.Theme.call("State", ["arrivals"], function(result) {
            if (version !== root.revision || !root.visible) return
            if (result.ok === false) {
                root.viewModel.host.note = result.message
                root.viewModel.host.failed = true
                return
            }
            const last = root.dataSet.items[0]?.id
            root.dataSet = result
            if (!result.items.some(r => r.id === root.confirming && r.canRemove)) root.confirming = ""
            let index = result.items.findIndex(r => r.id === root.selected)
            if (index < 0 || (!root.locating && !root.confirming && last !== result.items[0]?.id)) {
                index = 0
                root.selected = result.items.find(r => !["landing","copying","waiting","gone"].includes(r.status))?.id || ""
            }
            if (root.locating) {
                root.locating = false
                Qt.callLater(() => entries.positionViewAtIndex(index, ListView.Beginning))
            }
        })
    }
    function change(action, args) {
        if (busy) return
        busy = true
        confirming = ""
        viewModel.host.note = ""
        Kit.Theme.act("arrivals", action, args, function(result) {
            root.busy = false
            if (!root.visible) return
            root.viewModel.host.failed = !result.ok
            root.viewModel.host.note = result.message || ""
            root.refresh()
        })
    }
    function save(next) { change("rules", {before: dataSet.rules, rules: next}) }
    function act(item, command) {
        if (command === "ask") {
            if (item.canRemove) confirming = item.id
        } else if (command === "cancel") {
            if (!confirming) selected = ""
            confirming = ""
        } else if (command === "copy") {
            desk.copy(item.sha256)
            viewModel.host.failed = false
            viewModel.host.note = "Fingerprint copied"
        } else if (command === "remove") {
            if (item.canRemove && confirming === item.id) change("remove", {id: item.id, confirmed: true})
        } else change(command, {id: item.id})
    }
    onAllRulesChanged: { confirming = ""; viewModel.host.note = "" }
    onVisibleChanged: {
        if (visible) refresh()
        else {
            ++revision
            confirming = ""
            allRules = false
            selected = ""
            dataSet = {items: [], rules: [], kinds: []}
        }
    }
    Q.Shortcut {
        sequence: "Escape"
        enabled: root.visible && (!!root.confirming || root.allRules)
        onActivated: if (root.confirming) root.confirming = ""; else root.allRules = false
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.visible && (area === "arrivals" || area === "phone")) update.restart()
        }
    }
    Timer { id: update; interval: 80; onTriggered: root.refresh() }
    ArrivalEmpty {
        anchors.fill: parent
        visible: root.noPhone || root.empty
        needsPhone: root.noPhone
        onProceed: if (needsPhone) root.viewModel.host.pair(); else root.change("downloads", {})
    }
    Flickable {
        visible: root.allRules && !root.noPhone
        anchors.fill: parent
        contentHeight: sentenceList.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        C.ScrollBar.vertical: Kit.ScrollBar {}
        ArrivalRules {
            id: sentenceList
            width: parent.width
            rules: root.dataSet.rules
            kinds: root.dataSet.kinds
            working: root.busy
            onSave: changes => root.save(changes)
        }
    }
    Component {
        id: quick
        ArrivalRule {
            kinds: root.dataSet.kinds
            rules: root.dataSet.rules
            working: root.busy
            example: root.dataSet.items.find(item => item.id === root.selected) || null
            position: root.dataSet.rules.findIndex(r => r.lands === example?.source && (r.when === "a file" ||
                (r.when === "a photo or PDF" && ["photo","pdf"].includes(example?.kind)) ||
                r.when === ({photo:"a photo", screenshot:"a screenshot", pdf:"a PDF"})[example?.kind]))
            onSave: next => { editing = false; root.save(next) }
            onListRequested: root.allRules = true
        }
    }
    ListView {
        id: entries
        anchors.fill: parent
        visible: !root.allRules && !root.empty
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        spacing: 2
        model: root.dataSet.items
        C.ScrollBar.vertical: Kit.ScrollBar {}
        delegate: Column {
            id: entry
            required property var modelData
            required property int index
            width: entries.width
            spacing: index === 0 ? 0 : 10
            ArrivalRow {
                id: row
                width: entry.width
                row: entry.modelData
                phoneName: root.main?.name || "the phone"
                hasPhone: !!root.main
                stripAvailable: !!root.dataSet.stripAvailable
                expanded: entry.modelData.id === root.selected
                confirming: entry.modelData.id === root.confirming
                onPicked: {
                    root.confirming = ""
                    root.selected = expanded ? "" : entry.modelData.id
                    root.viewModel.host.note = ""
                }
                onAction: name => root.act(entry.modelData, name)
            }
            Loader {
                width: parent.width
                sourceComponent: quick
                active: entry.index > 0 && !!root.main && row.large && !row.flagged && !row.checking
                visible: active
            }
            Item { visible: row.large && entry.index === 0; width: 1; height: 10 }
        }
        footer: Item {
            width: entries.width
            height: quickRule.active ? quickRule.height + 12 : 0
            Loader {
                id: quickRule
                y: 12
                width: parent.width
                active: !!root.main && root.selected === root.dataSet.items[0]?.id && !root.confirming
                sourceComponent: quick
            }
        }
    }
}
