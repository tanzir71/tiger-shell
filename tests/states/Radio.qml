// Only the isolated R23 harness uses these two local, inert rows.
import QtQuick
Item {
    property bool available: true
    property bool powered: true
    property string problem: ""
    property var devices: []
    function toggle() { powered = !powered }
    function connectDevice(row) {}
    function discover(wanted) {
        devices = wanted ? [{name: "Sony WH-1000XM5", id: "test-a", type: "Headphones", paired: false},
                            {name: "Logitech K380", id: "test-b", type: "Keyboard", paired: false}] : []
    }
}
