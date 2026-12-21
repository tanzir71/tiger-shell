function reopenAfterTheme(removed) {
    // Only these two applications need a restart hint. Never send a window inventory.
    const apps = [];
    for (const w of workspace.windowList()) {
        if (w === removed || !w.normalWindow) continue;
        const name = (String(w.resourceClass) + " " + String(w.desktopFileName)).toLowerCase();
        if (name.includes("wireshark")) apps.push("Wireshark");
        if (name.includes("burpsuite") || name.includes("burp-suite")) apps.push("Burp Suite");
    }
    return apps;
}
function report(window) {
    const info = window ? {
        window: String(window.internalId),
        desktop: !!window.desktopWindow,
        modal: !!window.modal,
        fullScreen: !!window.fullScreen,
        unresponsive: !!window.unresponsive,
        // Layer-shell panels can carry the interpreter's class and no desktop file.
        panel: !!window.skipTaskbar && !window.caption && !window.desktopFileName,
        resourceClass: String(window.resourceClass),
        title: String(window.caption),
        pid: Math.max(0, Number(window.pid) || 0)
    } : {resourceClass: "", title: "", pid: 0};
    info.reopen = reopenAfterTheme(null);
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "front", "changed",
             JSON.stringify(info));
}
let active = null;
function notes(action) {
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "notes", action, "{}");
}
registerShortcut("Tiger Shell Keep", "Keep in notes", "Meta+N", function () { notes("keep"); });
registerShortcut("Tiger Shell Open Sheet", "Open sheet in Slate", "Meta+Shift+N", function () { notes("open"); });
function titleChanged() {
    if (active === workspace.activeWindow) report(active);
}
function changed(window) {
    if (active && active.captionChanged) active.captionChanged.disconnect(titleChanged);
    if (active && active.unresponsiveChanged) active.unresponsiveChanged.disconnect(titleChanged);
    if (active && active.fullScreenChanged) active.fullScreenChanged.disconnect(titleChanged);
    active = window;
    if (active && active.captionChanged) active.captionChanged.connect(titleChanged);
    if (active && active.unresponsiveChanged) active.unresponsiveChanged.connect(titleChanged);
    if (active && active.fullScreenChanged) active.fullScreenChanged.connect(titleChanged);
    report(active);
}
workspace.windowActivated.connect(changed);
// Leave the binding empty until the person opts in. Get the current pointer
// only on activation. Moving the mouse does not send the service any data.
registerShortcut("Tiger Shell Shortcut at Pointer", "Open Shortcut at the pointer", "", function () {
    const p = workspace.cursorPos;
    const r = workspace.activeScreen.geometry;
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "front", "point",
             JSON.stringify({x: Math.round(p.x - r.x), y: Math.round(p.y - r.y)}));
});
// A single Dolphin process can own several open windows. Forget the selection of only the one removed.
workspace.windowRemoved.connect(function (window) {
    if (!window.normalWindow && !window.modal) return;
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "front", "closed",
             JSON.stringify({window: String(window.internalId), reopen: reopenAfterTheme(window)}));
});
changed(workspace.activeWindow);

// Plasma offers fixed screen corners for notifications. Keep its own windows,
// actions and timers, moving only those beside an open Control Centre.
const noticeWindows = [];
let controlCentre = null;
function placeNotices() {
    if (!controlCentre) return;
    const panel = controlCentre.frameGeometry;
    const screen = controlCentre.output.geometry;
    let y = panel.y;
    for (const notice of noticeWindows) {
        if (notice.output !== controlCentre.output) continue;
        const f = notice.frameGeometry;
        const x = panel.x - f.width - 8;
        if (x < screen.x || y + f.height > screen.y + screen.height) continue;
        if (x !== f.x || y !== f.y) {
            notice.frameGeometry = {x: x, y: y, width: f.width, height: f.height};
        }
        y += f.height + 8;
    }
}
function watchPopup(window) {
    if (window.resourceClass === "io.github.tanzir71.tigershell.ui" &&
            (window.caption === "Pair a phone" || window.caption === "Watch")) {
        // Wayland preserves the old top-left corner as the window grows to show details.
        // Move it only when the larger view would extend off this output.
        // The QRectF exposed by KWin is live. Save values, not the rectangle.
        let width = window.frameGeometry.width;
        let height = window.frameGeometry.height;
        window.frameGeometryChanged.connect(function () {
            const f = window.frameGeometry;
            const grew = f.width > width || f.height > height;
            width = f.width;
            height = f.height;
            if (!grew || window.move || window.resize || window.fullScreen || window.maximizeMode) return;
            const area = workspace.clientArea(KWin.MaximizeArea, window);
            const x = Math.max(area.x, Math.min(f.x, area.x + area.width - f.width));
            const y = Math.max(area.y, Math.min(f.y, area.y + area.height - f.height));
            if (x !== f.x || y !== f.y)
                window.frameGeometry = {x: x, y: y, width: f.width, height: f.height};
        });
        return;
    }
    if (window.resourceClass !== "org.kde.plasmashell" || !window.skipTaskbar) return;
    if (window.notification || window.criticalNotification) noticeWindows.push(window);
    else if (window.caption === "Tiger Shell Control Centre") controlCentre = window;
    else return;
    window.frameGeometryChanged.connect(placeNotices);
    placeNotices();
}
workspace.windowAdded.connect(watchPopup);
workspace.windowRemoved.connect(function (window) {
    const index = noticeWindows.indexOf(window);
    if (window === controlCentre) {
        const panel = controlCentre.frameGeometry;
        controlCentre = null;
        for (const notice of noticeWindows) {
            if (notice.output !== window.output) continue;
            const f = notice.frameGeometry;
            if (f.x + f.width + 8 === panel.x)
                notice.frameGeometry = {x: panel.x + panel.width - f.width, y: f.y, width: f.width, height: f.height};
        }
    } else if (index !== -1) {
        noticeWindows.splice(index, 1);
        placeNotices();
    }
});
workspace.windowList().forEach(watchPopup);
