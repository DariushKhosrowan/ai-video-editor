"""Laptop speakers for the vibe music while a jack plug (e.g. a BOYA TRRS mic) is in the combo jack — Linux helper.

The problem: on most laptops the speakers and the 3.5 mm jack are two *ports* of ONE sound-card sink
("Built-in Audio Analog Stereo"). Plugging anything into the combo jack — even a microphone like the BOYA — trips the
jack detection: PipeWire / PulseAudio switch the sink to the Headphones port and mark the Speakers port "not
available", so pavucontrol greys it out and browsers can't pick it (they see sinks, not ports). Usually the hardware
path still works (changing the Speakers volume in pavucontrol is audible); only the availability flag hides it.

``python3 -m khordegir audio speakers --on`` tries these ways in order, stops at the first that takes, and says which:

  1. **port** — force the sink's Speakers port although it is flagged unavailable (``pactl set-sink-port``) and add a
     user-level WirePlumber rule (``api.acp.auto-port = false``) so jack events don't flip it back (WirePlumber is
     restarted — user level, no sudo — only when the port did not stay). Then a named sink "Laptop speakers" is added
     on top of it (``module-remap-sink``) so the Studio's Output device list shows it by that name. The system's
     default output device is NOT changed (if the new sink grabbed the default, the old default is put back).
  2. **automute** — ``amixer -c N sset 'Auto-Mute Mode' Disabled`` + unmute / raise 'Speaker' and 'Master', for codecs
     that silence the speakers themselves while the jack is in.
  3. **pro-audio** — the card's "Pro Audio" profile (raw PCMs, no jack logic) + "Laptop speakers" on its output.
     The mic source then gets a new name: the default input is moved to the card's pro input so recording follows.
  4. **alsa-sink** — last resort: ``module-alsa-sink device=hw:N,0`` named "Laptop speakers", only when that PCM is free.

``--next`` tries the way after the one used last (when you still hear nothing), ``--off`` undoes everything
(port, profile, auto-mute, mixer levels, default input/output, the rule file, loaded modules), ``--status`` reports.
``python3 -m khordegir audio diagnose`` prints everything worth pasting into a bug report.

Nothing here runs sudo. When a step needs root the exact command is printed instead. If the codec cuts the speakers
in hardware the report says so and explains hdajackretask (override the headphone pin's jack detection) or a
USB / Bluetooth speaker / USB sound card for the mic.

Every command goes through ``RUN`` (and files through ``PROC`` / ``wp_config_dir``) so the tests mock them.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

SINK_NAME = "khordegir_speakers"
SINK_DESC = "Laptop speakers"
RULE_NAME = "51-khordegir-speakers"
METHODS = ("port", "automute", "pro-audio", "alsa-sink")
METHOD_LABELS = {
    "port": "forced the Speakers port (ignoring the jack's 'unavailable' flag)",
    "automute": "turned the codec's Auto-Mute off and unmuted Speaker / Master",
    "pro-audio": "switched the card to the Pro Audio profile (no jack logic)",
    "alsa-sink": "opened the speaker PCM directly as its own sink",
}
PROC = Path("/proc/asound")
SLEEP: Callable[[float], None] = time.sleep


def _run_real(args: List[str], timeout: float = 15.0) -> Tuple[int, str, str]:
    if not shutil.which(args[0]):
        return 127, "", f"{args[0]}: not installed"
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=dict(os.environ, LC_ALL="C", LANG="C"))
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)


RUN: Callable[..., Tuple[int, str, str]] = _run_real
PLATFORM = sys.platform


def run(*args: str, timeout: float = 15.0) -> Tuple[int, str, str]:
    return RUN(list(args), timeout=timeout)


def wp_config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "wireplumber"


def state_file() -> Path:
    from .prefs_store import config_dir
    return config_dir() / "audio-speakers.json"


def _load_state() -> Dict[str, Any]:
    try:
        d = json.loads(state_file().read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(st: Dict[str, Any]) -> None:
    f = state_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, f)


# ------------------------------------------------------------------ parsing (pactl / amixer, LC_ALL=C text)
def _avail(s: str) -> Optional[bool]:
    s = s.lower()
    if "not available" in s or "available: no" in s:
        return False
    if re.search(r"\bavailable\b", s) and "unknown" not in s:
        return True
    return None


def parse_pactl(text: str, kind: str) -> List[Dict[str, Any]]:
    """`pactl list cards|sinks|sources` → [{index, name, description, props, ports, active_port, profiles, active_profile}]."""
    out: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, Any]] = None
    section = ""
    head = re.compile(r"^%s #(\d+)" % re.escape(kind), re.I)
    for raw in text.splitlines():
        m = head.match(raw)
        if m:
            cur = {"index": int(m.group(1)), "name": "", "description": "", "props": {}, "ports": [], "active_port": "",
                   "profiles": [], "active_profile": ""}
            out.append(cur)
            section = ""
            continue
        if cur is None or not raw.strip():
            continue
        depth = len(raw) - len(raw.lstrip("\t"))
        if depth == 0 and raw.startswith(" "):  # some pactl builds indent with spaces
            depth = (len(raw) - len(raw.lstrip(" "))) // 4 + 1
        line = raw.strip()
        if depth <= 1:
            section = ""
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            if k == "Name":
                cur["name"] = v
            elif k == "Description":
                cur["description"] = v
            elif k == "Active Port":
                cur["active_port"] = v
            elif k == "Active Profile":
                cur["active_profile"] = v
            elif k in ("Properties", "Ports", "Profiles"):
                section = k
        elif depth == 2 and section == "Properties":
            m = re.match(r'([\w.\-]+) = "(.*)"$', line)
            if m:
                cur["props"][m.group(1)] = m.group(2)
        elif depth == 2 and section == "Ports":
            m = re.match(r"([^\s:]+(?::[^\s:]+)*): (.*?) \((.*)\)$", line)
            if m:
                inner = m.group(3)
                t = re.search(r"type: (\w+)", inner)
                cur["ports"].append({"name": m.group(1), "description": m.group(2), "type": t.group(1) if t else "",
                                     "available": _avail(inner)})
        elif depth == 2 and section == "Profiles":
            m = re.match(r"(.+?): (.*?) \((.*)\)$", line)
            if m:
                cur["profiles"].append({"name": m.group(1), "description": m.group(2), "available": "available: no" not in m.group(3)})
    if kind.lower() == "card" and out and not out[0]["description"]:
        for c in out:
            c["description"] = c["props"].get("device.description", c["name"])
    return out


def parse_amixer_get(text: str) -> Dict[str, Any]:
    """`amixer sget X` → {items, item, pct, on} (whichever apply)."""
    d: Dict[str, Any] = {}
    m = re.search(r"Items: (.*)", text)
    if m:
        d["items"] = re.findall(r"'([^']*)'", m.group(1))
    m = re.search(r"Item0: '([^']*)'", text)
    if m:
        d["item"] = m.group(1)
    m = re.search(r"Playback .*?\[(\d+)%\]", text)
    if m:
        d["pct"] = int(m.group(1))
    sw = re.findall(r"\[(on|off)\]", text)
    if sw:
        d["on"] = "on" in sw
    return d


def is_speaker_port(p: Dict[str, Any]) -> bool:
    return p.get("type", "").lower() == "speaker" or "speaker" in p.get("name", "").lower()


def is_jack_port(p: Dict[str, Any]) -> bool:
    n = (p.get("type", "") + " " + p.get("name", "")).lower()
    return "headphone" in n or "headset" in n or "lineout" in n or "line-out" in n


# ------------------------------------------------------------------ reading the system
def _alsa_cards() -> List[int]:
    try:
        return [int(m.group(1)) for m in re.finditer(r"^\s*(\d+) \[", (PROC / "cards").read_text(), re.M)]
    except OSError:
        return []


def _card_of(dev: Dict[str, Any], cards: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    for k in ("alsa.card", "api.alsa.pcm.card", "api.alsa.card"):
        v = dev["props"].get(k)
        if v is not None:
            for c in cards:
                if c["props"].get("alsa.card") == v or c["props"].get("api.alsa.card") == v:
                    return c
    for c in cards:
        stem = c["name"].replace("alsa_card.", "", 1)
        if stem and stem in dev["name"]:
            return c
    return None


def _alsa_index(card: Optional[Dict[str, Any]]) -> Optional[int]:
    if not card:
        return None
    v = card["props"].get("alsa.card") or card["props"].get("api.alsa.card")
    try:
        return int(v) if v is not None else None
    except ValueError:
        return None


def snapshot() -> Dict[str, Any]:
    """Everything the steps need, read fresh."""
    snap: Dict[str, Any] = {"pactl": False, "amixer": False, "server": "", "cards": [], "sinks": [], "sources": [],
                            "default_sink": "", "default_source": "", "mixers": {}, "short_sinks": []}
    rc, out, _ = run("pactl", "info")
    if rc == 0:
        snap["pactl"] = True
        m = re.search(r"Server Name: (.*)", out)
        snap["server"] = m.group(1).strip() if m else ""
        m = re.search(r"Default Sink: (.*)", out)
        snap["default_sink"] = m.group(1).strip() if m else ""
        m = re.search(r"Default Source: (.*)", out)
        snap["default_source"] = m.group(1).strip() if m else ""
        snap["cards"] = parse_pactl(run("pactl", "list", "cards")[1], "Card")
        snap["sinks"] = parse_pactl(run("pactl", "list", "sinks")[1], "Sink")
        snap["sources"] = parse_pactl(run("pactl", "list", "sources")[1], "Source")
        snap["short_sinks"] = [ln.split("\t")[1] for ln in run("pactl", "list", "short", "sinks")[1].splitlines() if "\t" in ln]
    idx = sorted({i for i in (_alsa_index(c) for c in snap["cards"]) if i is not None} | set(_alsa_cards()))
    for i in idx:
        rc, out, _ = run("amixer", "-c", str(i), "scontrols")
        if rc != 0:
            continue
        snap["amixer"] = True
        names = re.findall(r"Simple mixer control '([^']*)'", out)
        mx: Dict[str, Any] = {"controls": names}
        for ctl in ("Auto-Mute Mode", "Speaker", "Master", "Headphone"):
            if ctl in names:
                mx[ctl] = parse_amixer_get(run("amixer", "-c", str(i), "sget", ctl)[1])
        snap["mixers"][str(i)] = mx
    return snap


def speaker_sinks(snap: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The sinks that have a Speakers port, with what the report needs about each."""
    out = []
    for s in snap["sinks"]:
        sp = [p for p in s["ports"] if is_speaker_port(p)]
        if not sp:
            continue
        card = _card_of(s, snap["cards"])
        out.append({"sink": s, "port": sp[0], "card": card, "alsa": _alsa_index(card),
                    "shared_with_jack": any(is_jack_port(p) for p in s["ports"])})
    return out


