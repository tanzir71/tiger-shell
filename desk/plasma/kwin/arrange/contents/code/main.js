// KWin owns the windows. Keep positions only for the lifetime of this script.
const snapshots = new Map();
const gap = 10;

function rect(x, y, width, height) {
    return {x: x, y: y, width: width, height: height};
}

function minimum(win) {
    // KWin reports client minima. Include the frame when dividing the usable desktop.
    const frame = win.frameGeometry;
    const client = win.clientGeometry || frame;
    const size = win.minSize || {};
    return {
        width: Math.ceil((size.width || 1) + Math.max(0, frame.width - client.width)),
        height: Math.ceil((size.height || 1) + Math.max(0, frame.height - client.height))
    };
}

function split(space, first, second, extra) {
    const available = space - gap;
    if (first + second > available) return null;
    // Prefer equal halves, reserving space for the exposed edges in the last cell.
    const room = Math.min(extra, available - first - second);
    return Math.max(first, Math.min(Math.floor(available / 2), available - second - room));
}

function slots(area, targets) {
    const x = area.x + gap;
    const y = area.y + gap;
    const width = area.width - 2 * gap;
    const height = area.height - 2 * gap;
    const limits = targets.map(minimum);
    const capacity = area.width <= 1280 || area.height <= 720 ? 2 : 4;
    // If all the minimum sizes cannot fit, use fewer cells. Every older window
    // shares the last cell, in KWin stacking order, with its top and right exposed.
    for (let count = Math.min(capacity, targets.length); count >= 1; --count) {
        const depth = targets.length - count;
        const last = limits.slice(count - 1);
        const minW = Math.max(...last.map(size => size.width));
        const minH = Math.max(...last.map(size => size.height));
        const cells = [];
        if (count === 1) {
            cells.push(rect(x, y, width, height));
        } else {
            const leftMin = count === 4 ? Math.max(limits[0].width, limits[2].width) : limits[0].width;
            const rightMin = count > 2 ? Math.max(limits[1].width, minW) : minW;
            const left = split(width, leftMin, rightMin, depth * 12);
            if (left === null) continue;
            const right = width - gap - left;
            const x2 = x + left + gap;
            if (count === 2) {
                cells.push(rect(x, y, left, height), rect(x2, y, right, height));
            } else {
                const topMin = count === 4 ? Math.max(limits[0].height, limits[1].height) : limits[1].height;
                const bottomMin = count === 4 ? Math.max(limits[2].height, minH) : minH;
                const top = split(height, topMin, bottomMin, depth * 12);
                if (top === null) continue;
                const bottom = height - top - gap;
                const y2 = y + top + gap;
                cells.push(rect(x, y, left, count === 4 ? top : height), rect(x2, y, right, top));
                if (count === 4) cells.push(rect(x, y2, left, bottom));
                cells.push(rect(x2, y2, right, bottom));
            }
        }
        if (!depth) return cells;
        const base = cells.pop();
        const step = Math.max(0, Math.min(12, Math.floor((base.width - minW) / depth),
                                          Math.floor((base.height - minH) / depth)));
        for (let i = 0; i <= depth; ++i) {
            cells.push(rect(base.x + i * step, base.y + (depth - i) * step,
                            base.width - depth * step, base.height - depth * step));
        }
        return cells;
    }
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
    const cells = slots(area, targets);
    const saved = new Map();
    snapshots.set(key, saved);
    targets.forEach((win, index) => {
        const g = win.frameGeometry;
        saved.set(String(win.internalId), {
            geometry: rect(g.x, g.y, g.width, g.height), mode: win.maximizeMode, tile: win.tile
        });
        release(win);
        win.frameGeometry = cells[index];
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
