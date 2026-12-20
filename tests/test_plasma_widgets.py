"""Faults that left the bar widgets blank on Plasma 6. They only show in a running Plasma session."""
import json
import re

from tigershell import paths

PLASMA = paths.PLASMA


def qml_files():
    return sorted(PLASMA.glob("tigershell/*.qml")) + sorted(PLASMA.glob("plasmoids/*/contents/ui/*.qml"))


def test_dbus_signatures_are_structures():
    # The Plasma D-Bus plugin encodes the argument list as one structure. "s" sends no arguments, "(s)" sends one.
    found = 0
    for file in qml_files():
        for value in re.findall(r"signature:\s*([^,\n]+)", file.read_text(encoding="utf-8")):
            found += 1
            literals = re.findall(r'"([^"]*)"', value)
            assert literals, f"{file.name}: {value}"
            joined = "".join(literals)
            assert joined.startswith("(") and joined.endswith(")"), f"{file.name}: {value}"
    assert found >= 2


def test_bridge_is_not_hidden():
    # Kirigami never fills in theme colours for an item with visible: false, so every colour reads as black.
    bridge = (PLASMA / "tigershell/Desk.qml").read_text(encoding="utf-8")
    assert not re.search(r"^\s*visible:\s*false", bridge, re.M)
    assert "K.Theme.textColor" in bridge


def test_bar_does_not_redeclare_final_item_properties():
    # Redeclaring an anchor makes the whole Indicators component unavailable.
    for name in ("BarIcon", "Indicators", "BarHint", "PopupFrame"):
        source = (PLASMA / f"tigershell/{name}.qml").read_text(encoding="utf-8")
        assert not re.search(r"\bproperty\s+\w+\s+(left|right|top|bottom|horizontalCenter|verticalCenter)\b", source)
    assert "freeLabel" in (PLASMA / "tigershell/Indicators.qml").read_text(encoding="utf-8")


def test_clock_keeps_notification_service_and_one_history_button():
    layout = (PLASMA / "layout/org.kde.plasma.desktop-layout.js").read_text(encoding="utf-8")
    assert 'bar.addWidget(prefix + "clock")' in layout
    assert "digitalclock" not in layout
    assert re.search(r"extraItems: .*org.kde.plasma.notifications", layout)
    clock = (PLASMA / "plasmoids/clock/contents/ui/main.qml").read_text(encoding="utf-8")
    assert "PlasmaCore.Types.HiddenStatus" in clock
    assert "settings.notificationsInhibitedUntil" in clock and "settings.save()" in clock


def test_plasma_status_icon_names_resolve_in_both_themes():
    for variant in ("TigerShell", "TigerShell-Light"):
        root = PLASMA.parent / "icons" / variant
        assert "scalable/status" in (root / "index.theme").read_text()
        for alias, glyph in {
            "arrow-down": "caret-down", "arrow-up": "caret-up",
            "network-unavailable": "network-x", "network-wired-activated": "network",
            "network-wireless-signal-weak": "wifi-low", "network-wireless-80-limited": "wifi-x",
            "network-wireless-acquiring": "wifi-medium", "network-wireless-off": "wifi-slash",
            "network-vpn": "lock-simple", "bluetooth-connected": "bluetooth-connected",
            "battery-060-charging": "battery-charging", "battery-010": "battery-low",
            "microphone-sensitivity-muted": "microphone-slash", "notifications-disabled": "bell-slash",
        }.items():
            original = root / "scalable/actions" / f"tiger-{glyph}.svg"
            for suffix in ("", "-symbolic"):
                icon = root / "scalable/status" / f"{alias}{suffix}.svg"
                assert icon.read_text().split('fill="currentColor"', 1)[1].split(">", 1)[1] == (
                    original.read_text().split('fill="currentColor"', 1)[1].split(">", 1)[1])


def test_popupless_widgets_use_a_full_representation():
    # Plasma builds no compact representation for a widget without a full one, and the bar shows nothing.
    for folder in sorted((PLASMA / "plasmoids").iterdir()):
        source = (folder / "contents/ui/main.qml").read_text(encoding="utf-8")
        if "fullRepresentation:" not in source:
            raise AssertionError(f"{folder.name} has no fullRepresentation")
        metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        assert metadata["KPlugin"]["Id"].endswith("." + folder.name)
