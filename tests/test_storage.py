"""Check the planning and refusal paths using ordinary files. No devices or root."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from tigershell import paths, stick
from tigershell.controls import ControlError


def test_grub_and_syslinux_offer_the_same_private_start_options():
    menus = Path(__file__).resolve().parents[1] / "image/variant-tiger/bootloaders"
    expected = [
        {"persistent=cryptsetup", "persistence-encryption=luks", "persistence-media=tiger-stick", "persistence"},
        {"systemd.swap=no", "init_on_free=1"},
        {"noswap", "noautomount", "systemd.swap=no", "init_on_free=1"},
    ]
    for menu in ("grub-pc/grub.cfg", "syslinux_common/live.cfg.in"):
        lines = (menus / menu).read_text(encoding="utf-8").splitlines()
        options = [set(line.split("@APPEND_LIVE@", 1)[1].split()) for line in lines if "@APPEND_LIVE@" in line]
        assert options[:3] == expected, menu


@pytest.fixture
def helper(monkeypatch):
    pytest.importorskip("fcntl")
    loader = SourceFileLoader("storage", str(paths.LIB / "polkit/stick-storage"))
    module = module_from_spec(spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    monkeypatch.setattr(module, "run", Mock(side_effect=AssertionError("No external commands")))
    monkeypatch.setattr(module, "create", Mock(side_effect=AssertionError("No partition writes")))
    monkeypatch.setattr(module, "copy", Mock(side_effect=AssertionError("No device reads")))
    return module


@pytest.mark.parametrize("size", [0, 11, 257])
def test_invalid_length(size):
    with pytest.raises(ControlError):
        stick.check_secret("a" * size, "a" * size)


@pytest.mark.parametrize("action", ["setup", "copy"])
def test_prompt_names_the_storage_action(monkeypatch, action):
    process = Mock()
    process.stdout.readline.return_value = json.dumps({"plan": {"action": action}}).encode()
    start = Mock(return_value=process)
    monkeypatch.setattr(stick.subprocess, "Popen", start)
    client = stick.Storage(action)
    assert start.call_args.args[0] == ["/usr/bin/pkexec", "--disable-internal-agent", stick.HELPER, action]
    process.stdin.write.assert_not_called()
    client.close()


def test_confirm_before_sending():
    client = stick.Storage.__new__(stick.Storage)
    client.plan = {"action": "setup", "confirmation": "Test USB"}
    client.send = Mock()
    sample = "a" * 20
    for name, first, second in [("Other", sample, sample), ("Test USB", sample, sample + "a"),
                                ("Test USB", sample + "\n", sample + "\n")]:
        with pytest.raises(ControlError):
            client.setup(name, first, second)
    client.send.assert_not_called()


def test_iso_padding_and_both_byte_orders(tmp_path, helper):
    iso = tmp_path / "header"
    data = bytearray(2048)
    data[:7] = b"\x01CD001\x01"
    data[128:132] = b"\x00\x08\x08\x00"
    data[80:88] = (1200).to_bytes(4, "little") + (1200).to_bytes(4, "big")
    iso.write_bytes(bytes(16 * 2048) + data)
    assert helper.image_end(iso) == 4800
    data[84] ^= 1
    iso.write_bytes(bytes(16 * 2048) + data)
    with pytest.raises(helper.Refused, match="inconsistent"):
        helper.image_end(iso)
    iso.write_bytes(b"")
    with pytest.raises(helper.Refused):
        helper.image_end(iso)


@pytest.mark.parametrize("label,sector,count", [("gpt", 512, 2), ("dos", 4096, 2), ("dos", 512, 4)])
def test_reject_other_tables(tmp_path, helper, label, sector, count):
    helper.run = Mock(return_value=json.dumps({"partitiontable": {
        "label": label, "unit": "sectors", "sectorsize": sector, "partitions": [{}] * count,
    }}))
    with pytest.raises(helper.Refused):
        helper.table(tmp_path, "ordinary-file")


@pytest.fixture
def disk(tmp_path, helper):
    disk = tmp_path / "sample"
    (disk / "device").mkdir(parents=True)
    (disk / "device/vendor").write_text("Test")
    (disk / "device/model").write_text("USB")
    (disk / "size").write_text(str(2**23))
    (disk / "ro").write_text("0")
    helper.boot = lambda: (disk, str(disk), 1234)
    helper.table = lambda *_: ([{}, {}], 23000)
    helper.image_end = lambda _: 25000
    helper.run = Mock(return_value="")
    return disk


def test_plan_after_iso_padding(helper, disk):
    plan = helper.plan("setup")
    assert plan["start"] == 13 * helper.ALIGN
    assert plan["size"] // 512 + plan["start"] == 2**23
    assert plan["confirmation"] == "Test USB (sample)"
    assert [c.args[0] for c in helper.run.call_args_list] == ["lsblk", "blkid"]


@pytest.mark.parametrize("issue", ["existing", "small", "large", "locked", "missing", "label"])
def test_unsafe_layouts(helper, disk, issue):
    if issue == "existing":
        helper.table = lambda *_: ([{}, {}, {}], 23000)
    if issue == "small":
        (disk / "size").write_text(str(13 * helper.ALIGN + 512 * helper.ALIGN - 1))
    if issue == "large":
        (disk / "size").write_text(str(2**32))
    if issue == "locked":
        (disk / "ro").write_text("1")
    if issue == "label":
        helper.run.return_value = "persistence"
    with pytest.raises(helper.Refused):
        helper.plan("copy" if issue == "missing" else "setup")
    assert not any(c.args[0] == "blkid" for c in helper.run.call_args_list)


def test_open_backup_refused(helper, disk):
    helper.table = lambda *_: ([{}, {}, {"start": 30000, "size": 20000}], 50000)
    helper.run.side_effect = ["crypto_LUKS", helper.LABEL]
    holders = disk / "sample3/holders"
    holders.mkdir(parents=True)
    (holders / "open").touch()
    with pytest.raises(helper.Refused, match="open"):
        helper.plan("copy")