def _wp_version() -> Optional[Tuple[int, int]]:
    rc, out, err = run("wireplumber", "--version")
    m = re.search(r"libwireplumber (\d+)\.(\d+)", out + err) or re.search(r"(\d+)\.(\d+)\.\d+", out + err)
    return (int(m.group(1)), int(m.group(2))) if rc == 0 and m else None


def status() -> Dict[str, Any]:
    if not PLATFORM.startswith("linux"):
        return {"ok": False, "linux": False, "message": "The laptop-speakers helper is for Linux. On Windows / macOS choose the speakers in the Output device list."}
    snap = snapshot()
    st = _load_state()
    sps = speaker_sinks(snap)
    rep: Dict[str, Any] = {"ok": True, "linux": True, "pactl": snap["pactl"], "amixer": snap["amixer"], "server": snap["server"],
                           "active": bool(st.get("methods")), "method": (st.get("methods") or [None])[-1],
                           "our_sink": SINK_NAME in snap["short_sinks"], "default_sink": snap["default_sink"], "speakers": []}
    for x in sps:
        rep["speakers"].append({"sink": x["sink"]["name"], "description": x["sink"]["description"], "port": x["port"]["name"],
                                "port_available": x["port"]["available"], "active": x["sink"]["active_port"] == x["port"]["name"],
                                "shared_with_jack": x["shared_with_jack"], "card": x["card"]["name"] if x["card"] else None})
    hidden = [s for s in rep["speakers"] if s["port_available"] is False or not s["active"]]
    rep["speakers_hidden"] = bool(hidden) and not rep["our_sink"]
    if not snap["pactl"] and not snap["amixer"]:
        rep["message"] = "Neither pactl nor amixer is installed: sudo apt install pulseaudio-utils alsa-utils"
    elif rep["our_sink"]:
        rep["message"] = f"“{SINK_DESC}” is available as an output (way: {rep['method'] or 'set up earlier'})."
    elif hidden:
        s = hidden[0]
        rep["message"] = (f"The laptop speakers are hidden: {s['description']} is on its {'jack' if s['shared_with_jack'] else 'other'} port"
                          + (" and Speakers is flagged unavailable (something is in the jack)" if s["port_available"] is False else "")
                          + ". “Make laptop speakers available” fixes that.")
    elif rep["speakers"]:
        rep["message"] = "The laptop speakers are already the active output."
    else:
        rep["message"] = "No sink with a Speakers port was found (USB / Bluetooth speakers show up in the list by themselves)."
    return rep


