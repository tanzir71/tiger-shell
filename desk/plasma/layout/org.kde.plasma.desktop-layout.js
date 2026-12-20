// desk setup saves the previous panels before evaluating this file in Plasma.
(function () {
    const prefix = "io.github.tanzir71.tigershell.";
    const old = panels();
    if (locked || knownWidgetTypes.indexOf(prefix + "stick") < 0) {
        throw new Error("Unlock the panels and install the Tiger Shell widgets first.");
    }
    function configure(widget, values) {
        widget.currentConfigGroup = ["General"];
        Object.keys(values).forEach(function (key) {
            widget.writeConfig(key, values[key]);
        });
        widget.currentConfigGroup = [];
    }
    const bar = new Panel;
    const dock = new Panel;
    function optional(name) {
        if (knownWidgetTypes.indexOf(prefix + name) >= 0) bar.addWidget(prefix + name);
    }
    try {
        bar.location = "top";
        bar.height = 34;
        bar.lengthMode = "fill";
        bar.floating = false;
        // Popups stand 8 below the bar with every corner round, as the control centre in 4.3.
        bar.floatingApplets = true;
        // The wallpaper shows through, as in the pictures, until a window touches the bar.
        bar.opacity = "adaptive";
        bar.addWidget(prefix + "stick");
        // Plasma exposes either the whole bar or a single menu of submenus.
        configure(bar.addWidget("org.kde.plasma.appmenu"), {compactView: screenGeometry(bar.screen).width < 1400});
        bar.addWidget("org.kde.plasma.panelspacer");
        optional("island");
        bar.addWidget("org.kde.plasma.panelspacer");
        optional("xray");

        const tray = bar.addWidget("org.kde.plasma.systemtray");
        const trayContents = desktopById(tray.readConfig("SystrayContainmentId"));
        const visible = ["org.kde.plasma.networkmanagement", "org.kde.plasma.bluetooth",
                         "org.kde.plasma.battery"];
        const hidden = ["org.kde.plasma.volume", "org.kde.plasma.notifications",
                        "org.kde.plasma.clipboard", "org.kde.plasma.brightness",
                        "org.kde.plasma.devicenotifier", "org.kde.plasma.mediacontroller",
                        "org.kde.plasma.keyboardlayout", "org.kde.plasma.keyboardindicator",
                        "org.kde.plasma.printmanager", "org.kde.plasma.manage-inputmethod",
                        "org.kde.plasma.vault", "org.kde.plasma.weather", "org.kde.kdeconnect",
                        "KDE Connect", "org.kde.discover.notifier", "KeePassXC"];
        configure(trayContents || tray, {
            // Hidden items must still load to serve clipboard and notice requests.
            showAllItems: false, extraItems: visible.concat(["org.kde.plasma.clipboard", "org.kde.plasma.notifications"]),
            shownItems: visible, hiddenItems: hidden,
            knownItems: visible.concat(hidden), iconOrder: visible, manualIconOrder: true
        });
        optional("control");
        configure(bar.addWidget("org.kde.plasma.digitalclock"), {
            showDate: true, dateFormat: "custom", customDateFormat: "ddd d MMM ",
            dateDisplayFormat: 1, use24hFormat: 2, showSeconds: 0, showLocalTimezone: false,
            // The clock's own default weight, 50, is on Qt 5's scale. Qt 6 draws that as Thin.
            autoFontAndSize: false, fontFamily: "Geist", fontSize: 9, fontWeight: 500
        });
        // 1.1 ends the clock 15 from the screen's edge; the bar's own margin gives 9.
        configure(bar.addWidget("org.kde.plasma.panelspacer"), {expanding: false, length: 6});

        dock.location = "bottom";
        dock.floating = true;
        dock.lengthMode = "fit";
        dock.alignment = "center";
        // DOCK in desk/themes/build.py explains 58 and the spacing below.
        dock.height = 58;
        dock.hiding = "dodgewindows";
        const apps = ["org.kde.dolphin", "firefox-esr", "org.kde.konsole", prefix + "toolbox",
                      "org.wireshark.Wireshark", "kali-burpsuite", prefix + "watch",
                      prefix + "ingle", prefix + "slate", prefix + "vault", prefix + "phone"];
        configure(dock.addWidget("org.kde.plasma.icontasks"), {
            launchers: apps.map(function (id) { return "applications:" + id + ".desktop"; }),
            groupingStrategy: 1, groupPopups: true, onlyGroupWhenFull: false, groupedTaskVisualization: 3,
            showToolTips: false, tooltipControls: false, taskHoverEffect: false, maxStripes: 1,
            highlightWindows: false, fill: false, iconSpacing: 0
        });
        // Only icontasks owns the tiles, actions, windows and grouping.
        if (knownWidgetTypes.indexOf(prefix + "dockstyle") >= 0) dock.addWidget(prefix + "dockstyle");
    } catch (error) {
        bar.remove();
        dock.remove();
        throw error;
    }
    // Keep the folder actions, desktop settings, display settings and terminal.
    // Plasma reads these switches when loading the desktop containment.
    const actions = new ConfigFile("plasma-org.kde.plasma.desktop-appletsrc", "ActionPlugins");
    const menu = new ConfigFile(new ConfigFile(actions, "0"), "RightButton;NoModifier");
    ["_lock_screen", "_run_command", "edit mode", "desktop edit mode", "add widgets",
     "_add panel", "_logout", "manage activities"].forEach(function (name) {
        menu.writeEntry(name, false);
    });
    menu.writeEntry("_open_terminal", true);
    old.forEach(function (panel) { panel.remove(); });
})();
