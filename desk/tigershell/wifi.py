"""Local NetworkManager operations missing from Plasma's single-password join method."""
import os
from urllib.parse import urlsplit

from dbus_fast import Variant

from .connections import NM, properties
from .controls import ControlError
from .portal import _call
from .run import launch

_ROOT = "/org/freedesktop/NetworkManager"
_PROPS = "org.freedesktop.DBus.Properties"
_WIRELESS = "802-11-wireless"


def _hidden_profile(name, password, user):
    if (not isinstance(name, str) or not name.isprintable() or not 1 <= len(name.encode()) <= 32
            or not isinstance(password, str) or "\0" in password):
        raise ControlError("Check the network name and password.")
    if password and not 8 <= len(password.encode()) <= 63:
        raise ControlError("Use the Wi-Fi password. For other security settings open the network editor.")
    settings = {
        "connection": {"type": Variant("s", _WIRELESS), "id": Variant("s", name),
                       "permissions": Variant("as", [f"user:{user}:"]), "autoconnect": Variant("b", False)},
        _WIRELESS: {"ssid": Variant("ay", name.encode()), "hidden": Variant("b", True),
                    "mode": Variant("s", "infrastructure")},
    }
    if password:
        settings[_WIRELESS + "-security"] = {
            "key-mgmt": Variant("s", "wpa-psk"), "psk": Variant("s", password), "psk-flags": Variant("u", 1)}
    return settings


async def hidden(bus, args, temporary):
    """One private join request. Do not put the secret in argv, preferences or replies."""
    import pwd
    if set(args) != {"name", "password"}:
        raise ControlError("Enter the network name in the Wi-Fi menu.")
    settings = _hidden_profile(args["name"], args["password"], pwd.getpwuid(os.getuid()).pw_name)
    devices, = await _call(bus, NM, _ROOT, NM, "GetDevices")
    for device in devices:
        props, = await _call(bus, NM, device, _PROPS, "GetAll", "s", [NM + ".Device"])
        device_info = properties(props)
        if device_info.get("DeviceType") != 2 or not device_info.get("Managed"):
            continue
        options = {"persist": Variant("s", "memory" if temporary else "disk")}
        try:
            _, active, _ = await _call(bus, NM, _ROOT, NM, "AddAndActivateConnection2",
                                       "a{sa{sv}}ooa{sv}", [settings, device, "/", options])
        except (ControlError, TimeoutError) as error:
            raise ControlError("Could not join. Check the network name and password.") from error
        return {"ok": True, "active": active, "device": device}
    raise ControlError("No Wi-Fi adapter is ready.")


async def portal(bus):
    """Use only the connectivity URI configured by NetworkManager, never a caller's URL."""
    props, = await _call(bus, NM, _ROOT, _PROPS, "GetAll", "s", [NM])
    data = properties(props)
    if data.get("Connectivity") != 2:  # NM_CONNECTIVITY_PORTAL
        return ""
    uri = data.get("ConnectivityCheckUri", "")
    try:
        url = urlsplit(uri)
        if (url.scheme in ("http", "https") and url.hostname and not url.username
                and not url.password and uri.isprintable() and " " not in uri):
            return uri
    except ValueError:
        pass
    return ""


async def sign_in(bus):
    uri = await portal(bus)
    if not uri:
        raise ControlError("This connection has no sign-in page.")
    result = launch(["firefox-esr", "--new-window", uri])
    if not result.ok:
        raise ControlError("Open Browser to sign in.")
    return {"ok": True, "message": "Opened Browser."}


def editor():
    result = launch(["systemsettings", "kcm_networkmanagement"])
    if not result.ok:
        raise ControlError("Open Wi-Fi in System Settings.")
    return {"ok": True, "message": "Opened network settings."}
