function report(window) {
    const info = window ? {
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
    active = window;
    if (active && active.captionChanged) active.captionChanged.connect(titleChanged);
    report(active);
}
workspace.windowActivated.connect(changed);
changed(workspace.activeWindow);
