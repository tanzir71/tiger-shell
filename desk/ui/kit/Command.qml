import QtQuick
import QtQuick.Controls.Basic as C

C.AbstractButton {
    id: root
    property string line: ""
    property bool copied: false
    readonly property string formatted: format(line, Theme.codeCommand, Theme.codeFlag, Theme.codeValue)
    implicitWidth: Math.min(520, output.implicitWidth + 24)
    implicitHeight: output.contentHeight + 20
    focusPolicy: Qt.StrongFocus
    padding: 10
    hoverEnabled: true
    Accessible.name: "Copy command: " + line
    C.ToolTip.visible: hovered || visualFocus
    C.ToolTip.text: copied ? "Copied" : "Copy command"
    Keys.onReturnPressed: click()
    onClicked: {
        desk.copy(line)
        copied = true
        reset.restart()
    }
    Timer { id: reset; interval: 1600; onTriggered: root.copied = false }
    function format(line, program, flag, value) {
        let first = true
        const chunks = line.match(/\s+|(?:[^\s"'\\]+|\\.|"(?:\\.|[^"\\])*"|'[^']*')+|./g) || []
        return chunks.map(function(word) {
            if (/^\s+$/.test(word)) return word.replace(/\n/g, "<br>").replace(/ /g, "&nbsp;")
            const ink = first ? program : word.startsWith("-") ? flag : value
            first = false
            const safe = word.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
            return "<font color=\"" + ink + "\">" + safe + "</font>"
        }).join("")
    }
    background: Rectangle { radius: 6; color: root.visualFocus ? Theme.accentSoft : Theme.surfaceTerminal }
    contentItem: Text {
        id: output
        font.family: Theme.mono
        font.pixelSize: Theme.label
        textFormat: Text.StyledText
        wrapMode: Text.Wrap
        text: root.formatted
        verticalAlignment: Text.AlignVCenter
    }
}
