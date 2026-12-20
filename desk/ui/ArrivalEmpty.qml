pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import "kit" as Kit

Item {
    id: root
    required property bool needsPhone
    signal proceed()
    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width, 400 * Kit.Theme.scale)
        spacing: 2
        Kit.Icon {
            Layout.alignment: Qt.AlignHCenter
            Layout.bottomMargin: 8
            edge: 22
            name: root.needsPhone ? "device-mobile" : "tray"
            tint: Kit.Theme.textTertiary
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.body
            font.weight: Font.Medium
            color: Kit.Theme.textPrimary
            text: root.needsPhone ? "Rules work between this stick and a phone" : "Nothing has landed yet"
        }
        Text {
            Layout.fillWidth: true
            font.family: Kit.Theme.family
            font.pixelSize: Kit.Theme.label
            color: Kit.Theme.textSecondary
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: root.needsPhone ? "Pair a phone first. Downloads still show up here without one." :
                  "Downloads, captures and files from the phone show up here, newest first."
        }
        Kit.Button {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 10
            text: root.needsPhone ? "Pair a phone" : "Open Downloads"
            onClicked: root.proceed()
        }
    }
}
