function report(window) {
    const info = window ? {
        window: String(window.internalId),
        desktop: !!window.desktopWindow,
        modal: !!window.modal,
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
    active = window;
    if (active && active.captionChanged) active.captionChanged.connect(titleChanged);
    if (active && active.unresponsiveChanged) active.unresponsiveChanged.connect(titleChanged);
    report(active);
}
workspace.windowActivated.connect(changed);
// A single Dolphin process can own several open windows. Forget the selection of only the one removed.
workspace.windowRemoved.connect(function (window) {
    if (!window.normalWindow && !window.modal) return;
    callDBus("io.github.tanzir71.TigerShell", "/io/github/tanzir71/TigerShell",
             "io.github.tanzir71.TigerShell.Desk", "Act", "front", "closed",
             JSON.stringify({window: String(window.internalId)}));
});
changed(workspace.activeWindow);
