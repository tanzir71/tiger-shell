pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C

// Shared by the two native greeters. Login and unlock stay in their own hosts.
FocusScope {
    id: root
    property bool locked: false
    property bool awake: !locked
    property var people: []
    property int selected: 0
    readonly property bool multiple: people.length > 1
    readonly property bool other: selected >= people.length || selected < 0
    readonly property string account: other ? username.text.trim() : people[selected].name
    property bool pending: false
    property bool confirmed: false
    property bool caps: false
    property int cooldown: 0
    property string problem: ""
    property string prompt: "Passphrase"
    property string keyboardLabel: "US"
    property bool hasLayouts: false
    property bool hasPower: false
    property int messages: 0
    property int watchCount: 0
    property color foreground: "white"
    property color accent: "#8fc1f0"
    property color accentInk: "#0a1520"
    readonly property color dark: Qt.rgba(9/255, 14/255, 20/255, .82)
    readonly property color ink: "#eef3f8"
    readonly property color warning: "#f0c274"
    readonly property int clockY: Math.max(10, Math.min(Math.round(height * .13),
                                                       height - (multiple && other ? 398 : 336)))
    readonly property int entryTop: clockY + 168
    readonly property string hint: pending ? "Checking…" : problem
    property int checkingLength: 0
    onPendingChanged: {
        checkingLength = pending ? Math.min(28, field.length) : 0
        if (pending) field.clear()
    }
    property date now: new Date()
    signal send(string user, string response)
    signal switchLayout()
    signal power()
    signal edited()

    function clear() { field.clear() }
    function activate() {
        if (!awake) awake = true
        if (locked) idle.restart()
        if (confirmed) finish.forceActiveFocus()
        else if (other && !locked && !account) username.forceActiveFocus()
        else field.forceActiveFocus()
    }
    function submit() {
        if (pending || cooldown || !awake) return
        if (!locked && !account) {
            username.forceActiveFocus()
            return
        }
        root.send(account, field.text)
    }
    function layoutName(shortName, longName) {
        if (/probhat/i.test(longName)) return "Probhat"
        if (/^English \(US\)$/i.test(longName)) return "US"
        return shortName ? shortName.toUpperCase() : longName || "US"
    }
    function rest() {
        clear()
        if (locked && !confirmed && !pending) {
            awake = false
            hintDelay.restart()
            root.forceActiveFocus()
        }
    }
    Timer {
        interval: Math.max(1000, (60 - root.now.getSeconds()) * 1000)
        running: true
        repeat: true
        onTriggered: root.now = new Date()
    }
    Timer { id: hintDelay; interval: 3000; running: root.locked && !root.awake }
    Timer { id: idle; interval: 15000; onTriggered: root.rest() }
    Keys.onPressed: event => {
        if (event.key === Qt.Key_Escape) {
            root.rest()
            event.accepted = false
        } else if (root.locked && !root.awake) {
            root.activate()
            event.accepted = true
        } else event.accepted = false
    }
    MouseArea {
        property bool positioned: false
        anchors.fill: parent
        visible: root.locked
        hoverEnabled: true
        cursorShape: root.awake ? Qt.ArrowCursor : Qt.BlankCursor
        onPressed: root.activate()
        onPositionChanged: {
            // The compositor sends the existing pointer position on entry.
            if (positioned && !root.awake) root.activate()
            positioned = true
        }
    }
    component Words: Text {
        font.family: "Geist"
        font.pixelSize: 12
        color: root.ink
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
    }
    component Chip: C.Button {
        id: chip
        property string glyph
        height: 28
        width: Math.ceil(implicitContentWidth) + (text ? 24 : 31)
        padding: 0
        spacing: 7
        font.family: "Geist"
        font.pixelSize: 12
        icon.source: "file:///usr/share/tigershell/icons/ui/" + glyph + ".svg"
        icon.width: 14
        icon.height: 14
        icon.color: root.ink
        palette.buttonText: root.ink
        background: Rectangle {
            color: chip.down || chip.visualFocus ? "#27394c" : root.dark
            radius: 8
        }
    }
    Words {
        y: root.clockY
        width: parent.width
        height: 70
        font.pixelSize: 64
        font.weight: Font.DemiBold
        color: root.foreground
        text: Qt.formatTime(root.now, "HH:mm")
    }
    Words {
        y: root.clockY + 70
        width: parent.width
        height: 20
        font.pixelSize: 15
        font.weight: Font.Medium
        color: root.foreground
        text: Qt.formatDate(root.now, "dddd d MMMM")
    }
    Rectangle {
        y: root.entryTop
        anchors.horizontalCenter: parent.horizontalCenter
        visible: !root.awake && !hintDelay.running
        width: restText.implicitWidth + 24
        height: 28
        radius: 8
        color: root.dark
        Words { id: restText; anchors.centerIn: parent; text: "Press any key" }
    }
    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.entryTop
        spacing: root.multiple ? 12 : 10
        visible: root.awake
        Row {
            visible: !root.multiple && !root.other
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 8
            Rectangle {
                width: 24
                height: 24
                radius: 12
                color: Qt.alpha(root.dark, .7)
                Words {
                    anchors.centerIn: parent
                    font.pixelSize: 11
                    font.weight: Font.DemiBold
                    text: person.text.slice(0, 1).toUpperCase()
                }
            }
            Words {
                id: person
                width: Math.min(215, implicitWidth)
                height: 24
                font.pixelSize: 13
                font.weight: Font.Medium
                color: root.foreground
                text: root.other ? "" : root.people[root.selected].label
            }
        }
        ListView {
            id: users
            visible: root.multiple
            width: Math.min(root.width - 24, 308)
            height: 74
            anchors.horizontalCenter: parent.horizontalCenter
            orientation: ListView.Horizontal
            spacing: 10
            clip: true
            model: root.multiple ? root.people.length + 1 : 0
            currentIndex: root.selected
            enabled: !root.pending
            boundsBehavior: Flickable.StopAtBounds
            delegate: C.AbstractButton {
                id: user
                required property int index
                width: 96
                height: 74
                text: index === root.people.length ? "Someone else" : root.people[index].label
                onClicked: {
                    root.clear()
                    username.clear()
                    root.edited()
                    root.selected = index
                    root.activate()
                }
                background: Rectangle {
                    radius: 10
                    color: root.selected === user.index || user.visualFocus ? root.dark : Qt.alpha(root.dark, .4)
                }
                contentItem: Item {
                    Rectangle {
                        y: 10
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 32
                        height: 32
                        radius: 16
                        color: Qt.alpha("white", .14)
                        Words {
                            anchors.centerIn: parent
                            text: user.text.slice(0, 1).toUpperCase()
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                        }
                    }
                    Words { x: 4; y: 48; width: 88; height: 16; text: user.text }
                }
            }
        }
        C.TextField {
            id: username
            visible: root.other && !root.locked
            anchors.horizontalCenter: parent.horizontalCenter
            width: 260
            height: 40
            leftPadding: 14
            placeholderText: "User name"
            Accessible.name: placeholderText
            font.family: "Geist"
            font.pixelSize: 13
            color: root.ink
            placeholderTextColor: "#9aa8b6"
            enabled: !root.pending
            onAccepted: field.forceActiveFocus()
            onTextEdited: root.edited()
            background: Rectangle { radius: 10; color: root.dark }
        }
        Chip {
            id: finish
            visible: root.confirmed
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Unlock"
            glyph: "arrow-right"
            onClicked: root.submit()
        }
        Row {
            visible: !root.confirmed
            anchors.horizontalCenter: parent.horizontalCenter
            Rectangle {
                visible: root.cooldown === 0
                width: 260
                height: 40
                radius: 10
                color: root.dark
                C.TextField {
                    id: field
                    height: 40
                    width: 224
                    leftPadding: length ? 14 : 17
                    rightPadding: 4
                    font.family: "Geist"
                    font.pixelSize: 13
                    font.letterSpacing: length ? 3 : 0
                    color: "white"
                    placeholderText: root.pending ? "" : root.prompt
                    Accessible.name: root.prompt
                    placeholderTextColor: "#9aa8b6"
                    background: null
                    echoMode: TextInput.Password
                    passwordCharacter: "•"
                    inputMethodHints: Qt.ImhHiddenText | Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
                    readOnly: root.pending
                    cursorDelegate: Item {
                        Rectangle {
                            x: field.length ? 0 : -3
                            color: root.accent
                            width: 2
                            height: 16
                            visible: !root.pending
                        }
                    }
                    onAccepted: root.submit()
                    onTextEdited: {
                        root.edited()
                        if (root.locked) idle.restart()
                    }
                    Keys.onEscapePressed: event => {
                        root.rest()
                        event.accepted = false
                    }
                }
                Words {
                    visible: root.pending
                    x: 14
                    height: 40
                    font.pixelSize: 13
                    font.letterSpacing: 3
                    text: "•".repeat(root.checkingLength)
                }
                C.Button {
                    id: go
                    x: 225
                    y: 5
                    width: 30
                    height: 30
                    padding: 0
                    enabled: !root.pending
                    readonly property bool lit: field.length > 0 || visualFocus || down || root.pending
                    Accessible.name: root.locked ? "Unlock" : "Sign in"
                    icon.source: "file:///usr/share/tigershell/icons/ui/arrow-right.svg"
                    icon.width: 14
                    icon.height: 14
                    icon.color: lit ? root.accentInk : root.ink
                    background: Rectangle {
                        radius: 7
                        color: go.lit ? root.accent : Qt.alpha("white", .1)
                    }
                    onClicked: root.submit()
                    Keys.onReturnPressed: root.submit()
                }
            }
            Chip {
                visible: root.cooldown > 0
                glyph: "clock"
                text: "Too many tries. Wait " + root.cooldown + (root.cooldown === 1 ? " second." : " seconds.")
                icon.color: root.warning
                palette.buttonText: root.warning
                focusPolicy: Qt.NoFocus
            }
        }
        Chip {
            visible: root.caps && !root.pending && !root.problem && !root.cooldown && !root.confirmed
            anchors.horizontalCenter: parent.horizontalCenter
            glyph: "arrow-fat-line-up"
            icon.color: root.warning
            palette.buttonText: root.warning
            text: "Caps Lock is on"
            focusPolicy: Qt.NoFocus
        }
        Rectangle {
            visible: root.cooldown === 0 && root.hint !== "" && !root.confirmed
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(root.width - 30, message.implicitWidth + 24)
            height: Math.max(28, message.implicitHeight + 10)
            color: root.dark
            radius: 8
            Words {
                id: message
                anchors.centerIn: parent
                width: parent.width - 24
                text: root.hint
                elide: Text.ElideNone
                wrapMode: Text.Wrap
                color: root.pending ? "#a9b7c6" : root.warning
            }
        }
    }
    Row {
        spacing: 6
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 16
        anchors.bottomMargin: 14
        visible: root.awake
        Chip {
            glyph: "keyboard"
            text: root.keyboardLabel
            Accessible.name: "Keyboard layout " + text
            onClicked: {
                if (root.hasLayouts && !root.pending) root.switchLayout()
                root.activate()
            }
        }
        Chip {
            visible: root.hasPower
            glyph: "power"
            Accessible.name: "Power options"
            enabled: !root.pending
            onClicked: root.power()
        }
    }
    Chip {
        visible: root.locked && root.awake && root.messages > 0
        x: 16
        y: root.height - 42
        glyph: "bell"
        text: root.messages + (root.messages === 1 ? " message" : " messages")
              + (root.watchCount ? ", " + root.watchCount + " from Watch" : "")
        focusPolicy: Qt.NoFocus
    }
}
