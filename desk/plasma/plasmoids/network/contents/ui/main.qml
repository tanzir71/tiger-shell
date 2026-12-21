pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.kirigami as K
import org.kde.plasma.plasmoid
import "../../../../tigershell" as Tiger

PlasmoidItem {
    id: root
    preferredRepresentation: compactRepresentation
    toolTipMainText: "Wi-Fi"
    toolTipSubText: joined?.name || (wifi.powered ? "Not connected" : wifi.available ? "Off" : "No Wi-Fi adapter")
    Tiger.Desk {
        id: desk
        onShowWindow: name => { if (name === "connections.wifi") root.expanded = true }
    }
    WifiSource {
        id: wifi
        bridge: desk
        onFinished: problem => {
            slow.stop()
            root.late = false
            if (!problem) root.reset()
            else if (root.expanded) root.error = problem
        }
        onPoweredChanged: if (!powered) root.reset()
    }
    readonly property var joined: wifi.rows.find(row => row.active)
    readonly property color ink: desk.palette.textPrimary || desk.ink
    readonly property color secondary: desk.palette.textSecondary || desk.secondary
    readonly property color muted: desk.palette.textTertiary || desk.muted
    readonly property color accent: desk.palette.accentBase || desk.accent
    readonly property color accentInk: desk.palette.accentOn || desk.onAccent
    readonly property color warn: desk.palette.stateWarn || desk.warning
    readonly property color raised: desk.palette.surfaceRaised || desk.raised
    readonly property color hover: Qt.tint(raised, Qt.alpha(ink, .08))
    property string selected: ""
    property bool hiddenForm: false
    property bool asking: false
    property bool late: false
    property string error: ""
    property string draft: ""
    property bool reveal: false
    signal focusPassword()
    readonly property bool busy: !!wifi.attempt
    Timer {
        id: slow
        interval: 15000
        onTriggered: if (root.busy) root.late = true
    }
    function reset() {
        selected = draft = error = ""
        reveal = asking = hiddenForm = false
        if (!busy) { late = false; slow.stop() }
    }
    onExpandedChanged: {
        reset()
        if (root.expanded && busy) {
            hiddenForm = !!wifi.attempt.hidden
            selected = wifi.attempt.id || ""
        }
    }
    function signalIcon(row) {
        if (row?.active && wifi.portal) return "wifi-x"
        return !row || row.absent || row.strength >= 70 ? "wifi-high" : row.strength >= 40 ? "wifi-medium" : "wifi-low"
    }
    function subtitle(row) {
        if (row.active) return wifi.portal ? "Joined. Sign in on its page to go online."
            : row.strength >= 70 ? "Joined, strong" : row.strength < 40 ? "Joined, weak" : "Joined"
        if (row.absent) return "Not in range"
        if (row.saved) return "Saved"
        if (row.open) return "No password. Others can see what you send."
        return ""
    }
    function open(action) {
        desk.act("networks", action, {}, result => {
            if (result.ok) root.expanded = false
            else root.error = result.message
        })
    }
    function choose(row) {
        if (busy || row.absent) return
        if (row.active) {
            if (wifi.portal) open("signIn")
            else wifi.leave(row)
            return
        }
        if (row.enterprise && !row.saved) { open("editor"); return }
        if (selected === row.id) { reset(); return }
        reset()
        selected = row.id
        if (!row.saved && row.secured) {
            asking = true
            Qt.callLater(root.focusPassword)
        } else join(row)
    }
    function join(row) {
        if (busy) { wifi.stop(); return }
        if (asking && !draft) { error = "Enter the network password."; return }
        error = ""
        late = false
        slow.restart()
        wifi.join(row, draft)
    }
    component Words: Text {
        property int pixels: 12
        font.family: "Geist"
        font.pixelSize: Math.round(pixels * desk.scale)
        textFormat: Text.PlainText
        color: root.ink
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component Icon: K.Icon {
        required property string glyph
        source: desk.icon(glyph)
        color: root.secondary
        isMask: true
        Layout.preferredWidth: Math.round(16 * desk.scale)
        Layout.preferredHeight: Layout.preferredWidth
    }
    component Button: C.AbstractButton {
        id: button
        property bool filled: false
        property bool primary: false
        horizontalPadding: filled ? 12 : 0
        verticalPadding: 0
        implicitWidth: implicitContentWidth + leftPadding + rightPadding
        implicitHeight: Math.round((filled ? 28 : 16) * desk.scale)
        hoverEnabled: true
        focusPolicy: Qt.StrongFocus
        contentItem: Words {
            text: button.text
            horizontalAlignment: Text.AlignHCenter
            color: button.primary ? root.accentInk : button.filled ? root.ink : root.accent
        }
        background: Rectangle {
            radius: 6
            color: button.primary ? root.accent : button.filled || button.hovered ? Qt.alpha(root.ink, .09) : "transparent"
            border.width: button.visualFocus ? 1 : 0
            border.color: root.accent
        }
    }
    component Field: C.TextField {
        id: input
        property bool secret: false
        Layout.fillWidth: true
        implicitHeight: Math.round(32 * desk.scale)
        leftPadding: 10
        property bool canReveal: true
        rightPadding: secret && canReveal ? eye.width + 8 : 10
        color: root.ink
        placeholderTextColor: root.muted
        font.family: "Geist"
        font.pixelSize: Math.round(13 * desk.scale)
        selectByMouse: true
        cursorDelegate: Rectangle {
            width: 2
            color: root.accent
            visible: input.activeFocus
        }
        echoMode: secret && !root.reveal ? TextInput.Password : TextInput.Normal
        inputMethodHints: secret ? Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase : Qt.ImhNone
        readOnly: root.busy
        background: Rectangle {
            color: Qt.alpha(root.ink, .08)
            radius: 6
        }
        Button {
            id: eye
            visible: input.secret && input.canReveal
            width: Math.round(28 * desk.scale)
            height: parent.height
            anchors.right: parent.right
            anchors.rightMargin: 3
            Accessible.name: root.reveal ? "Hide password" : "Show password"
            contentItem: Item {
                Icon {
                    anchors.centerIn: parent
                    width: Math.round(14 * desk.scale)
                    height: width
                    glyph: "eye"
                }
            }
            onClicked: { root.reveal = !root.reveal; input.forceActiveFocus() }
        }
    }
    compactRepresentation: Button {
        Layout.preferredWidth: Math.min(34, Math.round(28 * desk.scale))
        Layout.minimumWidth: Layout.preferredWidth
        implicitHeight: Math.min(30, Math.round(24 * desk.scale))
        Accessible.name: root.toolTipMainText + ". " + root.toolTipSubText
        onClicked: root.expanded = !root.expanded
        contentItem: Item {
            Icon {
                anchors.centerIn: parent
                width: Math.min(20, Math.round(16 * desk.scale))
                height: width
                glyph: root.joined ? root.signalIcon(root.joined) : wifi.wired ? "network" : wifi.powered ? "wifi-x" : "wifi-slash"
                color: root.joined && wifi.portal ? root.warn : root.ink
            }
        }
    }
    fullRepresentation: Tiger.PopupFrame {
        id: view
        bridge: desk
        spacing: 0
        readonly property int rowSize: Math.round(42 * desk.scale)
        readonly property int headerSize: Math.round(34 * desk.scale)
        readonly property int footerSize: Math.round(30 * desk.scale)
        readonly property string warning: root.error || (root.late ? "Still trying. The signal is weak here." : "")
        Connections {
            target: root
            function onExpandedChanged() {
                if (root.expanded) view.resetScroll()
                else { networkName.clear(); hiddenSecret.clear() }
            }
            function onHiddenFormChanged() {
                networkName.clear()
                hiddenSecret.clear()
                if (root.hiddenForm) { view.resetScroll(); Qt.callLater(() => networkName.forceActiveFocus()) }
            }
        }
        Keys.onEscapePressed: event => {
            if ((root.hiddenForm || root.selected) && !root.busy) root.reset()
            else root.expanded = false
            event.accepted = true
        }
        Item {
            Layout.fillWidth: true
            implicitHeight: view.headerSize
            RowLayout {
                x: 6
                width: parent.width - 12
                height: Math.round(24 * desk.scale)
                spacing: 10
                Button {
                    visible: root.hiddenForm
                    Accessible.name: "Back to Wi-Fi"
                    enabled: !root.busy
                    implicitWidth: Math.round(14 * desk.scale)
                    contentItem: Icon { glyph: "arrow-left" }
                    onClicked: root.reset()
                }
                Words {
                    Layout.fillWidth: true
                    text: root.hiddenForm ? "Join a hidden network" : "Wi-Fi"
                    font.weight: Font.DemiBold
                    pixels: 15
                }
                Button {
                    visible: !root.hiddenForm && wifi.available
                    enabled: !root.busy
                    implicitWidth: Math.round(30 * desk.scale)
                    implicitHeight: Math.round(18 * desk.scale)
                    Accessible.name: wifi.powered ? "Turn Wi-Fi off" : "Turn Wi-Fi on"
                    onClicked: {
                        if (wifi.blocked) root.error = "Turn Wi-Fi on with the switch or key on this computer."
                        else { root.reset(); wifi.toggle() }
                    }
                    contentItem: Rectangle {
                        radius: height / 2
                        color: wifi.powered ? root.accent : Qt.tint(root.raised, Qt.alpha(root.ink, .2))
                        Rectangle {
                            width: parent.height - 4
                            height: width
                            x: wifi.powered ? parent.width - width - 2 : 2
                            y: 2
                            radius: width / 2
                            color: wifi.powered ? root.accentInk : root.ink
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            visible: !root.hiddenForm && (!wifi.powered || !wifi.rows.length)
            implicitHeight: Math.round(40 * desk.scale)
            radius: 12
            color: root.raised
            Words {
                anchors.fill: parent
                anchors.margins: 12
                color: root.secondary
                text: !wifi.available ? "No Wi-Fi adapter on this computer." : !wifi.powered
                      ? "Wi-Fi is off. This computer is not using Wi-Fi." : "No Wi-Fi networks in range."
            }
        }
        Rectangle {
            Layout.fillWidth: true
            visible: !root.hiddenForm && wifi.powered && wifi.rows.length > 0
            implicitHeight: stack.implicitHeight + 12
            radius: 12
            color: root.raised
            Column {
                id: stack
                x: 6
                y: 6
                width: parent.width - 12
                Repeater {
                    model: wifi.rows.length
                    delegate: Rectangle {
                        id: card
                        required property int index
                        readonly property var item: wifi.rows[index] || {}
                        readonly property bool editing: !!item.id && item.id === root.selected
                        readonly property bool showField: editing && root.asking
                        readonly property string detail: root.subtitle(item)
                        width: stack.width
                        height: !editing ? view.rowSize : Math.round(((showField ? 76 : 42) + (view.warning ? 24 : 0)) * desk.scale)
                        radius: editing ? 8 : 6
                        color: item.active || editing || tap.hovered ? root.hover : "transparent"
                        Button {
                            id: tap
                            width: parent.width
                            height: card.showField ? Math.round(34 * desk.scale) : view.rowSize
                            horizontalPadding: card.showField ? 12 : 8
                            Accessible.name: (card.item.name || "") + ". " + card.detail
                            onClicked: root.choose(card.item)
                            background: Rectangle { radius: 6; color: "transparent"; border.width: tap.visualFocus ? 1 : 0; border.color: root.accent }
                            contentItem: RowLayout {
                                spacing: card.showField ? 10 : 12
                                Icon {
                                    glyph: root.signalIcon(card.item)
                                    color: card.item.active && wifi.portal ? root.warn :
                                        card.item.active || card.editing ? root.accent : card.item.absent ? root.muted : root.secondary
                                }
                                ColumnLayout {
                                    spacing: 1
                                    Layout.fillWidth: true
                                    Words {
                                        Layout.fillWidth: true
                                        text: card.item.name || ""
                                        font.weight: Font.Medium
                                        C.ToolTip.visible: truncated && (tap.visualFocus || tap.hovered)
                                        C.ToolTip.text: text.replace(/&/g, "&amp;").replace(/</g, "&lt;")
                                    }
                                    Words {
                                        Layout.fillWidth: true
                                        visible: !!text && !card.showField
                                        color: root.secondary
                                        pixels: 11
                                        text: card.detail
                                    }
                                }
                                Button {
                                    visible: card.item.active || (card.editing && !root.asking && root.busy)
                                    filled: wifi.portal || root.busy
                                    text: card.item.active ? (wifi.portal ? "Sign in" : "Leave") : "Stop"
                                    onClicked: if (card.item.active) root.choose(card.item); else wifi.stop()
                                }
                                Icon {
                                    visible: card.item.secured === true && !card.item.active && !card.item.absent && !(card.editing && root.busy && !root.asking)
                                    glyph: "lock-simple"
                                    Layout.preferredWidth: Math.round(12 * desk.scale)
                                    Layout.preferredHeight: Layout.preferredWidth
                                    color: root.muted
                                }
                            }
                        }
                        RowLayout {
                            visible: card.showField
                            x: 12
                            y: tap.height
                            width: parent.width - 24
                            height: Math.round(32 * desk.scale)
                            spacing: 6
                            Field {
                                id: keyText
                                placeholderText: "Password"
                                secret: true
                                text: card.showField ? root.draft : ""
                                onTextEdited: if (card.showField) root.draft = text
                                onAccepted: if (!root.busy) root.join(card.item)
                                Connections {
                                    target: root
                                    function onFocusPassword() { if (card.showField) keyText.forceActiveFocus() }
                                }
                            }
                            Button {
                                filled: true
                                primary: !root.busy
                                text: root.busy ? "Stop" : "Join"
                                onClicked: root.join(card.item)
                            }
                        }
                        Words {
                            visible: card.editing && !!text
                            x: 12
                            y: card.height - Math.round(26 * desk.scale)
                            width: card.width - 24
                            text: view.warning
                            color: root.error ? root.warn : root.secondary
                        }
                    }
                }
            }
        }
        Words {
            visible: !root.hiddenForm && !!text && !wifi.rows.some(row => row.id === root.selected)
            Layout.fillWidth: true
            Layout.topMargin: 8
            color: root.warn
            text: root.error
            wrapMode: Text.Wrap
            elide: Text.ElideNone
        }
        Item {
            visible: !root.hiddenForm
            Layout.fillWidth: true
            implicitHeight: view.footerSize
            RowLayout {
                x: 6
                y: Math.round(12 * desk.scale)
                width: parent.width - 12
                Button {
                    text: "Connections"
                    onClicked: desk.call("Set", ["networks.panel", ""], result => {
                        if (result.ok) root.expanded = false
                        else root.error = result.message
                    })
                }
                Item { Layout.fillWidth: true }
                Button {
                    visible: wifi.powered
                    enabled: !root.busy
                    text: "Join a hidden one"
                    onClicked: { root.reset(); root.hiddenForm = true }
                }
            }
        }
        Rectangle {
            visible: root.hiddenForm
            Layout.fillWidth: true
            implicitHeight: hiddenFields.implicitHeight + 24
            radius: 12
            color: root.raised
            ColumnLayout {
                id: hiddenFields
                x: 12; y: 12; width: parent.width - 24
                spacing: 4
                Words { text: "Name"; color: root.muted; pixels: 11; Layout.preferredHeight: Math.round(14 * desk.scale) }
                Field {
                    id: networkName
                    placeholderText: "Exactly as written"
                    onAccepted: hiddenSecret.forceActiveFocus()
                }
                Words { text: "Password"; color: root.muted; pixels: 11; Layout.topMargin: 6; Layout.preferredHeight: Math.round(14 * desk.scale) }
                Field {
                    id: hiddenSecret
                    secret: true
                    canReveal: false
                    placeholderText: "Leave empty if it has none"
                    onAccepted: if (!root.busy) hiddenJoin.clicked()
                }
                Words {
                    visible: !!text
                    Layout.fillWidth: true
                    text: view.warning
                    color: root.error ? root.warn : root.secondary
                    wrapMode: Text.Wrap
                    elide: Text.ElideNone
                }
                Button {
                    id: hiddenJoin
                    text: root.busy ? "Stop" : "Join"
                    Layout.alignment: Qt.AlignRight
                    Layout.topMargin: 6
                    filled: true
                    primary: !root.busy
                    onClicked: {
                        if (root.busy) { wifi.stop(); return }
                        if (!networkName.text) { root.error = "Enter the network name."; return }
                        root.error = ""
                        root.late = false
                        slow.restart()
                        wifi.hidden(networkName.text, hiddenSecret.text)
                    }
                }
            }
        }
    }
}
