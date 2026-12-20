pragma ComponentBehavior: Bound
import QtQuick
import QtQml.Models
import "file:///usr/share/plasma/tigershell" as Tiger
import org.kde.kwin as KWin
import org.kde.kirigami as K
import org.kde.plasma.core as PlasmaCore

KWin.TabBoxSwitcher {
    id: box
    // Keep the compositor's ordering, modifier grab and selected window.
    Instantiator {
        active: box.visible
        delegate: PlasmaCore.Dialog {
            location: PlasmaCore.Types.Floating
            visible: true
            flags: Qt.Popup | Qt.X11BypassWindowManagerHint
            backgroundHints: PlasmaCore.Dialog.NoBackground
            x: Math.round(box.screenGeometry.x + (box.screenGeometry.width - sheet.width) / 2)
            y: Math.round(box.screenGeometry.y + (box.screenGeometry.height - sheet.height) / 2)
            mainItem: Rectangle {
                id: sheet
                focus: true
                clip: true
                Tiger.Desk { id: desk }
                readonly property real factor: desk.scale
                readonly property int columns: Math.max(1, Math.min(6, grid.count,
                    Math.floor((box.screenGeometry.width - 98) / grid.cellWidth)))
                readonly property int rows: Math.min(2, Math.ceil(grid.count / columns))
                readonly property bool one: grid.count === 1
                readonly property int maxWidth: box.screenGeometry.width - 80
                readonly property color ink: desk.palette.textPrimary || K.Theme.textColor
                readonly property color chosen: desk.palette.accentSoft || desk.chosen
                color: desk.palette.surfaceMenu || K.Theme.backgroundColor
                radius: one ? 14 : 18
                width: Math.min(maxWidth, one ? Math.ceil(single.implicitWidth) + 32 : 18 + columns * grid.cellWidth)
                height: one ? Math.round(46 * factor) : 18 + rows * grid.cellHeight
                visible: grid.count > 0

                function label(caption, only) {
                    const raw = String(caption || "").trim()
                    if (only && /Konsole$/.test(raw)) return "Terminal"
                    return raw.replace(/\s+[—–-]\s+(Konsole|Dolphin|Mozilla Firefox|Firefox ESR|Kate)$/, "")
                              .replace(/^Konsole$/, "Terminal")
                }
                component AppIcon: Item {
                    property alias source: pictogram.source
                    width: Math.round(22 * sheet.factor)
                    height: width
                    K.Icon {
                        id: pictogram
                        anchors.centerIn: parent
                        // Ask for the application artwork, not its small toolbar glyph.
                        width: 32
                        height: width
                        scale: parent.width / width
                    }
                }
                Row {
                    id: single
                    anchors.centerIn: parent
                    spacing: 10
                    visible: sheet.one
                    AppIcon {
                        source: grid.currentItem?.model.icon || "application-x-executable"
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        font.family: "Geist"
                        font.pixelSize: Math.round(12 * sheet.factor)
                        color: sheet.ink
                        text: "Only " + sheet.label(grid.currentItem?.model.caption, true) + " is open"
                        textFormat: Text.PlainText
                        width: Math.min(implicitWidth, sheet.maxWidth - 32 - single.spacing - Math.round(22 * sheet.factor))
                        elide: Text.ElideRight
                    }
                }
                GridView {
                    id: grid
                    x: 10
                    y: 10
                    width: sheet.columns * cellWidth
                    height: sheet.rows * cellHeight
                    cellWidth: Math.round(190 * sheet.factor)
                    cellHeight: Math.round(158 * sheet.factor)
                    visible: !sheet.one
                    clip: true
                    model: box.model
                    currentIndex: box.currentIndex
                    boundsBehavior: Flickable.StopAtBounds
                    highlightMoveDuration: 0
                    onCurrentIndexChanged: if (currentIndex >= 0) positionViewAtIndex(currentIndex, GridView.Contain)
                    delegate: Rectangle {
                        id: tile
                        required property int index
                        required property var model
                        width: grid.cellWidth - 2
                        height: grid.cellHeight - 2
                        radius: 12
                        color: GridView.isCurrentItem ? sheet.chosen :
                               pointer.containsMouse ? Qt.alpha(sheet.ink, .07) : "transparent"
                        Accessible.role: Accessible.ListItem
                        Accessible.name: model.caption
                        Accessible.selected: GridView.isCurrentItem
                        Accessible.onPressAction: box.model.activate(index)
                        Rectangle {
                            id: preview
                            x: 10; y: 10
                            width: parent.width - 20
                            height: parent.height - 29 - app.height
                            radius: 8
                            color: desk.palette.lineStrong || Qt.alpha(sheet.ink, .18)
                            KWin.WindowThumbnail {
                                anchors.fill: parent
                                anchors.margins: 10
                                wId: tile.model.windowId
                            }
                            K.Icon {
                                anchors.centerIn: parent
                                visible: GraphicsInfo.api === GraphicsInfo.Software
                                width: Math.round(40 * sheet.factor)
                                height: width
                                source: tile.model.icon
                            }
                        }
                        AppIcon {
                            id: app
                            x: 10
                            y: preview.y + preview.height + 9
                            source: tile.model.icon
                        }
                        Text {
                            x: app.x + app.width + 8
                            width: parent.width - x - 10
                            anchors.verticalCenter: app.verticalCenter
                            text: sheet.label(tile.model.caption, false)
                            textFormat: Text.PlainText
                            font.family: "Geist"
                            font.pixelSize: Math.round(12 * sheet.factor)
                            font.weight: Font.Medium
                            color: sheet.ink
                            elide: Text.ElideRight
                        }
                        MouseArea {
                            id: pointer
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: box.model.activate(tile.index)
                        }
                    }
                }
                Keys.onPressed: event => {
                    const delta = ({[Qt.Key_Left]: -1, [Qt.Key_Right]: 1, [Qt.Key_Up]: -sheet.columns,
                                    [Qt.Key_Down]: sheet.columns})[event.key]
                    if (delta && grid.count) {
                        box.currentIndex = (box.currentIndex + delta + grid.count) % grid.count
                        event.accepted = true
                    }
                }
            }
        }
    }
}
