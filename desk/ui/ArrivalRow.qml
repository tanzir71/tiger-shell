pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "kit" as Kit

Rectangle {
    id: card
    required property var row
    property bool expanded: false
    property bool confirming: false
    property bool hasPhone: true
    property bool stripAvailable: false
    property string phoneName: "the phone"
    readonly property string phase: row.status || ""
    readonly property bool pending: ["landing", "waiting", "copying"].includes(phase)
    readonly property bool checking: phase === "checking"
    readonly property bool flagged: row.scan === "flagged" && !checking
    readonly property bool clear: row.scan === "clear" && !checking
    readonly property bool missing: phase === "gone"
    readonly property bool large: !confirming && !pending && !missing && (expanded || checking || (flagged && !quiet))
    readonly property bool both: !!(row.stick && row.confirmed)
    readonly property string sizeText: row.amount || Kit.Theme.formatSize(row.size || 0)
    readonly property string glyph: flagged ? "warning" : row.program ? "terminal-window" :
        phase === "landing" ? "download-simple" : ["photo", "screenshot"].includes(row.kind) ?
        "image" : row.kind === "file" && !row.name.endsWith(".md") && !missing ? "download-simple" : "file-text"
    property bool comparing: false
    property bool explaining: false
    property bool quiet: false
    signal action(string name)
    signal picked()
    radius: confirming ? 10 : large ? 12 : 6
    color: flagged && !confirming ? Qt.tint(Kit.Theme.surfaceWindow, Qt.alpha(Kit.Theme.stateStop, .14)) :
           large || confirming || hover.hovered || activeFocus ? Kit.Theme.surfaceRaised : "transparent"
    implicitHeight: confirming ? question.implicitHeight + 16 : large ? body.implicitHeight + 24 : Math.max(44, body.implicitHeight + 8)
    activeFocusOnTab: !pending
    Accessible.name: row.name
    Keys.onReturnPressed: if (!pending) picked()
    HoverHandler { id: hover }
    function clock(value) {
        const date = new Date(value)
        return isNaN(date.getTime()) ? "" : Qt.formatTime(date, "hh:mm")
    }
    function detail() {
        const date = clock(row.when)
        const device = row.source === "phone" ? "the phone" : "the stick"
        const app = row.origin ? " from " + row.origin : ""
        if (phase === "landing") return "On the stick" + app + ", " + sizeText
        if (phase === "copying") return sizeText + ". Waiting for a matching fingerprint."
        if (phase === "waiting") return "Waiting for " + phoneName
        if (phase === "changed") return "Changed on the stick after it was copied"
        if (missing) return "Moved or deleted in Files" + (row.missing ? " at " + clock(row.missing * 1000) : "")
        if (checking) return "Looking for known threats. " + sizeText
        if (flagged) return "ClamAV calls it " + row.detail + ". It has not been opened."
        if (clear) return "No known threat found, " + row.detail + ". Fingerprint " +
                          row.sha256.slice(0, 4) + " " + row.sha256.slice(4, 8) + "…"
        if (row.scan === "failed") return row.detail
        if (row.program && large) return "This is a program. Read it before you run it."
        if (both && row.checked && !app) return "Same fingerprint on both, " + clock(row.checked)
        if (!large) return "On " + device + app + (date ? ", " + date : "")
        const now = Math.abs(Date.now() - new Date(row.when).getTime()) < 60000
        return "Landed on " + device + app + (now ? ", just now" : date ? ", " + date : "") + ". " + sizeText
    }
    component Line: Text {
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.body
        textFormat: Text.PlainText
        color: Kit.Theme.textPrimary
        elide: Text.ElideRight
    }
    component Mark: Rectangle {
        required property bool present
        required property string label
        implicitWidth: mark.implicitWidth + 14
        implicitHeight: Math.max(20, mark.implicitHeight + 6)
        radius: 6
        color: present ? Kit.Theme.accentSoft : Qt.alpha(Kit.Theme.textPrimary, .08)
        Accessible.name: label + (present ? ", present" : ", no known copy")
        Row {
            id: mark
            anchors.centerIn: parent
            spacing: 5
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: 5; height: 5; radius: 3
                color: parent.parent.present ? Kit.Theme.accentBase : Kit.Theme.textTertiary
            }
            Line {
                font.pixelSize: Kit.Theme.caption
                text: parent.parent.label
                color: parent.parent.present ? Kit.Theme.textPrimary : Kit.Theme.textTertiary
            }
        }
    }
    component Action: Kit.Button {
        surface: Qt.alpha(Kit.Theme.textPrimary, .08)
    }
    RowLayout {
        id: question
        visible: card.confirming
        anchors.verticalCenter: parent.verticalCenter
        x: 12
        width: parent.width - 24
        spacing: 10
        Kit.Icon { name: "trash"; tint: Kit.Theme.stateStop }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Line {
                Layout.fillWidth: true
                text: "Move " + card.row.name + " to the bin?"
                wrapMode: Text.Wrap
            }
            Line {
                font.pixelSize: Kit.Theme.caption
                color: Kit.Theme.stateOk
                text: "The phone has the same file."
            }
        }
        Row {
            spacing: 6
            Action { text: "Move"; kind: "stop"; enabled: !!card.row.canRemove; onClicked: card.action("remove") }
            Action { text: "Keep"; onClicked: card.action("cancel") }
        }
    }
    ColumnLayout {
        id: body
        visible: !card.confirming
        x: card.large ? 12 : 10
        width: parent.width - 2 * x
        anchors.verticalCenter: parent.verticalCenter
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            Rectangle {
                implicitHeight: card.large ? Math.max(32, Kit.Theme.body + 16) : icon.edge
                implicitWidth: implicitHeight
                color: card.large ? Qt.alpha(Kit.Theme.textPrimary, .08) : "transparent"
                radius: 8
                Kit.Icon {
                    id: icon
                    name: card.glyph
                    anchors.centerIn: parent
                    tint: card.flagged ? Kit.Theme.stateStop : card.large ? Kit.Theme.accentBase : Kit.Theme.textSecondary
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Line {
                    Layout.fillWidth: true
                    text: card.row.name + (card.flagged ? " looks harmful" : "")
                    font.weight: card.large ? Font.Medium : Font.Normal
                }
                Line {
                    Layout.fillWidth: true
                    text: card.detail()
                    color: card.phase === "changed" ? Kit.Theme.stateWarn : Kit.Theme.textSecondary
                    font.pixelSize: card.large ? Kit.Theme.label : Kit.Theme.caption
                    wrapMode: card.large ? Text.Wrap : Text.NoWrap
                }
                TapHandler { enabled: !card.pending; onTapped: card.picked() }
            }
            Row {
                visible: !card.flagged
                spacing: 4
                Mark { visible: card.hasPhone; label: "Phone"; present: !!(card.row.phone || card.row.other) }
                Mark { label: "Stick"; present: !!card.row.stick }
            }
            Item {
                visible: !card.large
                Layout.preferredWidth: Math.max(112, primary.implicitWidth, stateText.implicitWidth)
                Layout.preferredHeight: Math.max(primary.implicitHeight, stateText.implicitHeight)
                Line {
                    id: stateText
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    visible: !!text
                    font.pixelSize: Kit.Theme.label
                    color: card.both ? Kit.Theme.stateOk : Kit.Theme.textSecondary
                    text: card.both ? "On both" : card.phase === "landing" ? "Landing" :
                          card.phase === "copying" ? "Copying" : ""
                }
                Kit.Button {
                    id: primary
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    visible: !stateText.visible && !!text
                    text: card.phase === "waiting" ? "Stop" : card.phase === "changed" ? "Compare" :
                        card.flagged ? "Details" : card.missing ? (card.row.phone ? "Get it again" : "") :
                        card.row.phone ? "Keep on both" : card.hasPhone ? "Copy to phone" : "Open here"
                    onClicked: {
                        if (card.flagged) card.quiet = false
                        else if (card.phase === "changed") { card.comparing = true; card.picked() }
                        else card.action(card.phase === "waiting" ? "stop" : card.row.phone ? "keep" :
                            card.hasPhone ? "send" : card.row.program ? "read" : "open")
                    }
                }
            }
        }
        Rectangle {
            visible: card.checking
            Layout.fillWidth: true
            implicitHeight: 4
            radius: 2
            color: Kit.Theme.lineStrong
            clip: true
            Rectangle {
                width: parent.width * .44
                height: parent.height
                color: Kit.Theme.accentBase
                radius: 2
                SequentialAnimation on x {
                    running: card.checking && card.visible
                    loops: Animation.Infinite
                    NumberAnimation { to: body.width * .56; duration: 1300; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0; duration: 1300; easing.type: Easing.InOutSine }
                }
            }
        }
        Line {
            Layout.fillWidth: true
            visible: card.large && card.comparing && !!card.row.other
            font.family: Kit.Theme.mono
            font.pixelSize: Kit.Theme.caption
            wrapMode: Text.WrapAnywhere
            text: "Phone  " + (card.row.other || "") + "\nStick  " + card.row.sha256
        }
        Line {
            Layout.fillWidth: true
            visible: card.large && card.explaining
            wrapMode: Text.Wrap
            font.pixelSize: Kit.Theme.label
            text: "ClamAV found a match in its list of known threats. Leave the file closed. Check where it came from."
        }
        Flow {
            Layout.fillWidth: true
            Layout.preferredHeight: implicitHeight
            visible: card.large
            spacing: 6
            Action {
                visible: card.checking
                text: "Stop"
                onClicked: card.action("stop")
            }
            Action {
                visible: card.flagged
                enabled: !!card.row.canRemove
                text: "Move to bin"
                kind: "stop"
                onClicked: card.action("ask")
            }
            Action {
                visible: card.flagged
                text: "Keep it closed"
                onClicked: { card.quiet = true; card.action("cancel") }
            }
            Action {
                visible: card.flagged
                text: "What is this?"
                kind: "link"
                onClicked: card.explaining = !card.explaining
            }
            Action {
                visible: !card.flagged && !card.checking && !card.clear && !card.row.program &&
                         card.hasPhone && !card.both && !card.row.other
                text: card.row.phone ? "Keep on both" : "Copy to phone"
                kind: "primary"
                onClicked: card.action(card.row.phone ? "keep" : "send")
            }
            Action {
                visible: !card.flagged && !card.checking
                text: card.row.program ? "Read it in Kate" : "Open here"
                kind: card.row.program || card.clear ? "primary" : "quiet"
                onClicked: card.action(card.row.program ? "read" : "open")
            }
            Action {
                visible: !card.flagged && !card.checking && !card.clear
                text: "Check it"
                onClicked: card.action("check")
            }
            Action {
                visible: card.clear
                text: "Copy the fingerprint"
                onClicked: card.action("copy")
            }
            Action {
                visible: !card.flagged && !card.checking && !card.clear && card.stripAvailable &&
                         ["photo", "pdf", "screenshot"].includes(card.row.kind)
                text: "Strip hidden details"
                onClicked: card.action("strip")
            }
            Action {
                visible: !card.flagged && !card.checking && !!card.row.other
                text: "Compare"
                onClicked: card.comparing = !card.comparing
            }
            Action {
                visible: !card.flagged && !card.checking && !!card.row.canRemove
                text: "Remove from here"
                kind: "stop"
                onClicked: card.action("ask")
            }
            Action {
                visible: !card.flagged && !card.checking && !card.clear && !card.row.program &&
                         card.hasPhone && card.row.stick && !card.row.phone && !card.row.other
                text: "Offer to phone"
                onClicked: card.action("offer")
            }
        }
    }
}