def _kind(s: Dict[str, Any]) -> str:
    n = (s["name"] + " " + s["description"] + " " + s["props"].get("device.bus", "")).lower()
    port = next((p for p in s["ports"] if p["name"] == s["active_port"]), None)
    if s["name"] == SINK_NAME:
        return "speakers"
    if "bluez" in n or "bluetooth" in n:
        return "bluetooth"
    if "hdmi" in n or "displayport" in n or (port and "hdmi" in port["name"].lower()):
        return "hdmi"
    if "usb" in n:
        return "usb"
    if port and is_speaker_port(port):
        return "speakers"
    if port and is_jack_port(port):
        return "jack"
    return "other"


def valid_sink(sink: str, known: Optional[List[str]] = None) -> bool:
    """A playback sink name the Studio may write to: '' (the system default) or one of the listed output sinks —
    never a monitor or a recording source (the take only ever hears the microphone)."""
    if not sink:
        return True
    if sink.endswith(".monitor") or not all(c.isalnum() or c in "._-:" for c in sink) or len(sink) > 200:
        return False
    return known is None or sink in known


def outputs() -> Dict[str, Any]:
    """Every playback output for the Studio's Output device list — sinks (with their active port) plus a
    "Laptop speakers" entry while jack detection hides the Speakers port (choosing it runs ``speakers_on``)."""
    if not PLATFORM.startswith("linux"):
        return {"linux": False, "outputs": [], "jack_in_use": False}
    rc, out, _ = run("pactl", "info")
    if rc != 0:
        return {"linux": True, "pactl": False, "outputs": [], "jack_in_use": False}
    m = re.search(r"Default Sink: (.*)", out)
    default = m.group(1).strip() if m else ""
    cards = parse_pactl(run("pactl", "list", "cards")[1], "Card")
    sinks = parse_pactl(run("pactl", "list", "sinks")[1], "Sink")
    res, jack, ours = [], False, any(s["name"] == SINK_NAME for s in sinks)
    for s in sinks:
        port = next((p for p in s["ports"] if p["name"] == s["active_port"]), None)
        kind = _kind(s)
        label = s["description"] if s["name"] == SINK_NAME else s["description"] + (f" — {port['description']}" if port and len(s["ports"]) > 1 else "")
        res.append({"id": "pulse:" + s["name"], "sink": s["name"], "label": label, "description": s["description"], "kind": kind,
                    "port": port["name"] if port else "", "default": s["name"] == default, "available": port["available"] if port else None})
        sp = next((p for p in s["ports"] if is_speaker_port(p)), None)
        if sp and s["active_port"] != sp["name"]:
            jack = jack or sp["available"] is False or bool(port and is_jack_port(port))
            if not ours:
                card = _card_of(s, cards)
                res.append({"id": "speakers", "sink": SINK_NAME, "label": SINK_DESC + (" (hidden by the jack — choosing it makes them available)" if sp["available"] is False else ""),
                            "description": SINK_DESC, "kind": "speakers", "virtual": True, "of": s["name"], "card": card["name"] if card else "",
                            "available": sp["available"]})
                ours = True
    res.sort(key=lambda o: ("speakers", "jack", "usb", "bluetooth", "hdmi", "other").index(o["kind"]))
    return {"linux": True, "pactl": True, "outputs": res, "jack_in_use": jack, "default_sink": default}


