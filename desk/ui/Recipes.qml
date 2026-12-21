pragma ComponentBehavior: Bound

import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Item {
    id: root
    required property bool active
    required property bool compact
    required property Item navHost
    signal leave()
    signal menu()
    signal dismiss()
    property int requestId: 0
    property string choice: ""
    property string group: ""
    property string error: ""
    property var network: ({})
    property var groups: []
    property var cards: []
    property bool practice: false
    readonly property bool choosing: !choice
    readonly property var card: cards.find(c => c.id === choice) || null
    readonly property var rows: {
        let result = []
        for (const g of groups) {
            const items = cards.filter(c => c.group === g)
            if (items.length) result = result.concat([{title: g}], items)
        }
        return result
    }
    readonly property var matches: {
        const terms = search.text.trim().toLowerCase().split(/\s+/)
        return cards.filter(c => (!group || group === c.group) &&
            terms.every(t => [c.title, c.asks, c.group].join(" ").toLowerCase().includes(t)))
    }
    function glyph(group) {
        return ({"Files and evidence": "file-text", "This computer": "hard-drives",
                 "On my network": "network", "Websites": "book-open", "Practice": "flask"})[group] || "cards-three"
    }
    function icon(item) {
        return ({"is-this-download-genuine": "fingerprint", "bring-back-deleted-files": "arrow-u-up-left",
                 "copy-a-drive-exactly": "hard-drives", "strip-hidden-details": "eye-slash",
                 "what-does-this-photo-say-about-me": "image", "is-anyone-hidden-in-here": "detective",
                 "make-room-on-the-stick": "usb", "put-wifi-back-to-normal": "wifi-high",
                 "what-is-listening": "broadcast", "what-starts-by-itself": "power",
                 "who-is-this-computer-talking-to": "share-network", "check-my-wifi-password": "lock-key",
                 "watch-my-own-traffic": "eye", "who-is-using-my-wifi": "wifi-high"})[item.id] || glyph(item.group)
    }
    function find() {
        openCard("")
        search.forceActiveFocus()
        search.selectAll()
    }
    function back() {
        if (choice) {
            const old = choice
            openCard("")
            list.currentIndex = matches.findIndex(c => c.id === old)
            list.forceActiveFocus()
        } else if (search.text) search.clear()
        else if (group) group = ""
        else leave()
    }
    function openCard(id) {
        dismiss()
        if (id && id === choice) Qt.callLater(detail.loadChoices)
        choice = id
        error = ""
        if (!id) {
            if (active) search.forceActiveFocus()
        } else {
            const i = rows.findIndex(r => r.id === id)
            if (i >= 0) browser.positionViewAtIndex(i, ListView.Contain)
        }
        if (active && !cards.length) refresh()
    }
    function refresh() {
        const ticket = ++requestId
        Kit.Theme.call("State", ["recipes"], function(data) {
            if (ticket !== root.requestId || !root.active) return
            if (data.ok === false) {
                root.cards = []
                root.network = {}
                root.error = data.message
                return
            }
            const previous = root.network
            const hadNetwork = root.card?.mine_only && previous.mine && previous.token
            root.network = data.network
            root.groups = data.groups
            root.practice = !!data.practice
            root.cards = data.cards.concat((data.locked || []).map(c => Object.assign({locked: true}, c)))
                .sort((a,b) => data.groups.indexOf(a.group) - data.groups.indexOf(b.group) || a.order - b.order)
            root.error = ""
            if (root.choice && !root.card) {
                root.choice = ""
                root.error = "This recipe is no longer installed."
            }
            if (hadNetwork && previous.token !== data.network.token && root.card?.mine_only)
                detail.previousNetwork = previous.name
            if (root.card) {
                const i = root.rows.findIndex(r => r.id === root.choice)
                if (i >= 0) browser.positionViewAtIndex(i, ListView.Contain)
            }
        })
    }
    onActiveChanged: {
        if (active) refresh()
        else {
            ++requestId
            cards = []
            network = {}
        }
    }
    Qml.Connections {
        target: desk
        function onChanged(area) {
            if (root.active && (area === "recipes" || area === "practice")) root.refresh()
        }
    }
    ColumnLayout {
        parent: root.navHost
        visible: root.active && !root.choosing
        anchors.fill: parent
        anchors.margins: 8
        spacing: 6
        Kit.Row {
            Layout.fillWidth: true
            glyph: "arrow-left"
            text: "Recipes"
            onClicked: root.back()
        }
        ListView {
            id: browser
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            model: root.rows
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            delegate: Kit.Row {
                required property var modelData
                required property int index
                width: browser.width
                height: Math.round((enabled ? 28 : 34) * Kit.Theme.scale)
                text: ({"what-does-this-photo-say-about-me": "What does this photo say?",
                        "who-is-this-computer-talking-to": "Who is it talking to?"})[modelData.id] || modelData.title
                Accessible.name: modelData.title
                enabled: !!modelData.id
                typeSize: enabled ? Kit.Theme.label : Kit.Theme.caption
                selected: modelData.id === root.choice
                glyph: enabled ? root.icon(modelData) : ""
                Kit.Tip { text: modelData.title; visible: parent.hovered || parent.visualFocus }
                onActiveFocusChanged: if (activeFocus) browser.positionViewAtIndex(index, ListView.Contain)
                onClicked: root.openCard(modelData.id)
            }
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: root.width < 500 ? 14 : 24
        spacing: 14
        visible: root.choosing || !!root.error
        RowLayout {
            Layout.fillWidth: true
            Kit.Button { visible: root.compact; text: "Menu"; onClicked: root.menu() }
            Kit.Field {
                id: search
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                Layout.preferredHeight: Math.max(38, Kit.Theme.listHeight - 4)
                search: true
                placeholderText: "Find a recipe"
                Keys.onDownPressed: { list.currentIndex = 0; list.forceActiveFocus() }
                onAccepted: if (root.matches.length) root.openCard(root.matches[0].id)
                Text {
                    visible: !search.text && search.width > Kit.Theme.grow(380)
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    text: "Plain words work"
                    color: Kit.Theme.textTertiary
                    font.family: Kit.Theme.family
                    font.pixelSize: Kit.Theme.caption
                }
            }
        }
        Column {
            Layout.fillWidth: true
            visible: root.height > Kit.Theme.grow(350) || !!root.error
            spacing: 4
            Text {
                text: "Recipes"
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.title
                font.weight: Font.DemiBold
                color: Kit.Theme.textPrimary
            }
            Text {
                width: parent.width
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                text: root.error || "A ready line for a job you can name. You read it, then you run it."
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.label
                color: root.error ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
            }
            Kit.Button { visible: !!root.error; text: "Try again"; onClicked: root.refresh() }
        }
        Flickable {
            id: filters
            Layout.fillWidth: true
            Layout.preferredHeight: chips.implicitHeight
            contentWidth: chips.implicitWidth
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            Row {
                id: chips
                spacing: 6
                Repeater {
                    model: [""].concat(root.groups)
                    delegate: Kit.Button {
                        required property string modelData
                        text: ({"Files and evidence": "Your files", "On my network": "Your network",
                                "Websites": "A website"})[modelData] || modelData || "All " + root.cards.length
                        checked: root.group === modelData
                        glyph: checked ? "check" : ""
                        onClicked: root.group = modelData
                        onActiveFocusChanged: if (activeFocus)
                            filters.contentX = Math.max(0, Math.min(x, filters.contentWidth - filters.width))
                    }
                }
            }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 0
            clip: true
            spacing: 2
            model: root.matches
            boundsBehavior: Flickable.StopAtBounds
            C.ScrollBar.vertical: Kit.ScrollBar {}
            Keys.onReturnPressed: if (currentIndex >= 0) root.openCard(root.matches[currentIndex].id)
            Keys.onUpPressed: {
                if (currentIndex <= 0) search.forceActiveFocus()
                else decrementCurrentIndex()
            }
            delegate: Kit.Row {
                required property var modelData
                width: list.width
                height: Kit.Theme.grow(52)
                selected: ListView.isCurrentItem
                corner: 10
                inset: 14
                text: modelData.title
                detail: modelData.asks.includes(". ") ?
                        modelData.asks.slice(0, modelData.asks.indexOf(". ") + 1) : modelData.asks
                hint: width > Kit.Theme.grow(510) ? modelData.time + "  ›" : ""
                glyph: root.icon(modelData)
                Kit.Tip { text: modelData.asks; visible: parent.hovered || parent.visualFocus }
                onClicked: root.openCard(modelData.id)
            }
            Text {
                width: parent.width
                visible: !root.matches.length && !!root.cards.length
                text: "No recipes match. Try fewer words or choose All."
                wrapMode: Text.Wrap
                font.family: Kit.Theme.family
                font.pixelSize: Kit.Theme.body
                color: Kit.Theme.textSecondary
            }
        }
    }
    RecipeDetail {
        id: detail
        anchors.fill: parent
        visible: root.active && !root.choosing && !!root.card
        compact: root.compact
        card: root.card
        network: root.network
        practice: root.practice
        cards: root.cards
        onMenu: root.menu()
        onBack: root.back()
        onVisit: id => root.openCard(id)
        onRefresh: root.refresh()
    }
}
