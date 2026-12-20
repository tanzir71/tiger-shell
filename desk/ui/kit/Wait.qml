import QtQuick
import QtQuick.Layouts

// The one clock for every wait (R19.8). Under 0.2 s nothing shows. Up to 1 s the pressed button says its
// verb (Button.qml: working and verb). After 1 s a line of words where the result will be, and flat tiles
// when the shape is known. After 5 s how long, if known, and Stop when stopping is safe. After 10 s what may
// be in the way, and one thing to try. Nothing spins, nothing shimmers, no percentage that stands still.
ColumnLayout {
    id: root
    property bool running: false
    // The line where the result will be: "Looking up the tools".
    property string doing: ""
    // How long it usually takes, in seconds. 0 when nobody knows.
    property int usual: 0
    property bool stoppable: false
    property string blocker: ""
    property string fix: ""
    property int tiles: 0
    property int tileHeight: 42
    property int columns: 1
    signal stopped()
    signal fixed()
    // 0 under 0.2 s, 1 up to 1 s, 2 up to 5 s, 3 up to 10 s, 4 after.
    property int stage: 0
    property double began: 0
    spacing: 10
    visible: running && stage >= 2
    onRunningChanged: {
        began = Date.now()
        stage = 0
    }
    Timer {
        interval: 100
        repeat: true
        running: root.running && root.stage < 4
        onTriggered: {
            const seconds = (Date.now() - root.began) / 1000
            root.stage = seconds < .2 ? 0 : seconds < 1 ? 1 : seconds < 5 ? 2 : seconds < 10 ? 3 : 4
        }
    }
    Text {
        Layout.fillWidth: true
        text: root.doing + "…"
        textFormat: Text.PlainText
        font.family: Theme.family
        font.pixelSize: Theme.label
        color: Theme.textSecondary
        wrapMode: Text.Wrap
    }
    GridLayout {
        Layout.fillWidth: true
        visible: root.tiles > 0
        columns: root.columns
        columnSpacing: 10
        rowSpacing: 10
        Repeater {
            model: root.tiles
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                Layout.preferredHeight: root.tileHeight
                radius: 10
                color: Theme.surfaceRaised
            }
        }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: root.stage >= 3 && (root.usual > 0 || root.stoppable)
        spacing: 10
        Text {
            Layout.fillWidth: true
            text: root.usual > 0 ? "This usually takes about " + root.usual + " seconds." : "This is taking longer than usual."
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.label
            color: Theme.textSecondary
            wrapMode: Text.Wrap
        }
        Button {
            visible: root.stoppable
            text: "Stop"
            onClicked: root.stopped()
        }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: root.stage >= 4 && root.blocker.length > 0
        spacing: 10
        Text {
            Layout.fillWidth: true
            text: root.blocker
            textFormat: Text.PlainText
            font.family: Theme.family
            font.pixelSize: Theme.label
            color: Theme.textPrimary
            wrapMode: Text.Wrap
        }
        Button {
            visible: root.fix.length > 0
            text: root.fix
            onClicked: root.fixed()
        }
    }
}
