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
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "front", "changed",
             JSON.stringify(info));
}
let active = null;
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
             JSON.stringify({window: String(window.internalId)}));
});
changed(workspace.activeWindow);