# ------------------------------------------------------------------ the ways
class _Ctx:
    def __init__(self, st: Dict[str, Any]):
        self.st = st
        self.did: List[str] = []
        self.needs_root: List[str] = []
        self.notes: List[str] = []

    def cmd(self, *args: str, root_ok: bool = True) -> Tuple[int, str, str]:
        rc, out, err = run(*args)
        line = " ".join(f"'{a}'" if " " in a else a for a in args)
        self.did.append(("✓ " if rc == 0 else "✗ ") + line + ("" if rc == 0 else f"  ({(err or out).strip()[:160]})"))
        if rc != 0 and root_ok and re.search(r"permission denied|not permitted|access denied", (err + out), re.I):
            self.needs_root.append("sudo " + line)
        return rc, out, err

    def remember(self, key: str, sub: str, value: Any) -> None:
        d = self.st.setdefault(key, {})
        d.setdefault(sub, value)  # the ORIGINAL value: a second --on never overwrites it


def _keep_default_sink(cx: _Ctx, before: str) -> None:
    """A new sink can grab the system default; put the user's default back (only the vibe music should move)."""
    if not before:
        return
    rc, out, _ = run("pactl", "info")
    m = re.search(r"Default Sink: (.*)", out) if rc == 0 else None
    now = m.group(1).strip() if m else ""
    if now and now != before:
        cx.cmd("pactl", "set-default-sink", before)


