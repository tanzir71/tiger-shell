"""Only temporary local evidence. No connection to a target or a live network."""
import asyncio
import shlex
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from tigershell import reports
from tigershell.areas import devices, networks, recipes
from tigershell.controls import ControlError

MAC = "02:00:00:00:00:01"
ROW = dict(mac=MAC, address="192.0.2.2", title="Printer", label="Printer", name="print", count=4,
           first="2026-12-01", last="2026-12-20")
TOKEN = "d" * 32


@pytest.fixture
def desk(monkeypatch, tmp_path):
    host = SimpleNamespace(bus=None, areas=SimpleNamespace(modules={"devices": devices}),
                           ShowWindow=Mock(), Changed=Mock(), dispatch=AsyncMock())
    monkeypatch.setattr(recipes, "_host", host)
    monkeypatch.setattr(recipes, "_device", "")
    monkeypatch.setattr(recipes, "_scope", dict(token=TOKEN, mine=True, interface="wlan0", name="Test"))
    monkeypatch.setattr(recipes, "_dirty", asyncio.Event())
    monkeypatch.setattr(recipes, "_identity", ("owner", "/a", "uuid", "ap", "wlan0", "Test", "192.0.2.2",
                                            False, "192.0.2.1"))
    monkeypatch.setattr(recipes, "_refresh", AsyncMock())
    monkeypatch.setattr(recipes, "require_unlocked", AsyncMock())
    monkeypatch.setattr(recipes, "marked", lambda: recipes._scope["mine"])
    monkeypatch.setattr(devices, "_scope", {**recipes._scope, "uuid": "x"})
    monkeypatch.setattr(devices, "_records", {"x": {MAC: ROW.copy()}})
    monkeypatch.setattr(devices, "_dirty", asyncio.Event())
    monkeypatch.setattr(devices, "_sync", AsyncMock())
    monkeypatch.setattr(devices, "require_unlocked", AsyncMock())
    monkeypatch.setattr(devices, "_host", host, raising=False)
    host.areas.call = lambda area, action, args: recipes.act(action, args)
    monkeypatch.setattr(networks, "_prefs", {"wifi": {}, "devices": {}})
    monkeypatch.setattr(networks, "_FILE", tmp_path / "networks.json")
    monkeypatch.setattr(networks, "_temporary", lambda: False)
    return host


def act(action, **args):
    return asyncio.run(recipes.act(action, args))


def report(key, **args):
    line = act("preview", id=reports.CARDS[key], **args)["line"]
    words = shlex.split(line)[2:]
    evidence = act("evidence", words=words)
    return "\n".join(reports.lines(*words, rows=evidence["rows"]))


def test_watch_scope_and_router_export(desk, tmp_path):
    assert "Printer" in report("inventory", token=TOKEN)
    asyncio.run(devices.act("look", {"mac": MAC, "token": TOKEN}))
    desk.ShowWindow.assert_called_once_with("recipe:see-what-a-device-offers")
    assert act("choices", field="device")["device"] == MAC
    result = report("device", token=TOKEN, device=MAC)
    assert "Observations" in result and "192.0.2.2" in result
    with pytest.raises(ControlError):
        report("device", token=TOKEN, device="02:00:00:00:00:ff")
    clients = tmp_path / "My devices.csv"
    clients.write_text("MAC Address,Hostname\n02-00-00-00-00-01,Old name\n02:00:00:00:00:02,Tablet\nbad,Other\n")
    text = report("clients", token=TOKEN, value=str(clients))
    assert "1 missing" in text and "Tablet" in text and "Printer" in text and "Skipped 1" in text
    recipes._scope["token"] = "0" * 32
    with pytest.raises(ControlError):
        act("evidence", words=["inventory", TOKEN])


@pytest.mark.parametrize("bad", ["https://u:test@example.org", "https://example.org/path", "file:///tmp/x",
                                 "https://example.org:65540", "https://exa mple.org", "https://example.org?a=1"])
def test_only_origins(desk, bad):
    with pytest.raises(ControlError):
        act("markSite", url=bad, mine=True)


def test_marks_and_no_persistence_in_temporary_mode(desk, tmp_path, monkeypatch):
    url = "https://example.org"
    args = dict(site=url, value=str(tmp_path))
    for action in ("preview", "put", "copy"):
        with pytest.raises(ControlError, match="permission"):
            act(action, id=reports.CARDS["stack"], **args)
    act("markSite", url="https://EXAMPLE.org:443/", mine=True)
    assert networks._load()["sites"] == [url] and networks._FILE.stat().st_mode & 0o777 == 0o600
    (tmp_path / "nginx.conf").write_text("server {}")
    (tmp_path / "index.php").write_text('<a href="shop.php">Shop</a>')
    (tmp_path / "shop.php").write_text("hello")
    (tmp_path / "orphan.html").write_text("hello")
    (tmp_path / "skip.html").symlink_to(tmp_path / "index.php")
    assert "PHP" in report("stack", **args) and "Nginx" in report("stack", **args)
    pages = report("pages", **args)
    assert "orphan.html" in pages and "shop.php" not in pages and "skip.html" not in pages
    config = tmp_path / "config.txt"
    config.write_text("# ssl_protocols obsolete;\nssl_protocols TLSv1.2 TLSv1.3;\n")
    text = report("tls", site=url, value=str(config))
    assert "TLSv1.3" in text and "obsolete" not in text
    config.write_text('<form method="post"><input type="hidden" name="ticket" value="private data"></form>')
    result = report("forms", site=url, value=str(config))
    assert "ticket" in result and "POST" in result and "private data" not in result
    act("markSite", url=url, mine=False)
    with pytest.raises(ControlError):
        act("evidence", words=["stack", url, str(tmp_path)])
    monkeypatch.setattr(networks, "_temporary", lambda: True)
    act("markSite", url=url, mine=True)
    assert url in networks.sites() and url not in networks._FILE.read_text()


def test_builtin_evidence_is_labelled(desk):
    dvwa, juice = reports.PRACTICE
    for kind, site, expected in (("stack", dvwa, "Nginx"), ("stack", juice, "Express"),
                                 ("pages", dvwa, "setup.php"), ("forms", juice, "search"),
                                 ("tls", dvwa, "TLSv1.3")):
        result = report(kind, site=site, value="--example")
        assert "example" in result and expected in result
    with pytest.raises(ControlError):
        act("markSite", url=dvwa, mine=False)


def test_saved_gateway_certificate(desk, tmp_path):
    pem = tmp_path / "router.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                    "-nodes", "-keyout", "/dev/null", "-subj", "/CN=local", "-days", "60",
                    "-addext", "subjectAltName=IP:192.0.2.1", "-out", str(pem)], check=True, capture_output=True)
    args = dict(id="is-my-routers-page-safe", token=TOKEN, value=str(pem), router="192.0.2.99")
    line = act("preview", **args)["line"]
    assert "192.0.2.99" not in line
    output = subprocess.run(shlex.split(line), capture_output=True, text=True, check=True).stdout
    assert "192.0.2.1" in output and "does match" in output
    recipes._scope["mine"] = False
    with pytest.raises(ControlError):
        act("put", **args, line=line)
