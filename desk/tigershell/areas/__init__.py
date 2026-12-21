"""Load trusted, installed desk areas and isolate their lifetimes."""
import asyncio
import importlib
import inspect
import logging
import pkgutil

from ..controls import ControlError

log = logging.getLogger(__name__)
MILESTONES = {
    "front": 2, "terminal": 2, "typing": 2, "look": 3, "setup": 3,
    "find": 4, "panel": 4, "xray": 4, "clips": 4, "capture": 4, "networks": 4,
    "tools": 5, "cheats": 5, "recipes": 5, "learn": 5, "practice": 5, "loadout": 6, "speech": 6,
    "phone": 7, "arrivals": 7, "commands": 7, "devices": 7, "stick": 8, "welcome": 8,
    "leave": 10, "workspaces": 11, "power": 11, "pairing": 11, "phonefiles": 12, "notes": 13, "cover": 13,
    "phoneextras": 13,
}


class Areas:
    def __init__(self, host):
        self.host = host
        self.modules = {}
        self.tasks = {}
        self.failed = set()

    async def start(self):
        # Discover only installed Python modules; a bus request cannot import a module.
        for _, name, _ in pkgutil.iter_modules(__path__):
            if name.startswith("_"):
                continue
            try:
                module = importlib.import_module(f"{__name__}.{name}")
                for hook in ("state", "act", "watch"):
                    if not callable(getattr(module, hook, None)):
                        raise TypeError(f"Missing {hook}()")
                if not inspect.iscoroutinefunction(module.watch):
                    raise TypeError("watch must be asynchronous")
                if hasattr(module, "bind"):
                    module.bind(self.host)
                self.modules[name] = module
            except Exception:
                self._disable(name)
        for name, module in self.modules.items():
            self.tasks[name] = asyncio.create_task(self._watch(name, module), name=f"watch:{name}")

    def _disable(self, name):
        log.exception("Disabling the %s area", name)
        self.failed.add(name)
        self.modules.pop(name, None)
        task = self.tasks.pop(name, None)
        if task and task is not asyncio.current_task():
            task.cancel()
        self.host.Changed(name)

    async def _watch(self, name, module):
        try:
            await module.watch()
        except Exception:
            self._disable(name)

    async def call(self, name, action=None, args=None):
        module = self.modules.get(name)
        if module is None:
            if name in self.failed:
                raise ControlError(f"{name} stopped. Restart the desktop service to try again.", 4)
            if name in MILESTONES:
                raise ControlError(f"This comes with M{MILESTONES[name]}.", 4)
            raise ControlError(f"Unknown area: {name}.")
        try:
            value = module.state() if action is None else module.act(action, args or {})
            if inspect.isawaitable(value):
                value = await value
            if action is not None and name not in ("find", "tools", "recipes", "phonefiles", "speech", "notes", "cover") and (name, action) not in {
                    ("look", "progress"), ("networks", "vpn"), ("panel", "indicators"), ("pairing", "check"), ("xray", "show"), ("cheats", "mine"), ("cheats", "lists"),
                    ("cheats", "apps"), ("cheats", "press"), ("stick", "usage"), ("clips", "search"),
                    ("clips", "shelf"), ("learn", "sample"), ("phoneextras", "visible")}:
                self.host.Changed(name)
            return value
        except ControlError:
            raise
        except Exception as error:
            self._disable(name)
            raise ControlError(f"{name} stopped responding. The other areas are still available.", 1) from error

    async def close(self):
        tasks = list(self.tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.tasks.clear()
        self.modules.clear()