def _add_named_sink(cx: _Ctx, master: str, snap: Dict[str, Any]) -> bool:
    """'Laptop speakers' as its own entry in the browser's output list, playing into ``master``."""
    if SINK_NAME in snap["short_sinks"]:
        return True
    rc, out, _ = cx.cmd("pactl", "load-module", "module-remap-sink", f"sink_name={SINK_NAME}", f"master={master}",
                        f"sink_properties=device.description='{SINK_DESC}'")
    if rc != 0:
        return False
    cx.st.setdefault("modules", []).append(out.strip())
    _keep_default_sink(cx, snap["default_sink"])
    return True


def _write_wp_rule(cx: _Ctx, card_name: str) -> Optional[Path]:
    ver = _wp_version()
    if not ver:
        return None
    base = wp_config_dir()
    if ver >= (0, 5):
        f = base / "wireplumber.conf.d" / f"{RULE_NAME}.conf"
        body = ("# Khordegir Studio: keep the laptop Speakers port selectable while a plug (mic) is in the combo jack.\n"
                "# Remove with: python3 -m khordegir audio speakers --off\n"
                "monitor.alsa.rules = [\n  {\n    matches = [ { device.name = \"%s\" } ]\n"
                "    actions = { update-props = { api.acp.auto-port = false, api.acp.auto-profile = false } }\n  }\n]\n") % card_name
    else:
        f = base / "main.lua.d" / f"{RULE_NAME}.lua"
        body = ("-- Khordegir Studio: keep the laptop Speakers port selectable while a plug (mic) is in the combo jack.\n"
                "-- Remove with: python3 -m khordegir audio speakers --off\n"
                "table.insert(alsa_monitor.rules, {\n  matches = { { { \"device.name\", \"equals\", \"%s\" } } },\n"
                "  apply_properties = { [\"api.acp.auto-port\"] = false, [\"api.acp.auto-profile\"] = false },\n})\n") % card_name
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")
    except OSError as e:
        cx.notes.append(f"Could not write the WirePlumber rule {f}: {e}")
        return None
    cx.st["wp_rule"] = str(f)
    cx.did.append(f"✓ wrote WirePlumber {ver[0]}.{ver[1]} rule {f} (api.acp.auto-port = false)")
    return f


def _sink_port(name: str) -> str:
    for s in parse_pactl(run("pactl", "list", "sinks")[1], "Sink"):
        if s["name"] == name:
            return s["active_port"]
    return ""


def way_port(cx: _Ctx, snap: Dict[str, Any]) -> bool:
    if not snap["pactl"]:
        cx.notes.append("pactl is missing (sudo apt install pulseaudio-utils).")
        return False
    sps = speaker_sinks(snap)
    if not sps:
        cx.notes.append("No sink has a Speakers port in the card's current profile.")
        return False
    x = sps[0]
    sink, port = x["sink"]["name"], x["port"]["name"]
    cx.st["shared_with_jack"] = x["shared_with_jack"]
    if x["sink"]["active_port"] != port:
        cx.remember("ports", sink, x["sink"]["active_port"])
        cx.cmd("pactl", "set-sink-port", sink, port)
    rule = _write_wp_rule(cx, x["card"]["name"]) if x["card"] and "pipewire" in snap["server"].lower() else None
    SLEEP(0.6)
    ok = _sink_port(sink) == port
    if not ok and rule:  # WirePlumber put the jack port back: restart it with the rule, then force the port again
        if cx.cmd("systemctl", "--user", "restart", "wireplumber", root_ok=False)[0] == 0:
            cx.st["wp_restarted"] = True
            SLEEP(2.0)
            cx.cmd("pactl", "set-sink-port", sink, port)
            SLEEP(0.6)
            ok = _sink_port(sink) == port
    if not ok:
        cx.notes.append(f"The Speakers port of {x['sink']['description']} did not stay selected.")
        return False
    if x["shared_with_jack"]:
        cx.notes.append(f"Speakers and the jack are two ports of one sink ({x['sink']['description']}): it now plays to the "
                        "speakers. The jack only has your mic, so nothing is lost; your mic still records from the jack.")
    return _add_named_sink(cx, sink, snap)


