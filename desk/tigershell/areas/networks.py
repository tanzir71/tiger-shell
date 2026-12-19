"""Resolve a saved VPN for the panel without reading any connection secrets."""
import asyncio

from .. import settings
from ..controls import ControlError
from ..run import run


def vpn():
    result = run(["nmcli", "-t", "-e", "no", "-f", "UUID,TYPE,ACTIVE,NAME", "connection", "show"],
                 env={"LC_ALL": "C"})
    if not result.ok:
        raise ControlError("Open NetworkManager and check your saved VPNs.", 4)
    profiles = []
    for line in result.output.splitlines():
        fields = line.split(":", 3)
        if len(fields) == 4 and fields[1] in ("vpn", "wireguard"):
            profiles.append({"uuid": fields[0], "active": fields[2] == "yes", "name": fields[3]})
    if len(profiles) == 1:
        return profiles[0]
    active = [p for p in profiles if p["active"]]
    if len(active) == 1:
        return active[0]
    selected = settings.read().get("networks", {}).get("vpn")
    for profile in profiles:
        if profile["uuid"] == selected:
            return profile
    raise ControlError("Choose a VPN in Connections first." if profiles else "Save a VPN in NetworkManager first.", 4)


async def state():
    return {"vpn": await asyncio.to_thread(vpn)}


async def act(action, args):
    if action != "vpn" or args:
        raise ControlError("Choose a saved VPN.")
    return await asyncio.to_thread(vpn)


async def watch():
    # The panel asks for the current profile when it opens.
    await asyncio.Future()
