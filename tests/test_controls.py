"""Registry dispatch with the process boundary replaced. No external programs."""
from unittest.mock import Mock

import pytest

from tigershell import controls, paths
from tigershell.cli import parse
from tigershell.controls import ControlError, Controls
from tigershell.run import Result


@pytest.fixture
def registry(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "STATE", tmp_path)
    monkeypatch.setattr(paths, "HISTORY", tmp_path / "history.json")
    monkeypatch.setattr(paths, "SHARE", tmp_path)
    manual = tmp_path / "docs/manual/index.html"
    manual.parent.mkdir(parents=True)
    manual.touch()
    monkeypatch.setattr(controls, "run", Mock(return_value=Result(0, "", "Done")))
    monkeypatch.setattr(controls, "launch", Mock(return_value=Result(0, "", "Done")))
    monkeypatch.setattr(controls.shutil, "which", lambda program, **kwargs: "/usr/bin/" + program)

    def internal(words):
        parse([word for word in words if word != "--json"])
        text = {"wallpaper": "monsoon", "theme": "monsoon", "xray": "off",
                "networks": '{"active": false, "uuid": "example"}'}.get(words[0], "Done")
        return Result(0, text, "Done")

    return Controls(Mock(side_effect=internal))


@pytest.mark.parametrize("key", list(controls.load()))
def test_dispatch(registry, key):
    entry = registry.entries[key]
    if key.startswith("watch.") or key in {"wifi.listen", "wifi.normal", "arrivals.open",
                                          "arrivals.trash", "arrivals.scan", "power.off",
                                          "power.sleep", "power.logout"}:
        with pytest.raises(ControlError):
            registry.set(key)
        controls.run.assert_not_called()
        controls.launch.assert_not_called()
        registry.internal.assert_not_called()
        return
    if key in {"power.battery", "stick.space", "wifi.cards"}:
        controls.run.return_value = Result(0, "percentage: 85%", "Done")
        assert registry.get(key)["text"]
        return
    if entry["kind"] == "action":
        value = "Home connection" if key == "networks.forget" else ""
        assert registry.set(key, value)["ok"]
        assert controls.run.called or controls.launch.called or registry.internal.called
        if key == "networks.forget":
            assert controls.run.call_args.args[0][-1] == value
        if entry["admin"] and controls.run.called:
            assert controls.run.call_args.args[0][0] == "/usr/bin/pkexec"
        return

    context = {"network": "Home connection"} if key == "networks.address" else {}
    controls.run.return_value = Result(0, "50%", "Done")
    before = registry.get(key, **context)["value"]
    if entry["kind"] == "switch":
        wanted = "off" if before == "on" else "on"
    elif entry["kind"] == "range":
        wanted = "55"
    else:
        wanted = "padma"
    with pytest.raises(ControlError):
        registry.set(key, "invalid", **context)
    assert registry.set(key, wanted, **context)["undo"] == "desk undo"
    assert registry.undo()["ok"]
    with pytest.raises(ControlError, match="no changes"):
        registry.undo()