def way_automute(cx: _Ctx, snap: Dict[str, Any]) -> bool:
    if not snap["amixer"]:
        cx.notes.append("amixer is missing (sudo apt install alsa-utils).")
        return False
    done = False
    for i, mx in snap["mixers"].items():
        am = mx.get("Auto-Mute Mode")
        if not am:
            continue
        if am.get("item") != "Disabled" and "Disabled" in am.get("items", ["Disabled"]):
            cx.remember("automute", i, am.get("item"))
            cx.cmd("amixer", "-c", i, "sset", "Auto-Mute Mode", "Disabled")
        for ctl, floor in (("Speaker", 80), ("Master", 60)):
            v = mx.get(ctl)
            if not v:
                continue
            if v.get("on") is False or (v.get("pct") is not None and v["pct"] < floor):
                cx.remember("mixer", f"{i}/{ctl}", {"pct": v.get("pct"), "on": v.get("on")})
                cx.cmd("amixer", "-c", i, "sset", ctl, f"{max(floor, v.get('pct') or 0)}%", "unmute")
        got = parse_amixer_get(run("amixer", "-c", i, "sget", "Auto-Mute Mode")[1])
        spk = parse_amixer_get(run("amixer", "-c", i, "sget", "Speaker")[1]) if "Speaker" in mx else {"on": True}
        if got.get("item") == "Disabled" and spk.get("on") is not False:
            done = True
    if not done:
        cx.notes.append("No card has an 'Auto-Mute Mode' control that could be turned off." if not any(m.get("Auto-Mute Mode") for m in snap["mixers"].values())
                        else "Auto-Mute could not be turned off.")
        return False
    if snap["pactl"]:
        sps = speaker_sinks(snap)
        if sps:
            _add_named_sink(cx, sps[0]["sink"]["name"], snap)
    return True


def _pro_nodes(card: Dict[str, Any], devs: List[Dict[str, Any]], cards: List[Dict[str, Any]], kind: str) -> List[Dict[str, Any]]:
    mine = [d for d in devs if (_card_of(d, cards) or {}).get("name") == card["name"] and "pro-" + kind in d["name"]]
    return sorted(mine, key=lambda d: d["name"])


def way_pro_audio(cx: _Ctx, snap: Dict[str, Any]) -> bool:
    if not snap["pactl"]:
        return False
    cand = [c for c in snap["cards"] if any(p["name"] == "pro-audio" and p["available"] for p in c["profiles"])]
    sp_cards = {(_card_of(x["sink"], snap["cards"]) or {}).get("name") for x in speaker_sinks(snap)}
    cand.sort(key=lambda c: c["name"] not in sp_cards)
    if not cand:
        cx.notes.append("The card has no Pro Audio profile.")
        return False
    card = cand[0]
    if card["active_profile"] != "pro-audio":
        cx.remember("profiles", card["name"], card["active_profile"])
        if cx.cmd("pactl", "set-card-profile", card["name"], "pro-audio")[0] != 0:
            return False
        SLEEP(1.0)
    new = snapshot()
    outs = _pro_nodes(card, new["sinks"], new["cards"], "output")
    ins = _pro_nodes(card, new["sources"], new["cards"], "input")
    if not outs:
        cx.notes.append("Pro Audio gave no output node.")
        return False
    # the mic: its source has a new name now — move the default input to the card's pro input so recording follows
    old_src = snap["default_source"]
    if ins and old_src not in [s["name"] for s in new["sources"]]:
        cx.st.setdefault("default_source", old_src)
        cx.cmd("pactl", "set-default-source", ins[0]["name"])
        cx.st["mic_source"] = {"name": ins[0]["name"], "description": ins[0]["description"]}
        cx.notes.append(f"Pro Audio renamed the mic input: recording now uses “{ins[0]['description']}” (the default input). "
                        "If you picked a microphone by name in Preferences, pick it again (or System default).")
    cx.st["mic_changed"] = True
    return _add_named_sink(cx, outs[0]["name"], new)


def way_alsa_sink(cx: _Ctx, snap: Dict[str, Any]) -> bool:
    if not snap["pactl"]:
        return False
    xs = speaker_sinks(snap)
    idx = xs[0]["alsa"] if xs else next(iter(int(i) for i in snap["mixers"]), None)
    if idx is None:
        return False
    try:
        busy = (PROC / f"card{idx}" / "pcm0p" / "sub0" / "status").read_text().strip() != "closed"
    except OSError:
        busy = True
    if busy:
        cx.notes.append(f"hw:{idx},0 is busy (the sound server holds it), so it can't be opened a second time.")
        return False
    if SINK_NAME in snap["short_sinks"]:
        return True
    rc, out, _ = cx.cmd("pactl", "load-module", "module-alsa-sink", f"device=hw:{idx},0", f"sink_name={SINK_NAME}",
                        f"sink_properties=device.description='{SINK_DESC}'")
    if rc != 0:
        return False
    cx.st.setdefault("modules", []).append(out.strip())
    _keep_default_sink(cx, snap["default_sink"])
    return True


