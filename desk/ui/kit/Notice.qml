pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import org.kde.kirigami as K
import org.kde.notificationmanager as Notices

// Loaded inside Plasma's existing NotificationPopup. All input still goes
// through Plasma's model, including the inline reply and default action.
Item {
    id: card
    required property var bridge
    required property var popup
    required property var original
    required property var stack
    readonly property var api: popup.modelInterface
    readonly property var colours: bridge.palette
    readonly property real factor: bridge.scale
    readonly property color ink: colours.textPrimary || bridge.ink
    readonly property color muted: colours.textSecondary || bridge.secondary
    readonly property color accent: colours.accentBase || bridge.accent
    readonly property color stop: colours.stateStop || K.Theme.negativeTextColor
    readonly property bool transfer: popup.type === Notices.Notifications.JobType && popup.jobState !== Notices.Notifications.JobStateStopped
    readonly property bool phone: transfer || popup.notifyRcName === "kdeconnect" || popup.desktopEntry === "org.kde.kdeconnect.daemon"
    readonly property string mark: phone ? "tiger-phone" : String(popup.iconName || "")
    readonly property bool ours: popup.applicationName === "Tiger Shell"
    readonly property bool grouped: stack.count >= 4 && !stack.unfolded
    readonly property bool more: grouped && popup.index === 2
    readonly property bool folded: grouped && popup.index > 2
    readonly property bool styled: more || ours || transfer || (phone && (popup.hasReplyAction || popup.iconName === "tiger-phone"))
    readonly property bool symbol: /^(tiger-(check|warning|battery-low|usb|headphones|camera|text-aa|network|terminal|keyboard|lock-simple|shield-check))$/.test(mark)
    property string picture: ""
    // Ask only for this notification's live file. Plasma's attachment layout
    // must not compete for space with this card when the popup expires.
    Timer {
        id: preview
        interval: 120
        running: card.ours && card.mark === "tiger-camera" && card.popup.summary === "Picture saved"
        onTriggered: {
            const id = card.popup.notificationId
            card.bridge.act("capture", "preview", {notification: Number(id)}, data => {
                if (card && card.popup?.notificationId === id && data.url?.startsWith("file:///"))
                    card.picture = data.url
            })
        }
    }
    // Bodies can contain arbitrary markup. Do not load images or links from it.
    readonly property string detail: transfer ? transferText() : (popup.body || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim()
        .replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, "\"").replace(/&amp;/g, "&")
    readonly property bool code: /^Check the phone shows [0-9A-F]{4} [0-9A-F]{4}\.$/.test(detail)
    readonly property string percent: transfer ? Math.max(0, Math.min(100, popup.percentage)) + "%" : ""
    readonly property var actions: transfer ? (popup.killable ? ["Stop"] : []) :
                                   popup.hasReplyAction ? ["Reply", ...popup.actionLabels] : popup.actionLabels
    readonly property date stamp: isNaN(popup.updated) ? popup.created : popup.updated
    property bool replying: false
    property bool expanded: false
    property bool answered: false
    onStampChanged: { answered = false; expanded = false }
    onMoreChanged: if (more) replying = false
    visible: styled
    width: parent.width
    implicitHeight: more ? Math.round(34 * factor) : content.height + 24
    height: implicitHeight - popup.topPadding - popup.bottomPadding

    // Restore every original binding on unload or when an unrelated app
    // leaves the folded row. Its own delegate continues to manage timeouts.
    // Toggling visibility collapses Plasma's internal GridLayout during
    // teardown. Keep its geometry intact and disable both drawing and input.
    Binding { target: card.original; property: "opacity"; when: card.styled; value: 0 }
    Binding { target: card.original; property: "enabled"; when: card.styled; value: false }
    Binding { target: card.parent; property: "implicitWidth"; when: card.styled; value: card.bridge.grow(340, Math.min(502, Screen.width - 64)) - card.popup.leftPadding - card.popup.rightPadding }
    Binding { target: card.parent; property: "implicitHeight"; when: card.styled; value: card.height }
    Binding { target: card.popup; property: "modelTimeout"; when: card.replying; value: 0 }
    Binding { target: card.popup; property: "takeFocus"; when: card.replying; value: true }
    // Globals.positionPopups() assigns visible on every size change. Reapply
    // the fold after it finishes, and let Plasma place the list on expansion.
    function fold() {
        if (folded && popup.visible) popup.visible = false
    }
    onFoldedChanged: {
        if (folded) Qt.callLater(fold)
        else Qt.callLater(stack.manager.positionPopups)
    }
    Connections {
        target: card.popup
        function onVisibleChanged() { if (card.folded) Qt.callLater(card.fold) }
    }
    Connections {
        target: card.stack
        function onDestroyedStyle() { card.destroy() }
    }
    function activate() {
        if (popup.hasDefaultAction) api.defaultActionInvoked()
        else expanded = !expanded
    }
    // Wrap to three lines at word boundaries. Text still handles long
    // uninterrupted names and scripts that do not separate words with spaces.
    FontMetrics { id: measure; font: body.font }
    function brief(text, width) {
        if (expanded || width < 1 || text.length < 40) return text
        let lines = [], line = ""
        for (const word of text.slice(0, 1024).split(" ")) {
            const next = line ? line + " " + word : word
            if (measure.advanceWidth(next) > width && line) {
                if (lines.length === 2) {
                    while (line.includes(" ") && measure.advanceWidth(line + "…") > width)
                        line = line.slice(0, line.lastIndexOf(" "))
                    return [...lines, line + "…"].join("\n")
                }
                lines.push(line)
                line = word
            } else line = next
        }
        return text
    }
    function transferText() {
        const job = popup.jobDetails
        const file = (job?.descriptionValue1 || "").split("/").pop()
        if (!job?.totalBytes) return file || "Sending…"
        let unit = 0, size = job.totalBytes, amount = job.processedBytes
        while (size >= 1000 && unit < 4) { size /= 1000; amount /= 1000; ++unit }
        const rounded = value => Math.round(value * (value < 10 ? 10 : 1)) / (value < 10 ? 10 : 1)
        return (file ? file + ", " : "") + rounded(amount) + " of " + rounded(size) + " " + ["B","KB","MB","GB","TB"][unit]
    }
    function choose(index) {
        if (transfer) {
            if (popup.killable) api.killJobClicked()
            return
        }
        if (popup.hasReplyAction && !index) {
            replying = true
            field.forceActiveFocus()
            popup.requestActivate()
            return
        }
        const action = popup.actionNames[index - (popup.hasReplyAction ? 1 : 0)]
        if (!action) return
        answered = ours
        api.actionInvoked(action)
    }
    function reply() {
        if (!field.text.trim()) return
        const text = field.text
        field.clear()
        replying = false
        api.replied(text)
    }
    component Words: Text {
        property int pixels: 12
        font.family: "Geist"
        font.pixelSize: Math.round(pixels * card.factor)
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        color: card.ink
        elide: Text.ElideRight
    }
    component Button: C.Button {
        id: button
        property color ink: card.ink
        property color fill: Qt.alpha(card.ink, .08)
        implicitWidth: implicitContentWidth + 24
        implicitHeight: Math.round(28 * card.factor)
        horizontalPadding: 12
        verticalPadding: 0
        hoverEnabled: true
        contentItem: Words {
            text: button.text
            color: button.ink
            horizontalAlignment: Text.AlignHCenter
        }
        background: Rectangle {
            radius: 6
            color: button.hovered ? Qt.tint(button.fill, Qt.alpha(card.ink, .08)) : button.fill
            border.width: button.visualFocus ? 1 : 0
            border.color: card.accent
        }
    }
    RowLayout {
        width: parent.width
        y: -card.popup.topPadding
        height: card.implicitHeight
        visible: card.more
        Words { Layout.fillWidth: true; text: (card.stack.count - 2) + " more"; color: card.muted }
        Button {
            text: "Show all"
            fill: "transparent"
            ink: card.accent
            horizontalPadding: 0
            implicitWidth: implicitContentWidth
            onClicked: { card.stack.unfolded = true; Qt.callLater(card.stack.manager.positionPopups) }
        }
    }
    Rectangle {
        visible: !card.more
        width: Math.round(26 * card.factor)
        height: width
        y: 12 - card.popup.topPadding
        color: card.symbol ? (card.colours.surfaceRaised || card.bridge.raised) : "transparent"
        radius: 7
        K.Icon {
            visible: card.symbol
            anchors.centerIn: parent
            width: Math.round(14 * card.factor)
            height: width
            isMask: card.symbol
            color: ["tiger-check", "tiger-shield-check"].includes(card.mark) ? card.colours.stateOk || card.bridge.ok
                 : card.mark === "tiger-lock-simple" ? card.bridge.warning
                 : card.mark === "tiger-network" || card.mark === "tiger-terminal" ||
                   (card.mark === "tiger-keyboard" && card.popup.summary.includes("waiting"))
                 ? card.bridge.warning
                 : card.mark === "tiger-warning" && /^(Could not|The stick is full)/.test(card.popup.summary)
                 ? card.stop : /warning|battery/.test(card.mark) || card.popup.summary === "No words found"
                 ? card.bridge.warning : card.muted
            source: card.symbol ? card.mark : ""
        }
        Image {
            anchors.fill: parent
            visible: !card.symbol
            source: card.symbol ? "" : "file:///usr/share/icons/TigerShell/64x64/apps/" +
                (/^(tiger-(phone|watch|toolbox|saydraft|shell)|org\.kde\.dolphin)$/.test(card.mark) ? card.mark : "tiger-shell") + ".png"
        }
    }
    MouseArea {
        enabled: !card.more
        width: parent.width
        height: Math.round(20 * card.factor) + body.height
        onClicked: card.activate()
    }
    HoverHandler { id: hover }
    Column {
        id: content
        visible: !card.more
        x: Math.round(26 * card.factor) + 10
        y: 12 - card.popup.topPadding
        width: parent.width - x
        RowLayout {
            width: parent.width
            spacing: 6
            height: Math.round(18 * card.factor)
            Words {
                Layout.fillWidth: true
                pixels: 13
                font.weight: Font.DemiBold
                text: card.popup.summary
            }
            Words {
                visible: !dismiss.visible
                pixels: 11
                color: card.colours.textTertiary || card.bridge.muted
                text: card.percent || (Date.now() - card.stamp < 60000 ? "now" : Qt.formatTime(card.stamp, "HH:mm"))
            }
            Button {
                id: dismiss
                visible: card.popup.closable && hover.hovered
                implicitWidth: Math.round(18 * card.factor)
                implicitHeight: implicitWidth
                horizontalPadding: 0
                Accessible.name: "Dismiss"
                fill: "transparent"
                contentItem: K.Icon { source: "tiger-x"; isMask: true; color: card.muted }
                onClicked: card.api.closeClicked()
            }
        }
        Item { width: 1; height: 2 }
        Words {
            id: body
            visible: !card.code
            width: parent.width
            color: card.muted
            text: card.brief(card.detail, width)
            wrapMode: Text.Wrap
            lineHeight: Math.round(16 * card.factor)
            lineHeightMode: Text.FixedHeight
            maximumLineCount: card.expanded ? 12 : 3
        }
        Row {
            visible: card.code
            height: Math.round(16 * card.factor)
            Words { text: "Check the phone shows "; color: card.muted }
            Words { text: card.detail.slice(-10, -1); font.family: "Geist Mono" }
            Words { text: "."; color: card.muted }
        }
        Item {
            width: parent.width
            height: 14
            visible: !!card.percent
            Rectangle {
                y: 10; width: parent.width; height: 4; radius: 2
                color: card.colours.lineStrong || card.muted
                Rectangle {
                    width: parent.width * Math.min(100, parseInt(card.percent || "0")) / 100
                    height: 4; radius: 2; color: card.accent
                }
            }
        }
        Item { width: 1; height: 10; visible: thumbnail.visible }
        Rectangle {
            id: thumbnail
            width: parent.width
            height: Math.round(96 * card.factor)
            color: card.colours.surfaceTerminal || card.bridge.raised
            radius: 8
            visible: shot.status === Image.Ready
            Image {
                id: shot
                anchors.fill: parent
                anchors.margins: 3
                cache: false
                asynchronous: true
                source: card.picture
                sourceSize: Qt.size(width * 2, height * 2)
                fillMode: Image.PreserveAspectFit
            }
        }
        Item { width: 1; height: 10; visible: buttons.visible || editor.visible }
        Flow {
            id: buttons
            width: parent.width
            visible: !card.answered && !card.replying && card.actions.length > 0
            spacing: 6
            Repeater {
                model: card.actions
                delegate: Button {
                    required property int index
                    required property string modelData
                    text: modelData
                    ink: text === "Connect" && card.mark === "tiger-warning" ? card.stop : card.ink
                    width: Math.min(implicitWidth, buttons.width)
                    onClicked: card.choose(index)
                }
            }
        }
        RowLayout {
            id: editor
            width: parent.width
            visible: card.replying
            spacing: 6
            C.TextField {
                id: field
                Layout.fillWidth: true
                implicitHeight: Math.round(28 * card.factor)
                font.family: "Geist"
                font.pixelSize: Math.round(12 * card.factor)
                leftPadding: 10
                rightPadding: 10
                color: card.ink
                placeholderText: "Reply"
                Accessible.name: "Reply"
                background: Rectangle { radius: 6; color: Qt.alpha(card.ink, .08) }
                onAccepted: card.reply()
                Keys.onEscapePressed: card.replying = false
            }
            Button {
                text: "Send"
                fill: card.accent
                ink: card.colours.accentOn || card.bridge.onAccent
                enabled: !!field.text.trim()
                onClicked: card.reply()
            }
        }
    }
}
