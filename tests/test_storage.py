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


def test_grub_submenu_has_no_zero_sized_icons_or_front_page_details():
    base = Path(__file__).resolve().parents[1] / "image/variant-tiger/bootloaders/grub-pc"
    for name in ("theme", "more"):
        theme = (base / f"theme/{name}.txt").read_text(encoding="utf-8")
        assert "icon_width = 1" in theme and "icon_height = 1" in theme
    assert "icons/" not in theme and "__timeout__" not in theme
    assert "item_height = 18" in theme and "item_spacing = 20" in theme
    menu = (base / "grub.cfg").read_text(encoding="utf-8")
    assert "--class" not in menu and "set theme=/boot/grub/theme/more.txt" in menu
    assert "@LINUX_LIVE@" in menu and "fwsetup" in menu and "memtest.cfg" in menu
    for kind, tag in (("text", "DI"), ("gui", "GI")):
        entry = (base / f"install_start_{kind}.cfg").read_text(encoding="utf-8")
        assert entry.count(f"@KERNEL_{tag}@") == entry.count(f"@INITRD_{tag}@") == 2
        assert "speakup.synth=soft" in entry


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


def test_clone_cli_keeps_the_disk_out_of_the_desk_bus():
    from tigershell.cli import parse
    request = parse(["stick", "copy", "/dev/sdz"])
    assert request.method == "Storage" and request.args == ("clone", "/dev/sdz")


@pytest.mark.parametrize("target", [None, "/dev/sda1", "/dev/mapper/base", "/tmp/disk", "/dev/sda/../sdb"])
def test_clone_accepts_no_file_or_partition(monkeypatch, helper, target):
    start = Mock()
    monkeypatch.setattr(stick.subprocess, "Popen", start)
    with pytest.raises(ControlError):
        stick.Storage("clone", target)
    start.assert_not_called()
    with pytest.raises(helper.Refused, match="whole"):
        helper.destination(target, None, 500)


def test_clone_checks_the_name_before_sending(monkeypatch, tmp_path):
    proc = Mock()
    plan = {"action": "clone", "target": {"disk": "/dev/sdb"}, "confirmation": "Test USB (sdb)"}
    proc.stdout.readline.side_effect = [json.dumps({"plan": plan}).encode(), b'{"percent":48}', b'{"done":true}']
    proc.wait.return_value = 0
    start = Mock(return_value=proc)
    monkeypatch.setattr(stick.subprocess, "Popen", start)
    monkeypatch.setattr(stick.paths, "runtime", lambda: tmp_path)
    client = stick.Storage("clone", "/dev/sdb")
    assert start.call_args.args[0][-2:] == ["clone", "/dev/sdb"]
    progress = []
    with pytest.raises(ControlError):
        client.clone("Test USB (sda)", progress.append)
    proc.stdin.write.assert_not_called()
    assert "ready" in client.clone("Test USB (sdb)", progress.append)
    assert progress == [48]
    assert json.loads(proc.stdin.write.call_args.args[0]) == {"name": "Test USB (sdb)"}
    client.close()


def test_clone_keeps_code_and_first_two_entries_changes_only_size(helper):
    sector = bytearray(512)
    sector[:478] = bytes(i % 256 for i in range(478))
    sector[482] = 0x83
    sector[486:494] = (16384).to_bytes(4, "little") + (8192).to_bytes(4, "little")
    sector[510:] = b"\x55\xaa"
    changed = helper.clone_boot_sector(sector, 16384, 8192, 32768)
    assert changed[:490] == sector[:490] and changed[494:] == sector[494:]
    assert int.from_bytes(changed[490:494], "little") == 16384
    for start, size, end in ((16384, 8192, 24000), (16384, 8191, 32768), (16383, 8192, 32768)):
        with pytest.raises(helper.Refused):
            helper.clone_boot_sector(sector, start, size, end)
    sector[494] = 1
    with pytest.raises(helper.Refused):
        helper.clone_boot_sector(sector, 16384, 8192, 32768)