WAYS = {"port": way_port, "automute": way_automute, "pro-audio": way_pro_audio, "alsa-sink": way_alsa_sink}

HARDWARE_HELP = (
    "If you still hear nothing, the codec may cut the speakers in hardware while the jack is used. Two ways out:\n"
    "  • hdajackretask: sudo apt install alsa-tools-gui → run `hdajackretask` → pick your codec → find the pin whose "
    "current connection is “Headphone” (often 0x21) → tick “Override” and open “Advanced override” → set “Jack detection” "
    "to “Not present” (keep the mic pin as is) → “Apply now” (asks for your password) → test; if it works, “Install boot "
    "override”. Undo: “Remove boot override”.\n"
    "  • Or skip the jack: a USB / Bluetooth speaker (it shows up in the Output device list by itself), or a small USB "
    "sound card / USB-C adapter for the BOYA mic so the laptop jack stays free.")


def speakers_on(start: Optional[str] = None, next_way: bool = False) -> Dict[str, Any]:
    if not PLATFORM.startswith("linux"):
        return {"ok": False, "message": "This helper is for Linux."}
    st = _load_state()
    used = st.get("methods") or []
    order = list(METHODS)
    if next_way and used:
        i = METHODS.index(used[-1]) + 1 if used[-1] in METHODS else 0
        order = list(METHODS[i:])
    elif start:
        order = list(METHODS[METHODS.index(start):])
    cx = _Ctx(st)
    tried, ok_way = [], None
    for w in order:
        snap = snapshot()
        tried.append(w)
        try:
            ok = WAYS[w](cx, snap)
        except Exception as e:  # pragma: no cover - a helper must never crash the Studio
            cx.notes.append(f"{w}: {e}")
            ok = False
        if ok:
            ok_way = w
            if w not in used:
                used.append(w)
            break
    st["methods"] = used
    if used or st.get("ports") or st.get("automute") or st.get("profiles") or st.get("modules") or st.get("wp_rule"):
        _save_state(st)
    rep: Dict[str, Any] = {"ok": bool(ok_way), "method": ok_way, "tried": tried, "did": cx.did, "needs_root": cx.needs_root,
                           "notes": cx.notes, "sink": SINK_NAME, "sink_description": SINK_DESC,
                           "mic_source": st.get("mic_source"), "mic_changed": bool(st.get("mic_changed")),
                           "more": ok_way is not None and METHODS.index(ok_way) < len(METHODS) - 1}
    if ok_way:
        rep["message"] = (f"✓ {METHOD_LABELS[ok_way]}. “{SINK_DESC}” is now in the Output device list — the vibe music plays "
                          "there. Still silent? Try the next way.")
    else:
        rep["message"] = "✗ None of the ways made the laptop speakers available.\n" + HARDWARE_HELP
        rep["hardware_help"] = HARDWARE_HELP
    if cx.needs_root:
        rep["message"] += "\nThese need root — run them yourself if you want: " + " ; ".join(cx.needs_root)
    return rep


def speakers_off() -> Dict[str, Any]:
    st = _load_state()
    cx = _Ctx({})
    for mod in reversed(st.get("modules") or []):
        if mod:
            cx.cmd("pactl", "unload-module", mod)
    for card, prof in (st.get("profiles") or {}).items():
        if prof:
            cx.cmd("pactl", "set-card-profile", card, prof)
    if st.get("default_source"):
        cx.cmd("pactl", "set-default-source", st["default_source"])
    rule = st.get("wp_rule")
    if rule and Path(rule).exists():
        try:
            Path(rule).unlink()
            cx.did.append(f"✓ removed {rule}")
        except OSError as e:
            cx.did.append(f"✗ could not remove {rule}: {e}")
        if st.get("wp_restarted"):
            cx.cmd("systemctl", "--user", "restart", "wireplumber", root_ok=False)
            SLEEP(2.0)
    for sink, port in (st.get("ports") or {}).items():
        if port:
            cx.cmd("pactl", "set-sink-port", sink, port)
    for key, v in (st.get("mixer") or {}).items():
        card, ctl = key.split("/", 1)
        args = ["amixer", "-c", card, "sset", ctl]
        if v.get("pct") is not None:
            args.append(f"{v['pct']}%")
        if v.get("on") is not None:
            args.append("unmute" if v["on"] else "mute")
        cx.cmd(*args)
    for card, item in (st.get("automute") or {}).items():
        if item:
            cx.cmd("amixer", "-c", card, "sset", "Auto-Mute Mode", item)
    try:
        state_file().unlink()
    except OSError:
        pass
    return {"ok": True, "did": cx.did, "needs_root": cx.needs_root,
            "message": "Put everything back as it was." if cx.did else "Nothing to undo."}


