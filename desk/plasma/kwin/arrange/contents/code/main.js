// KWin owns the windows. Keep positions only for the lifetime of this script.
const snapshots = new Map();
const gap = 10;

function rect(x, y, width, height) {
    return {x: x, y: y, width: width, height: height};
}

function slots(area, count) {
    const x = area.x + gap;
    const y = area.y + gap;
    const width = area.width - 2 * gap;
    const height = area.height - 2 * gap;
    const left = Math.floor((width - gap) / 2);
    const top = Math.floor((height - gap) / 2);
    const right = width - gap - left;
    const bottom = height - gap - top;
    const x2 = x + left + gap;
    const y2 = y + top + gap;
    if (count === 1) return [rect(x, y, width, height)];
    if (count === 2) return [rect(x, y, left, height), rect(x2, y, right, height)];
    if (count === 3) {
        return [rect(x, y, left, height), rect(x2, y, right, top), rect(x2, y2, right, bottom)];
    }
    return [rect(x, y, left, top), rect(x2, y, right, top),
            rect(x, y2, left, bottom), rect(x2, y2, right, bottom)];
}

function eligible(win, screen, desktop) {
    return win && !win.deleted && win.output === screen && win.normalWindow && !win.dialog &&
        !win.specialWindow && !win.popupWindow && !win.minimized && !win.fullScreen &&
        win.resizeable && win.moveable && !win.move && !win.resize &&
        (win.onAllDesktops || win.desktops.indexOf(desktop) !== -1) &&
        (!win.activities.length || win.activities.indexOf(workspace.currentActivity) !== -1);
}

function release(win) {
    if (win.tile) win.tile.unmanage(win);
    if (win.maximizeMode) win.setMaximize(false, false);
}

function arrange() {
    const screen = workspace.activeScreen;
    if (!screen) return;
    const desktop = workspace.currentDesktopForScreen
        ? workspace.currentDesktopForScreen(screen) : workspace.currentDesktop;
    const key = JSON.stringify([screen.name, desktop.id, workspace.currentActivity]);
    const windows = workspace.stackingOrder.slice().reverse();
    if (snapshots.has(key)) {
        const saved = snapshots.get(key);
        snapshots.delete(key);
        for (const win of windows) {
            const before = saved.get(String(win.internalId));
            if (!before || win.deleted || win.output !== screen || !win.resizeable) continue;
            release(win);
            win.frameGeometry = before.geometry;
            if (before.tile && before.tile.manage) before.tile.manage(win);
            if (before.mode) win.setMaximize(Boolean(before.mode & 1), Boolean(before.mode & 2));
        }
        return;
    }
    const targets = windows.filter(win => eligible(win, screen, desktop));
    if (!targets.length) return;
    const area = workspace.clientArea(KWin.MaximizeArea, screen, desktop);
    if (area.width <= 3 * gap || area.height <= 3 * gap) return;
    const cells = slots(area, targets.length);
    const saved = new Map();
    snapshots.set(key, saved);
    targets.forEach((win, index) => {
        const g = win.frameGeometry;
        saved.set(String(win.internalId), {
            geometry: rect(g.x, g.y, g.width, g.height), mode: win.maximizeMode, tile: win.tile
        });
        release(win);
        win.frameGeometry = cells[Math.min(index, cells.length - 1)];
    });
}

workspace.windowRemoved.connect(function(win) {
    const id = String(win.internalId);
    snapshots.forEach(function(saved, key) {
        saved.delete(id);
        if (!saved.size) snapshots.delete(key);
    });
});
workspace.screensChanged.connect(function() { snapshots.clear(); });
registerShortcut("Tiger Shell Arrange", "Arrange windows or put them back", "Meta+Return", arrange);
