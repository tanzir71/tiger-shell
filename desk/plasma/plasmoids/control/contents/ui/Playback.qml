pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as K
import org.kde.plasma.private.mpris as Mpris
import "../../../../tigershell" as Tiger

Rectangle {
    id: card
    required property var bridge
    Mpris.Mpris2Model { id: players }
    readonly property var player: players.currentPlayer
    readonly property bool playing: player?.playbackStatus === Mpris.PlaybackStatus.Playing
    readonly property bool browser: /firefox/i.test((player?.desktopEntry || "") + " " + (player?.identity || ""))
    readonly property color ink: bridge.palette.textPrimary || bridge.ink
    readonly property color secondary: bridge.palette.textSecondary || bridge.secondary
    visible: playing || player?.playbackStatus === Mpris.PlaybackStatus.Paused
    implicitHeight: 24 + Math.round(32 * bridge.scale)
    color: bridge.palette.surfaceRaised || bridge.raised
    radius: 12
    RowLayout {
        anchors.fill: parent
        anchors.margins: 12
        anchors.rightMargin: 6
        spacing: 12
        K.Icon {
            source: card.browser ? "firefox-esr" : card.player?.iconName || "multimedia-player"
            Layout.preferredWidth: Math.round(32 * card.bridge.scale)
            Layout.preferredHeight: Layout.preferredWidth
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1
            Tiger.PopupText {
                Layout.fillWidth: true
                bridge: card.bridge
                font.weight: Font.Medium
                text: card.player?.track || "Playing"
            }
            Tiger.PopupText {
                Layout.fillWidth: true
                bridge: card.bridge
                text: card.browser ? "Browser" : card.player?.identity || ""
                pixels: 11
                color: card.secondary
            }
        }
        Row {
            spacing: 0
            Repeater {
                model: ["Previous", "PlayPause", "Next"]
                delegate: Tiger.PopupButton {
                    id: action
                    required property string modelData
                    required property int index
                    bridge: card.bridge
                    width: Math.round(28 * bridge.scale)
                    height: width
                    Accessible.name: index === 1 ? (card.playing ? "Pause" : "Play") : modelData
                    enabled: !!card.player && (index === 0 ? card.player.canGoPrevious : index === 2
                             ? card.player.canGoNext : card.playing ? card.player.canPause : card.player.canPlay)
                    contentItem: Item {
                        K.Icon {
                            anchors.centerIn: parent
                            width: Math.round(16 * card.bridge.scale)
                            height: width
                            color: action.index === 1 ? card.ink : card.secondary
                            isMask: true
                            source: action.index === 1 && card.playing ? "media-playback-pause"
                                : card.bridge.icon(["caret-left", "play-fill", "caret-right"][action.index])
                        }
                    }
                    onClicked: if (card.player) card.player[modelData]()
                }
            }
        }
    }
}
