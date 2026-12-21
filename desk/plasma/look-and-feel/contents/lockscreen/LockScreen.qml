pragma ComponentBehavior: Bound

import QtQuick
import org.kde.plasma.private.keyboardindicator as KeysState
import org.kde.plasma.workspace.components as Workspace
import org.kde.plasma.private.sessions
import org.kde.notificationmanager as Notices

Item {
    id: root
    implicitWidth: 800
    implicitHeight: 600
    property bool viewVisible: false
    property bool debug: false
    property string notification: ""
    signal clearPassword()
    signal notificationRepeated()
    onClearPassword: screen.clear()
    onViewVisibleChanged: if (!viewVisible) screen.rest()

    SystemPalette { id: colours }
    KeysState.KeyState { id: capsKey; key: Qt.Key_CapsLock }
    Workspace.KeyboardLayoutSwitcher { id: layout; visible: false }
    SessionManagement { id: session }
    Connections {
        target: session
        function onAboutToSuspend() { screen.rest() }
    }

    // Plasma keeps the server. Only counts reach the screen.
    Notices.WatchedNotificationsModel { id: notices }
    Instantiator {
        id: totals
        model: notices
        delegate: QtObject {
            required property string desktopEntry
            required property string applicationName
            readonly property bool watch: desktopEntry === "io.github.tanzir71.tigershell.watch"
                                          || applicationName === "Watch"
        }
        onObjectAdded: (i, item) => { if (item.watch) screen.watchCount++ }
        onObjectRemoved: (i, item) => { if (item && item.watch) screen.watchCount-- }
    }

    Greeter {
        id: screen
        anchors.fill: parent
        focus: true
        locked: true
        people: [{name: kscreenlocker_userName, label: kscreenlocker_userName}]
        caps: capsKey.locked
        foreground: colours.window.r > .5 ? colours.windowText : "white"
        accent: colours.highlight
        accentInk: colours.highlightedText
        hasLayouts: layout.hasMultipleKeyboardLayouts
        keyboardLabel: layoutName(layout.layoutNames.shortName, layout.layoutNames.longName)
        messages: totals.count
        onSwitchLayout: layout.keyboardLayout.switchToNextLayout()
        onEdited: problem = ""
        onAwakeChanged: {
            if (awake) {
                Window.window.requestActivate()
                if (!retry.running && !cooldown) authenticator.startAuthenticating()
            }
        }
        onSend: (user, response) => {
            if (confirmed && authenticator.unlocked) {
                Qt.quit()
                return
            }
            if (retry.running || !authenticator.hadPrompt || authenticator.busy) return
            pending = true
            authenticator.respond(response)
        }
    }

    Timer {
        id: retry
        interval: 3000
        onTriggered: {
            if (screen.awake && !screen.cooldown) authenticator.startAuthenticating()
        }
    }
    Timer {
        interval: 1000
        repeat: true
        running: screen.cooldown > 0
        onTriggered: {
            if (--screen.cooldown === 0) {
                screen.clear()
                if (screen.awake) {
                    authenticator.startAuthenticating()
                    screen.activate()
                }
            }
        }
    }
    Connections {
        target: authenticator
        function onSucceeded() {
            if (!authenticator.unlocked) return
            screen.clear()
            if (authenticator.hadPrompt) Qt.quit()
            else {
                // Match the native greeter's explicit confirmation for passwordless accounts.
                screen.confirmed = true
                screen.pending = false
                screen.activate()
            }
        }
        function onFailed(kind) {
            if (kind !== 0) return
            screen.clear()
            screen.pending = false
            // PAM announces a longer delay just before it signals failure.
            screen.problem = screen.cooldown ? "" : "That is not it. Try again."
            if (!screen.cooldown) retry.restart()
            if (screen.awake) screen.activate()
        }
        function onLoginFailedDelayStarted(kind, source, microseconds) {
            if (kind !== 0 || microseconds <= 3000000) return
            retry.stop()
            screen.clear()
            screen.pending = false
            screen.cooldown = Math.ceil(microseconds / 1000000)
        }
        function onPromptForSecretChanged() {
            screen.pending = false
            const label = authenticator.promptForSecret.trim()
            screen.prompt = !label || /^password:?$/i.test(label) ? "Passphrase" : label
            if (screen.awake) screen.activate()
        }
        function onPromptChanged() {
            screen.pending = false
            screen.prompt = authenticator.prompt.trim() || "Passphrase"
            if (screen.awake) screen.activate()
        }
    }
}