def test_room_only_clears_reviewed_files_of_selected_kind(tmp_path, monkeypatch):
    from tigershell.areas import capture
    monkeypatch.setattr(stick.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(capture, "folder", lambda video: tmp_path / "Recordings")
    monkeypatch.setattr(stick.paths, "STATE", tmp_path / "tigershell")
    cache = tmp_path / ".cache/thumbnails/normal"
    cache.mkdir(parents=True)
    old = cache / "preview.png"
    old.write_bytes(b"preview")
    personal = tmp_path / "photo.png"
    personal.write_bytes(b"keep")
    (cache / "link.png").symlink_to(personal)
    _, files = stick.room()
    assert set(files["cache"]) == {old}
    old.write_bytes(b"changed")
    with pytest.raises(ControlError, match="changed"):
        stick.clear_room(files, ["cache"])
    _, files = stick.room()
    new = cache / "new.png"
    new.write_bytes(b"another")
    stick.clear_room(files, ["cache"])
    assert not old.exists() and new.exists() and personal.read_bytes() == b"keep"


def test_usage_combines_hidden_folders_and_ignores_empty_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(stick.Path, "home", lambda: tmp_path)
    output = b"".join(f"{n}\t{tmp_path / name}\0".encode() for n, name in
                      [(200_000, ".cache"), (200_000, ".other"), (500_000, "Downloads"), (4096, "Empty")])
    monkeypatch.setattr(stick.subprocess, "run", Mock(return_value=Mock(stdout=output, returncode=0)))
    result = stick.usage()
    assert [(r["name"], r["bytes"]) for r in result["folders"]] == [("Downloads", 500_000), ("App files", 400_000)]


def test_restore_is_local_and_never_takes_a_passphrase(tmp_path, monkeypatch):
    from tigershell.cli import parse
    file = tmp_path / "saved.img"
    request = parse(["stick", "restore", str(file)])
    assert request.method == "Storage" and request.args == ("restore", str(file))
    proc = Mock()
    plan = {"action": "restore", "confirmation": "New (sdb)"}
    proc.stdout.readline.side_effect = [json.dumps({"plan": plan}).encode(), b'{"step":1}', b'{"step":2}',
                                        b'{"step":3}', b'{"done":true}']
    proc.wait.return_value = 0
    start = Mock(return_value=proc)
    monkeypatch.setattr(stick.subprocess, "Popen", start)
    monkeypatch.setattr(stick.paths, "runtime", lambda: tmp_path)
    client = stick.Storage(*request.args)
    assert start.call_args.args[0][-2:] == ["restore", str(file)]
    stages = []
    with pytest.raises(ControlError):
        client.restore("Wrong", stages.append)
    proc.stdin.write.assert_not_called()
    assert "restored" in client.restore("New (sdb)", stages.append)
    assert stages == [1, 2, 3]
    assert json.loads(proc.stdin.write.call_args.args[0]) == {"name": "New (sdb)"}
    client.close()


def test_restore_only_uses_the_required_space_and_refuses_existing_partition(helper, disk):
    helper.backup_stat = Mock(return_value=(1, 2, 1 << 30, 4, 5))
    plan = helper.plan("restore", 88)
    assert plan["start"] == 13 * helper.ALIGN and plan["size"] == 1 << 30
    helper.table = lambda *_: ([{}, {}, {}], 23000)
    with pytest.raises(helper.Refused, match="already storage"):
        helper.plan("restore", 88)
    helper.backup_stat.assert_called_once()


@pytest.mark.parametrize("length", [0, (1 << 29) - 1, (1 << 29) + 1, 1 << 30])
def test_restore_size_must_be_aligned_and_fit(tmp_path, helper, length):
    with (tmp_path / "backup").open("wb") as source:
        source.truncate(length)
        with pytest.raises(helper.Refused, match="complete|more space"):
            helper.backup_stat(source.fileno(), tmp_path, 1 << 29)


def test_restore_readback_must_match(helper, tmp_path):
    import os

    size = 1024 * 1024
    target = tmp_path / "empty"
    target.write_bytes(bytes(size))
    backup = tmp_path / "sample"
    backup.write_bytes(b"t" * size)
    helper.append_partition = Mock(return_value=str(target))
    helper.check_fd = Mock()
    helper.backup_stat = Mock(return_value="stable")
    helper.reply = Mock()
    plan = {"disk": "/dev/sda", "sequence": 1, "size": size, "backup": "stable"}
    with backup.open("rb") as source:
        helper.restore(plan, -1, source.fileno())
        assert target.read_bytes() == backup.read_bytes()
        original = os.pread
        helper.os = Mock(wraps=os)
        for name in ("O_RDWR", "O_EXCL", "O_NOFOLLOW", "SEEK_END"):
            setattr(helper.os, name, getattr(os, name))
        helper.os.pread.side_effect = lambda fd, n, at: original(fd, n, at) if fd == source.fileno() else b"mismatch"
        with pytest.raises(helper.Refused, match="did not match"):
            helper.restore(plan, -1, source.fileno())
