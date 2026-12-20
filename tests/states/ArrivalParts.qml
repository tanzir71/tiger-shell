pragma ComponentBehavior: Bound

import QtQuick
import "../../desk/ui" as Desk
import "../../desk/ui/kit" as Kit

// R11's close-ups exercise the same delegates that run inside Phone.
Window {
    id: root
    title: "Arrival parts"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    width: 644
    height: 200
    property int page: 0
    property var dataSet: ({})
    function showPart(number) {
        page = 0
        Kit.Theme.call("State", ["arrivals"], data => {
            dataSet = data
            page = number
        })
    }
    Rectangle {
        anchors.fill: parent
        color: Kit.Theme.surfaceWindow
        radius: 12
        Loader {
            x: 18; y: 16
            width: parent.width - 36
            active: root.page !== 0
            sourceComponent: root.page === 19 || root.page <= 13 ? cards :
                root.page < 16 ? editor : root.page === 16 ? rules : empty
        }
    }
    Component {
        id: cards
        Column {
            spacing: 10
            Repeater {
                model: root.dataSet.items.slice(0, root.page === 19 ? 2 : 1)
                delegate: Desk.ArrivalRow {
                    required property var modelData
                    required property int index
                    width: parent.width
                    row: modelData
                    confirming: root.page === 8
                    phoneName: "Tanzir’s phone"
                    expanded: root.page >= 10 && index === 0
                }
            }
        }
    }
    Component {
        id: editor
        Desk.ArrivalRule {
            kinds: root.dataSet.kinds
            rules: root.page === 15 ? root.dataSet.rules : []
            Component.onCompleted: if (root.page === 15) {
                kind = "a photo"
                outcome = "do nothing"
                editing = true
            }
        }
    }
    Component {
        id: rules
        Desk.ArrivalRules {
            kinds: root.dataSet.kinds
            rules: [{when:"a photo", lands:"phone", do:"keep a copy on the stick"},
                    {when:"a PDF", lands:"stick", do:"ask me"},
                    {when:"a file", lands:"phone", do:"do nothing", enabled:false}]
        }
    }
    Component {
        id: empty
        Desk.ArrivalEmpty { height: root.height - 32; needsPhone: root.page === 17 }
    }
}
