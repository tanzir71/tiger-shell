pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic as Controls

Rectangle {
    id: root
    color: config.Surface
    property date now: new Date()
    property bool signingIn: false
    property string failure: ""
    // Body text 13 and the date 15 at the default font, as 6.2; larger with a larger font.
    readonly property int size: Math.max(13, Math.round(metrics.height * 0.75))
    FontMetrics { id: metrics; font.family: "Geist" }
    Timer {
        interval: Math.max(1000, (60 - root.now.getSeconds()) * 1000)
        running: true
        repeat: true
        onTriggered: root.now = new Date()
    }
    Image {
        anchors.fill: parent
        source: "file://" + config.Background
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    function login() {
        if (signingIn) return
        if (!account.editText.trim()) {
            failure = "Enter your user name."
            account.forceActiveFocus()
            return
        }
        if (session.currentIndex < 0) {
            failure = "Choose a desktop session."
            session.forceActiveFocus()
            return
        }
        failure = ""
        signingIn = true
        sddm.login(account.editText.trim(), passphrase.text, session.currentIndex)
        passphrase.clear()
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            root.signingIn = false
            root.failure = "Sign-in failed. Check your name, keyboard and passphrase."
            passphrase.forceActiveFocus()
        }
    }
    Component.onCompleted: {
        const plasma = session.indexOfValue(config.Session)
        session.currentIndex = plasma >= 0 ? plasma : sessionModel.lastIndex
        if (account.editText.length) passphrase.forceActiveFocus()
        else account.forceActiveFocus()
    }

    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height * 0.13
        spacing: -8
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatTime(root.now, "HH:mm")
            color: config.Text
            font.family: "Geist"
            font.pixelSize: Math.round(Math.min(64, root.height * 0.08))
            font.weight: Font.DemiBold
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Qt.formatDate(root.now, "dddd d MMMM")
            color: config.Text
            font.family: "Geist"
            font.pixelSize: root.size + 2
            font.weight: Font.DemiBold
        }
    }
    component Choice: Controls.ComboBox {
        id: choice
        focusPolicy: Qt.StrongFocus
        font.family: "Geist"
        font.pixelSize: root.size
        implicitHeight: Math.max(32, root.size + 16)
        palette.buttonText: config.Text
        palette.text: config.Text
        palette.windowText: config.Text
        palette.base: config.Surface
        palette.window: config.Surface
        palette.button: config.Raised
        palette.highlight: config.Accent
        palette.highlightedText: config.OnAccent
        indicator: Canvas {
            x: choice.width - width - 10
            y: (choice.height - height) / 2
            width: 8
            height: 5
            onPaint: {
                const g = getContext("2d")
                g.clearRect(0, 0, width, height)
                g.strokeStyle = config.Secondary
                g.lineWidth = 1.5
                g.beginPath()
                g.moveTo(.75, .75)
                g.lineTo(width / 2, height - .75)
                g.lineTo(width - .75, .75)
                g.stroke()
            }
        }
        background: Rectangle {
            radius: 6
            color: choice.activeFocus ? config.Raised : config.Surface
            Rectangle {
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width - 12
                height: 2
                visible: choice.activeFocus
                color: config.Accent
            }
        }
    }

    ColumnLayout {
        width: Math.min(root.width - 48, Math.max(300, root.size * 21))
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.max(root.height * 0.35, Math.min(root.height * 0.81 - field.height - (account.visible ? account.height + 8 : 0),
                                              root.height - height - choices.height - 44))
        spacing: 8
        enabled: !root.signingIn
        // One person on the stick: their name goes in the field, so the screen shows one field as 6.2.
        Choice {
            id: account
            Layout.fillWidth: true
            visible: userModel.count !== 1
            Accessible.name: "User name"
            model: userModel
            textRole: "name"
            editable: true
            currentIndex: userModel.lastIndex
            onAccepted: passphrase.forceActiveFocus()
            KeyNavigation.tab: passphrase
        }
        Rectangle {
            id: field
            Layout.fillWidth: true
            implicitHeight: Math.max(42, root.size + 24)
            color: config.Surface
            radius: 10
            Controls.TextField {
                id: passphrase
                anchors.left: parent.left
                anchors.right: enter.left
                anchors.verticalCenter: parent.verticalCenter
                leftPadding: 14
                placeholderText: account.visible || !account.editText ? "Passphrase" : "Passphrase for " + account.editText
                Accessible.name: placeholderText
                placeholderTextColor: config.Secondary
                color: config.Text
                font.family: "Geist"
                font.pixelSize: root.size
                background: null
                echoMode: TextInput.Password
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhNoPredictiveText | Qt.ImhSensitiveData
                onAccepted: root.login()
                onTextEdited: root.failure = ""
                Keys.onEscapePressed: clear()
                KeyNavigation.tab: enter
            }
            Controls.Button {
                id: enter
                anchors.right: parent.right
                anchors.rightMargin: 6
                anchors.verticalCenter: parent.verticalCenter
                width: parent.height - 12
                height: width
                focusPolicy: Qt.StrongFocus
                Accessible.name: "Sign in"
                icon.source: "file:///usr/share/tigershell/icons/ui/arrow-right.svg"
                icon.width: 16
                icon.height: 16
                icon.color: activeFocus || down ? config.OnAccent : config.Text
                background: Rectangle {
                    radius: 6
                    color: enter.activeFocus || enter.down ? config.Accent : config.Raised
                }
                onClicked: root.login()
                Keys.onReturnPressed: root.login()
                KeyNavigation.tab: session
            }
        }
        Controls.Label {
            Layout.fillWidth: true
            visible: text.length > 0
            padding: 8
            horizontalAlignment: Text.AlignHCenter
            color: config.Warning
            font.family: "Geist"
            font.pixelSize: root.size
            text: [keyboard.capsLock ? "Caps Lock is on." : "", root.failure].filter(Boolean).join(" ")
            wrapMode: Text.WordWrap
            background: Rectangle { color: config.Surface; radius: 6 }
        }
    }
    RowLayout {
        id: choices
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.margins: 20
        spacing: 8
        enabled: !root.signingIn
        Choice {
            id: session
            Layout.preferredWidth: Math.min(root.width * 0.43, root.size * 15)
            Accessible.name: "Desktop session"
            model: sessionModel
            textRole: "name"
            valueRole: "file"
            KeyNavigation.tab: layout.visible ? layout : account.visible ? account : passphrase
        }
        Choice {
            id: layout
            Layout.preferredWidth: Math.min(root.width * 0.43, root.size * 14)
            Accessible.name: "Keyboard layout"
            model: keyboard.layouts
            visible: count > 0
            enabled: keyboard.enabled
            textRole: "longName"
            currentIndex: keyboard.currentLayout
            onActivated: index => keyboard.currentLayout = index
            KeyNavigation.tab: account.visible ? account : passphrase
        }
    }
}
