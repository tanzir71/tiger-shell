// Only installed for R23 in the disposable desk. No access to a radio or real passwords.
import QtQuick

Item {
    id: fixture
    required property var bridge
    property bool available: true
    property bool powered: true
    property bool wired: false
    property bool blocked: false
    property bool portal: false
    property var rows: []
    property var attempt: null
    signal finished(string problem)
    property int tries: 0
    function loadCase() {
        bridge.state("panel", answer => {
            if (!answer.testRows) return
            tries = 0
            portal = !!answer.portal
            powered = !answer.off
            rows = answer.testRows.map((r, i) => Object.assign({id: "test" + i, secured: !r.open}, r))
            const button = bridge.parent
            console.warn("WIFI_BUTTON", Math.round(button.mapToGlobal(button.width / 2, 0).x))
        })
    }
    Connections {
        target: fixture.bridge
        function onChanged(area) { if (area === "panel") fixture.loadCase() }
    }
    function toggle() { powered = !powered }
    function leave(row) {}
    function hidden(name, password) { finished("No adapter in this test.") }
    function join(row, password) {
        if (++tries === 1) finished("That password is not right. Check capitals.")
        else attempt = row
    }
    function stop() { attempt = null; finished("") }
}