# ------------------------------------------------------------------ diagnose
def diagnose() -> str:
    out: List[str] = []

    def sec(title: str, body: str) -> None:
        out.append(f"===== {title}\n{body.rstrip() or '(nothing)'}\n")

    try:
        sec("/proc/asound/cards", (PROC / "cards").read_text())
    except OSError as e:
        sec("/proc/asound/cards", str(e))
    for cd in sorted(PROC.glob("card*/codec#*")) if PROC.exists() else []:
        try:
            txt = cd.read_text(errors="replace")
        except OSError:
            continue
        keep, pin = [], False
        for ln in txt.splitlines():
            if ln.startswith(("Codec:", "Vendor Id:", "Subsystem Id:", "Address:")):
                keep.append(ln)
            if ln.startswith("Node "):
                pin = "Pin Complex" in ln
                if pin:
                    keep.append(ln)
            elif pin and re.match(r"\s+(Pin Default|Conn = |DefAssociation|Pin-ctls|Pincap|Unsolicited)", ln):
                keep.append(ln)
        sec(str(cd), "\n".join(keep))
    for c in _alsa_cards():
        rc, o, e = run("amixer", "-c", str(c), "scontents")
        sec(f"amixer -c {c} scontents", o if rc == 0 else e)
    for args in (("pipewire", "--version"), ("wireplumber", "--version"), ("pactl", "--version"), ("pactl", "info"),
                 ("pactl", "list", "cards"), ("pactl", "list", "sinks"), ("pactl", "list", "short", "sources"),
                 ("wpctl", "status")):
        rc, o, e = run(*args)
        sec(" ".join(args), o if rc == 0 else (e or f"exit {rc}"))
    try:
        sec("khordegir speakers state", json.dumps(_load_state(), indent=1))
        sec("khordegir status", json.dumps(status(), indent=1, ensure_ascii=False))
    except Exception as e:  # pragma: no cover
        sec("khordegir status", str(e))
    return "\n".join(out)


# ------------------------------------------------------------------ CLI
def add_parser(sub: Any) -> None:
    p = sub.add_parser("audio", help="Audio outputs (Linux): `audio speakers --on|--next|--off|--status` makes the laptop speakers "
                                     "usable for the Studio's vibe music while a mic is in the combo jack; `audio diagnose` prints the details")
    p.add_argument("what", choices=("speakers", "diagnose"))
    g = p.add_mutually_exclusive_group()
    g.add_argument("--on", action="store_true", help="Try the ways in order (port → automute → pro-audio → alsa-sink), stop at the first that works")
    g.add_argument("--next", action="store_true", help="Still silent? Try the way after the last one used")
    g.add_argument("--off", action="store_true", help="Undo everything the helper changed")
    g.add_argument("--status", action="store_true", help="(default) Show whether the speakers are hidden / available")
    p.add_argument("--method", choices=METHODS, default=None, help="With --on: start at this way")
    p.add_argument("--json", action="store_true", help="Machine-readable output")


def cli(args: Any) -> int:
    if args.what == "diagnose":
        print(diagnose())
        return 0
    if args.on:
        rep = speakers_on(start=args.method)
    elif args.next:
        rep = speakers_on(next_way=True)
    elif args.off:
        rep = speakers_off()
    else:
        rep = status()
    if args.json:
        print(json.dumps(rep, indent=1, ensure_ascii=False))
    else:
        for ln in rep.get("did") or []:
            print("  " + ln)
        for ln in rep.get("notes") or []:
            print("  · " + ln)
        for s in rep.get("speakers") or []:
            print(f"  {s['description']}: Speakers port {s['port']} — {'available' if s['port_available'] else 'flagged unavailable' if s['port_available'] is False else 'availability unknown'}"
                  f"{', active' if s['active'] else ''}{', shares the sink with the jack' if s['shared_with_jack'] else ''}")
        print(rep.get("message", ""))
    return 0 if rep.get("ok") else 1
