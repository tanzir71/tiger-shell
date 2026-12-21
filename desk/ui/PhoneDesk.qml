pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: view
    required property var host
    signal chooseFiles()
    readonly property var phone: host.current
    readonly property real unit: Kit.Theme.scale
    readonly property bool compact: host.compact
    readonly property var titles: ["Arrivals", "Photos", "Files", "Messages", "Notices"]
    property int tab: 0
    readonly property var arrivalsPanel: arrivals
    readonly property string area: titles[tab].toLowerCase()
    readonly property bool media: tab === 1 || tab === 2
    readonly property bool offline: !phone.reachable
    readonly property bool disabledFiles: media && !offline && !phone.permissions?.files
    readonly property bool slow: phone.links?.length === 1 && phone.links[0] === "bluetooth"
    readonly property bool confirming: (arrivals.visible && (!!arrivals.confirming || arrivals.allRules)) || files.previewing
    readonly property bool mayDrop: media && !!phone.permissions?.files && !why
    readonly property string peer: host.visible && phone.paired ? phone.id : ""
    readonly property string contextKey: [peer, area, offline, disabledFiles, phone.permissions?.notices, folder].join("|")
    property string folder: ""
    property string thread: ""
    property var result: ({})
    readonly property var items: result.items || []
    readonly property string why: result.why || ""
    property var chosen: []
    property var transfers: []
    property int requestId: 0
    property int jobRequest: 0
    property bool loading: false
    property bool delayed: false
    property int dragId: 0
    property string dragSize: ""
    property int dragCount: 0
    property string previous: ""

    onPeerChanged: {
        if (previous) Kit.Theme.act("phonefiles", "leave", {id: previous})
        previous = peer
        folder = ""
        thread = ""
        transfers = []
        jobs()
    }
    onTabChanged: {
        folder = ""
        thread = ""
        host.note = ""
    }
    onContextKeyChanged: {
        ++requestId
        result = {}
        chosen = []
        delayed = false
        loading = false
        Qt.callLater(refresh)
    }
    function refresh() {
        if (!peer || !tab || offline || disabledFiles) return
        const id = ++requestId
        loading = true
        delay.restart()
        Kit.Theme.act("phonefiles", "browse", {id: peer, tab: area, folder: folder, thread: thread}, function(answer) {
            if (id !== view.requestId) return
            view.loading = false
            view.delayed = false
            view.result = answer.ok === false ? {why: answer.message} : answer
            if (answer.thread) view.thread = answer.thread
            view.chosen = view.chosen.filter(id => view.items.some(i => i.id === id))
        })
    }
    Timer { id: delay; interval: 1000; onTriggered: view.delayed = view.loading }
    function jobs() {
        const id = ++jobRequest
        if (peer) Kit.Theme.act("phonefiles", "transfers", {id: peer}, function(data) {
            if (id === view.jobRequest) view.transfers = data.items || []
        })
    }
    function action(name, args) {
        const to = peer
        if (!to) return
        args.id = to
        Kit.Theme.act("phonefiles", name, args, function(answer) {
            if (view.peer !== to) return
            view.host.failed = !answer.ok
            view.host.note = answer.message || ""
            if (answer.ok && name === "keep") view.chosen = []
            view.jobs()
        })
    }
    function paths(urls) {
        const files = []
        try {
            for (const url of urls) {
                const value = url.toString()
                if (!value.startsWith("file:///")) return []
                files.push(decodeURIComponent(value.slice(7)))
            }
        } catch (error) { return [] }
        return files
    }
    function send(urls) {
        const files = paths(urls)
        if (files.length) {
            if (!media) tab = 2
            action("send", {files: files})
        } else {
            host.failed = true
            host.note = "Choose local files."
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (!view.peer) return
            if (area === "phonefiles") view.jobs()
            if (area === "phonecontent" && view.tab >= 3) update.restart()
        }
    }
    Timer { id: update; interval: 300; onTriggered: view.refresh() }
    component Label: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        color: Kit.Theme.textSecondary
        textFormat: Text.PlainText
        elide: Text.ElideRight
    }
    Rectangle {
        id: summary
        width: parent.width
        visible: view.compact && !!view.peer
        height: visible ? Math.max(76, info.implicitHeight + 20) : 0
        color: Kit.Theme.surfaceSidebar
        RowLayout {
            id: info
            anchors.fill: parent
            anchors.leftMargin: 20
            anchors.rightMargin: 8
            spacing: 8
            Kit.Icon { name: "device-mobile"; edge: 24; tint: Kit.Theme.textSecondary }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 6
                spacing: 0
                Label {
                    Layout.fillWidth: true
                    color: Kit.Theme.textPrimary
                    text: view.phone.name || ""
                    font.pixelSize: Kit.Theme.body
                    font.weight: Font.DemiBold
                }
                RowLayout {
                    spacing: 8
                    Rectangle {
                        width: 8; height: 8; radius: 4
                        color: view.offline ? Kit.Theme.textTertiary : view.host.low ? Kit.Theme.stateWarn : Kit.Theme.stateOk
                    }
                    Label {
                        Layout.fillWidth: true
                        text: view.host.statusText + (view.offline ? "" : ", over " + view.host.link(view.phone))
                    }
                }
            }
            Kit.Button {
                text: view.host.width < Kit.Theme.menuThreshold ? "Menu" : "What it may do"
                Accessible.description: "What the phone may do"
                surface: Kit.Theme.surfaceHover
                onClicked: view.host.showPermissions = true
            }
            Kit.Button {
                text: "Ring it"
                enabled: !view.offline && !!view.phone.permissions?.ring
                surface: Kit.Theme.surfaceHover
                onClicked: view.host.change("ring", {id: view.peer})
            }
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.topMargin: summary.height + (view.compact ? 14 : 16)
        anchors.leftMargin: view.compact ? 20 : 22
        anchors.rightMargin: view.compact ? 20 : view.width <= 660 ? 22 : 18
        anchors.bottomMargin: view.compact ? 14 : view.width <= 660 ? 18 : 14
        spacing: view.tab ? 14 : 12
        Item {
            id: head
            Layout.fillWidth: true
            readonly property bool wrap: width < buttons.implicitWidth + extras.implicitWidth + 8
            implicitHeight: buttons.height + (wrap ? extras.height + 4 : 0)
            Row {
                id: buttons
                x: -12
                spacing: 4
                Repeater {
                    model: view.host.linked ? view.titles : ["Arrivals"]
                    delegate: Kit.Button {
                        required property int index
                        required property string modelData
                        kind: "tab"
                        checked: view.tab === index
                        text: modelData
                        onClicked: {
                            if (index && !view.peer) view.host.pair()
                            else if (view.tab === 0 && index === 0) arrivals.allRules = !arrivals.allRules
                            else view.tab = index
                        }
                    }
                }
            }
            RowLayout {
                id: extras
                anchors.right: parent.right
                y: head.wrap ? buttons.height + 4 : Math.round((buttons.height - height) / 2)
                spacing: 6
                RowLayout {
                    visible: view.host.linked && view.tab === 0 && arrivals.total > 0 && !arrivals.allRules
                    spacing: 6
                    Kit.Icon { name: "shield-check"; edge: 14; tint: Kit.Theme.stateOk }
                    Label { text: arrivals.summary }
                    TapHandler { onTapped: arrivals.allRules = true }
                }
                Kit.Button {
                    visible: view.host.linked && !view.tab && !arrivals.total && !arrivals.allRules
                    text: "Rules"
                    onClicked: arrivals.allRules = true
                }
                Kit.Button {
                    visible: view.host.linked && !view.tab && (arrivals.allRules ? !!view.peer : !view.peer)
                    text: "Pair a phone"
                    onClicked: view.host.pair()
                }
                Kit.Button { visible: !view.tab && arrivals.allRules; text: "Done"; onClicked: arrivals.allRules = false }
                Label { visible: view.tab === 4 && view.items.length > 0; text: view.items.length + " on the phone now" }
                Label { visible: view.tab === 1 && view.chosen.length > 0; text: view.chosen.length + " chosen" }
                Kit.Button {
                    visible: view.media && view.chosen.length > 0
                    text: "Keep on this stick"
                    kind: "primary"
                    onClicked: view.action("keep", {items: view.chosen})
                }
                Kit.Button {
                    visible: view.tab === 2 && view.chosen.length === 1
                    text: "Open here"
                    onClicked: files.openItem(view.items.find(row => row.id === view.chosen[0]))
                }
            }
        }
        Label {
            Layout.fillWidth: true
            visible: !!view.host.note
            text: view.host.note
            wrapMode: Text.Wrap
            color: view.host.failed ? Kit.Theme.stateStop : Kit.Theme.stateOk
        }
        Arrivals {
            id: arrivals
            viewModel: view
            visible: view.visible && view.tab === 0
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
        PhoneThreads {
            visible: view.tab >= 3 && !view.offline && !view.why && view.items.length > 0
            viewModel: view
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
        PhoneMedia {
            id: files
            visible: view.media && !view.offline && !view.disabledFiles && !view.why
                     && (view.items.length > 0 || view.loading || !!view.folder)
            viewModel: view
            Layout.fillWidth: true
            Layout.fillHeight: !view.transfers.length || view.tab !== 1
            Layout.preferredHeight: view.compact && view.tab === 1 && view.transfers.length ?
                files.tileHeight : files.gridHeight
            Layout.minimumHeight: 0
            opacity: drop.containsDrag ? .48 : 1
        }
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !!view.tab && !files.visible && (!view.items.length || view.offline || !!view.why)
            ColumnLayout {
                anchors.centerIn: parent
                anchors.verticalCenterOffset: !view.items.length && view.tab === 2 && view.mayDrop && !view.offline ? -6 : 0
                width: parent.width
                spacing: 2
                visible: !view.loading || view.delayed
                Kit.Icon {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.bottomMargin: 8
                    name: view.offline ? "device-mobile" : view.why ? "lock-simple" : view.media ? "folder" : "bell"
                    edge: 22
                    tint: Kit.Theme.textTertiary
                }
                Label {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.maximumWidth: parent.width
                    text: view.offline ? view.phone.name + " is out of reach" : view.disabledFiles ? "Files is off for this phone"
                        : view.why ? "The phone has not shared its " + view.area + " yet"
                        : view.loading ? "Loading " + view.area + "…" : view.tab === 2 ? "This folder is empty"
                        : "No " + view.area + " here yet"
                    font.weight: Font.Medium
                    font.pixelSize: Kit.Theme.body
                    color: Kit.Theme.textPrimary
                }
                Label {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.maximumWidth: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    visible: !!text
                    text: view.offline ? (view.host.lastTime ? "Last seen at " + view.host.lastTime +
                        (view.phone.lastSeen?.links?.length ? ", over " + view.host.link({reachable:true, links:view.phone.lastSeen.links}) : "")
                        + ". " : "") + "It links again by itself."
                        : view.disabledFiles ? "Turn it on to browse, send and receive."
                        : view.why || (view.tab === 2 ? "Drop a file here to put it on the phone." : "")
                }
                Kit.Button {
                    Layout.topMargin: 10
                    Layout.alignment: Qt.AlignHCenter
                    visible: view.offline || view.disabledFiles || !!view.why
                    kind: view.disabledFiles ? "primary" : "quiet"
                    text: view.offline ? "Look again" : view.disabledFiles ? "Turn it on" : "I have done it"
                    enabled: !view.host.busy
                    onClicked: {
                        if (view.offline) view.host.change("refresh", {})
                        else if (view.disabledFiles) view.host.change("permission", {id: view.peer, name: "files", enabled: true})
                        else view.refresh()
                    }
                }
            }
        }
        PhoneTransfers {
            visible: view.media && view.transfers.length > 0
            viewModel: view
            Layout.fillWidth: true
            Layout.fillHeight: false
            Layout.preferredHeight: Math.min(implicitHeight, Math.max(48, view.height * .42))
        }
        Item { visible: files.visible && view.tab === 1 && !!view.transfers.length; Layout.fillHeight: true }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: view.compact ? 64 : 52
            visible: view.mayDrop && (!view.loading || view.offline) &&
                     (drop.containsDrag || !view.slow || !files.visible || view.height > 360)
            radius: 10
            color: drop.containsDrag || hover.hovered ? Kit.Theme.accentSoft : Kit.Theme.surfaceRaised
            RowLayout {
                anchors.centerIn: parent
                spacing: 8
                Kit.Icon { name: "export"; tint: drop.containsDrag ? Kit.Theme.accentBase : Kit.Theme.textSecondary }
                Label {
                    color: drop.containsDrag ? Kit.Theme.textPrimary : Kit.Theme.textSecondary
                    text: drop.containsDrag ? "Let go to send " + view.dragCount + (view.dragCount === 1 ? " file" : " files")
                        + (view.dragSize ? ", " + view.dragSize : "") : view.offline ? "Drop files here. They go when the phone is back."
                        : view.compact ? "Drop files here to send them" : "Drop files here to send them. Or drag them onto Phone in the dock."
                }
            }
            HoverHandler { id: hover }
            TapHandler { onTapped: view.chooseFiles() }
        }
    }
    DropArea {
        id: drop
        anchors.fill: parent
        enabled: view.mayDrop
        onEntered: drag => {
            const files = view.paths(drag.urls)
            if (!drag.hasUrls || !files.length || files.some(f => view.items.some(i => i.url && decodeURIComponent(i.url.slice(7)) === f))) {
                drag.accepted = false
                return
            }
            const id = ++view.dragId
            view.dragSize = ""
            view.dragCount = files.length
            Kit.Theme.act("phonefiles", "measure", {id: view.peer, files: files}, function(reply) {
                if (id === view.dragId) view.dragSize = reply.size || ""
            })
            drag.accept(Qt.CopyAction)
        }
        onDropped: event => {
            view.send(event.urls)
            event.accept(Qt.CopyAction)
        }
    }
}
