pragma ComponentBehavior: Bound
import QtQuick
import QtQml as Qml
import QtQuick.Layouts
import QtQuick.Controls.Basic as C
import "kit" as Kit

Kit.Window {
    id: root
    title: "Cover before you share"
    width: Math.min(900, screen.desktopAvailableWidth - 32)
    height: Math.min(470, screen.desktopAvailableHeight - 32)
    minimumWidth: 460
    minimumHeight: 300
    property string ticket: ""
    property var picture: ({})
    property var boxes: []
    property var drawn: []
    property var warnings: []
    property string errorText: ""
    property bool reading: true
    property bool saving: false
    property int revision: 0
    readonly property var places: boxes.concat(drawn)
    readonly property var covered: places.filter(b => b.on !== false)
    readonly property int count: covered.length
    readonly property bool narrow: width < Kit.Theme.grow(640)
    readonly property string summary: reading ? "Reading the picture…"
        : !places.length ? "Nothing found" : count === 1 ? "1 place covered" : count + " places covered"
    readonly property string detail: reading ? "Addresses, emails, names of this stick, and long random words."
        : warnings.length ? (warnings.length === 1 ? "One part was not checked." : "Some parts were not checked.")
        : !places.length ? "That does not mean nothing is there. Drag over what others should not see."
        : "Look once more. It can miss things."

    function clearReview() {
        ++revision
        picture = {}
        boxes = []
        drawn = []
        warnings = []
        errorText = ""
        reading = true
        saving = false
    }
    function present(key) {
        if (ticket !== key) {
            clearReview()
            ticket = key
            refresh()
        }
        show()
        raise()
        requestActivate()
    }
    function refresh() {
        if (!ticket || saving) return
        const generation = ++revision
        Kit.Theme.act("cover", "read", {id: ticket}, data => {
            if (generation !== root.revision || root.saving) return
            if (!data.ok) {
                root.clearReview()
                root.errorText = data.message
                return
            }
            root.picture = data
            root.reading = data.reading
            root.boxes = data.boxes || []
            root.warnings = data.warnings || []
        })
    }
    function switchPlace(index) {
        const own = index >= boxes.length
        const list = (own ? drawn : boxes).slice()
        const i = own ? index - boxes.length : index
        list[i] = Object.assign({}, list[i], {on: list[i].on === false})
        if (own) drawn = list
        else boxes = list
    }
    function removePlace(index) {
        drawn = drawn.filter((b, i) => i !== index - boxes.length)
    }
    // Coordinates are fractions of the painted picture only. Round outwards at both edges.
    function draw(x1, y1, x2, y2) {
        if (!picture.width || saving) return
        const left = Math.max(0, Math.floor(Math.min(x1, x2) * picture.width))
        const top = Math.max(0, Math.floor(Math.min(y1, y2) * picture.height))
        const right = Math.min(picture.width, Math.ceil(Math.max(x1, x2) * picture.width))
        const bottom = Math.min(picture.height, Math.ceil(Math.max(y1, y2) * picture.height))
        if (right <= left || bottom <= top) return
        drawn = drawn.concat([{x: left, y: top, w: right - left, h: bottom - top,
                               label: "Your own", reason: "Drawn by you"}])
    }
    function commit(original) {
        if (reading || saving || !ticket || (!original && !count)) return
        saving = true
        errorText = ""
        const key = ticket
        const masks = covered.map(b => ({x: b.x, y: b.y, w: b.w, h: b.h}))
        Kit.Theme.act("cover", original ? "original" : "save", {id: key, boxes: masks}, result => {
            if (root.ticket !== key) return
            root.saving = false
            if (!result.ok) root.errorText = result.message
            else if (result.next) root.present(result.next)
            else { root.ticket = ""; root.hide() }
        })
    }
    onVisibleChanged: {
        if (visible) return
        if (ticket) Kit.Theme.act("cover", "cancel", {id: ticket})
        ticket = ""
        clearReview()
    }
    Qml.Connections {
        target: desk
        function onChanged(area) { if (area === "cover" && root.visible && !root.saving) root.refresh() }
    }
    component Words: Text {
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
        color: Kit.Theme.textSecondary
        font.family: Kit.Theme.family
        font.pixelSize: Kit.Theme.label
        lineHeight: 1.12
    }
    Rectangle {
        id: canvas
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: panel.left
        color: Kit.Theme.surfaceTerminal
        Image {
            id: photo
            anchors.fill: parent
            anchors.margins: root.narrow ? 8 : 26
            fillMode: Image.PreserveAspectFit
            source: root.picture.url || ""
            cache: false
            smooth: true
            opacity: root.reading ? .42 : 1
            onStatusChanged: if (status === Image.Error) root.errorText = "The preview could not be opened."
        }
        Item {
            id: area
            anchors.centerIn: photo
            width: photo.paintedWidth
            height: photo.paintedHeight
            clip: true
            visible: photo.status === Image.Ready
            readonly property real sx: width / (root.picture.width || 1)
            readonly property real sy: height / (root.picture.height || 1)
            component Box: Rectangle {
                required property var modelData
                x: modelData.x * area.sx
                y: modelData.y * area.sy
                width: modelData.w * area.sx
                height: modelData.h * area.sy
            }
            Repeater {
                model: root.warnings
                Box { color: Qt.alpha(Kit.Theme.stateWarn, .27) }
            }
            Repeater {
                model: root.places
                Box { color: modelData.on === false ? Qt.alpha(Kit.Theme.stateWarn, .33) : "#000000" }
            }
            Rectangle {
                visible: pointer.pressed
                x: Math.min(pointer.startX, pointer.mouseX)
                y: Math.min(pointer.startY, pointer.mouseY)
                width: Math.abs(pointer.startX - pointer.mouseX)
                height: Math.abs(pointer.startY - pointer.mouseY)
                color: "black"
            }
            MouseArea {
                id: pointer
                anchors.fill: parent
                enabled: !root.saving
                cursorShape: Qt.CrossCursor
                property real startX: 0
                property real startY: 0
                onPressed: event => { startX = event.x; startY = event.y }
                onReleased: event => {
                    if (Math.abs(event.x - startX) >= 2 && Math.abs(event.y - startY) >= 2) {
                        root.draw(startX / width, startY / height, event.x / width, event.y / height)
                        return
                    }
                    const x = event.x / area.sx, y = event.y / area.sy
                    for (let i = root.places.length - 1; i >= 0; --i) {
                        const b = root.places[i]
                        if (x >= b.x && x < b.x + b.w && y >= b.y && y < b.y + b.h) {
                            if (i >= root.boxes.length) root.removePlace(i)
                            else root.switchPlace(i)
                            return
                        }
                    }
                }
            }
        }
    }
    Rectangle {
        id: panel
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        width: Math.min(root.width * .52, Kit.Theme.grow(282))
        color: Kit.Theme.surfaceSidebar
        ColumnLayout {
            anchors.fill: parent
            anchors.leftMargin: root.narrow ? 10 : 22
            anchors.rightMargin: root.narrow ? 10 : 18
            anchors.topMargin: 16
            anchors.bottomMargin: 13
            spacing: 6
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.minimumHeight: 20
                contentWidth: width
                contentHeight: controls.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                C.ScrollBar.vertical: Kit.ScrollBar {}
                ColumnLayout {
                    id: controls
                    width: parent.width
                    spacing: 3
                    Words {
                        text: root.summary
                        color: Kit.Theme.textPrimary
                        font.pixelSize: Kit.Theme.section
                        font.weight: Font.DemiBold
                    }
                    Words { text: root.detail; Layout.bottomMargin: 8 }
                    Repeater {
                        model: root.places
                        Item {
                            id: row
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            Layout.minimumHeight: Kit.Theme.grow(37)
                            implicitHeight: line.implicitHeight
                            HoverHandler { id: hover }
                            Rectangle {
                                anchors.fill: parent
                                anchors.leftMargin: -8; anchors.rightMargin: -8
                                anchors.topMargin: -1; anchors.bottomMargin: -2
                                radius: 6
                                visible: hover.hovered
                                color: Kit.Theme.surfaceHover
                            }
                            enabled: !root.saving
                            RowLayout {
                                id: line
                                anchors.fill: parent
                                spacing: 5
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                    spacing: 1
                                    Words {
                                        text: row.modelData.label
                                        color: Kit.Theme.textPrimary
                                        font.family: Kit.Theme.mono
                                    }
                                    Words { text: row.modelData.reason; font.pixelSize: Kit.Theme.caption }
                                }
                                Kit.Switch {
                                    checked: row.modelData.on !== false
                                    Accessible.name: "Cover " + row.modelData.label
                                    onAsked: root.switchPlace(row.index)
                                }
                            }
                        }
                    }
                    RowLayout {
                        visible: root.warnings.length > 0
                        Layout.fillWidth: true
                        Layout.topMargin: 6
                        Kit.Icon { name: "warning"; tint: Kit.Theme.stateWarn; Layout.alignment: Qt.AlignTop }
                        Words {
                            text: "The words in the marked area were too small or unclear. Check it yourself."
                            color: Kit.Theme.stateWarn
                        }
                    }
                    Words {
                        visible: root.picture.remaining > 1
                        text: root.picture.remaining + " pictures left. Nothing has been sent."
                    }
                }
            }
            Words { visible: !!root.errorText; text: root.errorText; color: Kit.Theme.stateWarn }
            Kit.Button {
                text: "Save a covered copy"
                kind: "primary"
                enabled: !root.reading && !root.saving && root.count > 0 && area.visible
                working: root.saving
                verb: "Saving…"
                onClicked: root.commit(false)
            }
            Kit.Button {
                visible: !!root.picture.sharing && !root.reading && !root.count && area.visible
                enabled: !root.saving
                text: "Use original with all details"
                onClicked: root.commit(true)
            }
            Words {
                font.pixelSize: Kit.Theme.caption
                text: root.picture.sharing ? "Your original stays as it is. Choose Send separately."
                    : "The picture you took stays as it is, in Captures."
            }
        }
    }
}
