"""Export when plugged in — is this computer on battery right now?

Export → **Export when plugged in** (or the Export setting *Wait for the charger when on battery*) hands the export to
the background exporter in the state ``waiting_power`` when the computer runs on battery: it waits in the queue (Jobs
window: *Waiting for power* · Start now anyway · Cancel) and starts by itself once the charger is connected — also
after closing the Studio or the app, or a restart (the state is on disk with the job, ``bg_worker.WAITING``). A job
that has started keeps going when the charger is pulled out mid-export (no work is thrown away).

Where the answer comes from, in this order (the first one that knows wins):

1. ``KHORDEGIR_POWER`` = ``ac`` | ``battery`` | ``unknown`` — an override (tests, a machine whose sensors lie).
2. **Linux**: ``/sys/class/power_supply/*`` (``perf.power_state``: a Mains / USB supply ``online``, a laptop battery
   ``Discharging``) — what the kernel says, so it is trusted over Electron, whose UPower reading can lag or be missing.
3. A **hint** pushed by the desktop app (Electron ``powerMonitor``: ``on-ac`` / ``on-battery`` /
   ``isOnBatteryPower()``, ``desktop/lib/acpower.js`` → ``POST /live/power``) into ``~/.khordegir/power.json``,
   used while it is fresh (``HINT_MAX_AGE``; the app refreshes it every minute).
4. The OS: Windows ``GetSystemPowerStatus``, macOS ``pmset -g batt`` (``gpu.power``).
5. A hint from the Studio page in a plain browser (``navigator.getBattery()``), source ``browser``.

Nothing knows → ``unknown``: an export is never held back on a guess (it starts at once), and the Studio page
disables the option with a tooltip when the page cannot read the battery either.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

HINT_MAX_AGE = 180.0  # s — a desktop / browser hint older than this is ignored (the app re-sends it every 60 s)
POLL_S = 5.0          # s — how often a waiting queue looks at the power source again


def poll_s() -> float:
    try:
        return max(0.05, float(os.environ.get("KHORDEGIR_POWER_POLL") or POLL_S))
    except ValueError:
        return POLL_S


def hint_path() -> Path:
    from .prefs_store import config_dir
    return config_dir() / "power.json"


def write_hint(on_battery: Optional[bool], source: str = "desktop", battery: Any = None) -> Dict[str, Any]:
    """Remember what the desktop app (or the page) says about the power source."""
    from .bg_worker import atomic_json
    src = source if source in ("desktop", "browser") else "desktop"
    h = {"on_battery": None if on_battery is None else bool(on_battery), "source": src, "at": time.time(),
         "battery": battery if isinstance(battery, (int, float)) else None}
    p = hint_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    # a browser reading never overwrites a fresh one of the desktop app (Electron knows the machine it runs on)
    old = read_hint()
    if src == "browser" and old and old.get("source") == "desktop":
        return old
    atomic_json(p, h)
    return h


def read_hint(max_age: float = HINT_MAX_AGE) -> Optional[Dict[str, Any]]:
    from .bg_worker import read_json
    h = read_json(hint_path())
    if not h or not isinstance(h.get("at"), (int, float)) or time.time() - float(h["at"]) > max_age:
        return None
    if h.get("on_battery") is None:
        return None
    return h


def state(root: Optional[Path] = None, platform: Optional[str] = None) -> Dict[str, Any]:
    """``{"state": "ac" | "battery" | "unknown", "source": …, "battery": % | None}``. ``root``: the sysfs folder
    (``KHORDEGIR_POWER_SUPPLY_DIR``, else ``/sys/class/power_supply``)."""
    root = Path(root or os.environ.get("KHORDEGIR_POWER_SUPPLY_DIR") or "/sys/class/power_supply")
    env = (os.environ.get("KHORDEGIR_POWER") or "").strip().lower()
    if env in ("ac", "battery", "unknown"):
        return {"state": env, "source": "env", "battery": None}
    platform = platform or sys.platform
    hint = read_hint()
    if platform.startswith("linux"):
        try:
            from .perf import power_state
            ps = power_state(root, platform)
        except Exception:  # noqa: BLE001 — a sensor read never breaks an export
            ps = {}
        # a machine with no battery at all (a desktop PC) is "ac" for sysfs; a desktop hint can still say otherwise
        # only when sysfs found a battery or a supply — so a battery-less box never waits
        if ps.get("on_ac") is not None and (ps.get("has_battery") or not hint):
            return {"state": "ac" if ps["on_ac"] else "battery", "source": "sysfs", "battery": ps.get("battery")}
    if hint and hint.get("source") == "desktop":
        return {"state": "battery" if hint["on_battery"] else "ac", "source": "desktop", "battery": hint.get("battery")}
    if not platform.startswith("linux"):
        p = _os_power()
        if p in ("ac", "battery"):
            return {"state": p, "source": "os", "battery": None}
    if hint:
        return {"state": "battery" if hint["on_battery"] else "ac", "source": hint.get("source") or "browser",
                "battery": hint.get("battery")}
    return {"state": "unknown", "source": "", "battery": None}


_OS_CACHE: Dict[str, Any] = {"at": 0.0, "v": None}


def _os_power(ttl: float = 10.0) -> Optional[str]:
    """Windows / macOS reading (gpu.power: a ctypes call / ``pmset``), cached for a few seconds — the Jobs window
    polls every second."""
    if time.time() - _OS_CACHE["at"] < ttl:
        return _OS_CACHE["v"]
    try:
        from .gpu import power
        v = power()
    except Exception:  # noqa: BLE001
        v = None
    _OS_CACHE.update(at=time.time(), v=v)
    return v


def on_battery() -> bool:
    """True only when the computer is known to run on battery (unknown → False: never hold an export on a guess)."""
    return state()["state"] == "battery"
