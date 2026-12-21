pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic as C

Rectangle {
    id: root
    color: config.Surface
    Image {
        anchors.fill: parent
        source: "file://" + config.Background
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }

    // Treat the session file as the identity, even on hosts with both Plasma sessions.
    C.ComboBox {
        id: sessions
        visible: false
        model: sessionModel
        valueRole: "file"
        textRole: "name"
    }
    Instantiator {
        model: userModel
        delegate: QtObject {
            required property string name
            required property string realName
        }
        onObjectAdded: (i, user) => {
            const next = screen.people.slice()
            next.splice(i, 0, {name: user.name, label: user.realName || user.name})
            screen.people = next
        }
        onObjectRemoved: (i, user) => {
            const next = screen.people.slice()
            next.splice(i, 1)
            screen.people = next
        }
    }
    C.ComboBox {
        id: layouts
        visible: false
        model: keyboard.layouts
        textRole: "longName"
        valueRole: "shortName"
        currentIndex: keyboard.currentLayout
    }
    Greeter {
        id: screen
        anchors.fill: parent
        focus: true
        foreground: root.color.r > .5 ? config.Text : "white"
        accent: config.Accent
        accentInk: config.OnAccent
        caps: keyboard.capsLock
        hasPower: sddm.canPowerOff || sddm.canReboot || sddm.canSuspend
        hasLayouts: keyboard.enabled && layouts.count > 1
        keyboardLabel: layoutName(layouts.currentValue, layouts.currentText)
        onPower: powerMenu.open()
        onSwitchLayout: keyboard.currentLayout = (keyboard.currentLayout + 1) % layouts.count
        onEdited: problem = ""
        onSend: (user, response) => {
            const index = sessions.indexOfValue("/usr/share/wayland-sessions/" + config.Session)
            if (index < 0) {
                problem = "Plasma Wayland is unavailable. Check the desktop installation."
                return
            }
            problem = ""
            pending = true
            sddm.login(user, response, index)
        }
    }
    Component.onCompleted: {
        screen.selected = userModel.lastIndex >= 0 && userModel.lastIndex < screen.people.length ? userModel.lastIndex : 0
        screen.activate()
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            screen.pending = false
            screen.problem = "That is not it. Try again."
            screen.activate()
        }
    }
    C.Popup {
        id: powerMenu
        x: root.width - width - 16
        y: root.height - height - 48
        padding: 6
        focus: true
        modal: true
        onClosed: screen.activate()
        background: Rectangle { radius: 10; color: config.Surface }
        contentItem: Column {
            Repeater {
                model: ["Sleep", "Restart", "Shut down"]
                C.Button {
                    id: action
                    required property string modelData
                    required property int index
                    visible: [sddm.canSuspend, sddm.canReboot, sddm.canPowerOff][index]
                    width: 142
                    height: 30
                    text: modelData
                    palette.buttonText: config.Text
                    font.family: "Geist"
                    font.pixelSize: 13
                    background: Rectangle {
                        color: action.hovered || action.visualFocus ? config.Raised : "transparent"
                        radius: 6
                    }
                    onClicked: {
                        screen.clear()
                        powerMenu.close()
                        if (index === 0) sddm.suspend()
                        if (index === 1) sddm.reboot()
                        if (index === 2) sddm.powerOff()
                    }
                }
            }
        }
    }
}
