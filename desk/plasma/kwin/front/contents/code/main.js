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
workspace.windowActivated.connect(report);
report(workspace.activeWindow);
