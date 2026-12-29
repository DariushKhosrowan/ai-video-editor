"""Vibe music → an Output device of the user's choice, incl. the laptop speakers hidden by a mic in the combo jack.

* audio_out.py (Linux helper, every command mocked): parsing pactl / amixer, the four ways in order (port → automute →
  pro-audio → alsa-sink) each on a fake sound system where only that way works, --next, --off restoring everything,
  the default output never moved, never sudo (the command is printed), the outputs list, diagnose, the CLI
* vibe_server.py: the server-side fallback player (fades, volume, ducking, crossfade, watchdog) with fake processes
* vibe-music.js in node: setSinkId only on the vibe player's own AudioContext, applied late, fallback when the device is
  gone, outputs merged / remembered by id + label, the plan (page vs server), the router moving a playing track
* the Studio endpoints and the static wiring (only the vibe player is ever moved; the take stays mic-only)
"""
import json
import re
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest

from khordegir import audio_out as ao
from khordegir import music as mu
from khordegir import vibe_server as vs
from khordegir.project import PKG_DIR

ROOT = Path(__file__).resolve().parents[1]
LIVE_UI = PKG_DIR / "live_ui"
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
needs_node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")

CARD = "alsa_card.pci-0000_00_1f.3"
SINK = "alsa_output.pci-0000_00_1f.3.analog-stereo"
HDMI = "alsa_output.pci-0000_00_1f.3.hdmi-stereo"
SRC = "alsa_input.pci-0000_00_1f.3.analog-stereo"
PRO_OUT = "alsa_output.pci-0000_00_1f.3.pro-output-0"
PRO_IN = "alsa_input.pci-0000_00_1f.3.pro-input-0"


class FakeSystem:
    """A laptop with a BOYA mic in the combo jack: one analog sink with Speakers (flagged unavailable) + Headphones ports.
    Flags decide which way can work: port_sticks / sticks_after_restart, automute, pro_audio, pcm_free."""

    def __init__(self, tmp, port_sticks=True, sticks_after_restart=True, automute=True, pro_audio=True, pcm_free=False,
                 wp="0.5.6", grab_default=False, amixer_denied=False, pipewire=True):
        self.port_sticks, self.sticks_after_restart, self.automute, self.pro_audio = port_sticks, sticks_after_restart, automute, pro_audio
        self.wp, self.grab_default, self.amixer_denied, self.pipewire = wp, grab_default, amixer_denied, pipewire
        self.active_port = "analog-output-headphones"
        self.profile = "output:analog-stereo+input:analog-stereo"
        self.automute_item = "Enabled"
        self.speaker = {"pct": 40, "on": False}
        self.master = {"pct": 30, "on": True}
        self.default_sink, self.default_source = SINK, SRC
        self.modules = {}
        self.restarted = 0
        self.calls = []
        self.proc = tmp / "proc"
        (self.proc / "card0" / "pcm0p" / "sub0").mkdir(parents=True)
        (self.proc / "cards").write_text(" 0 [PCH            ]: HDA-Intel - HDA Intel PCH\n                      HDA Intel PCH at 0xb1210000 irq 140\n")
        (self.proc / "card0" / "pcm0p" / "sub0" / "status").write_text("closed\n" if pcm_free else "state: RUNNING\n")
        (self.proc / "card0" / "codec#0").write_text("Codec: Realtek ALC256\nAddress: 0\nVendor Id: 0x10ec0256\nSubsystem Id: 0x10431a1f\n"
                                                    "Node 0x14 [Pin Complex] wcaps 0x40058d: Stereo Amp-Out\n  Pincap 0x00010014: OUT EAPD Detect\n"
                                                    "  Pin Default 0x90170110: [Fixed] Speaker at Int N/A\n  Pin-ctls: 0x40: OUT\n"
                                                    "Node 0x21 [Pin Complex] wcaps 0x40058d: Stereo Amp-Out\n  Pin Default 0x03211020: [Jack] HP Out at Ext Left\n"
                                                    "  Pin-ctls: 0xc0: OUT HP\nNode 0x02 [Audio Output] wcaps 0x41d: Stereo Amp-Out\n")

    # -- pactl text
    def _sinks(self):
        out = []
        if self.profile == "pro-audio":
            out.append(f"Sink #60\n\tState: SUSPENDED\n\tName: {PRO_OUT}\n\tDescription: Built-in Audio Pro\n\tProperties:\n\t\talsa.card = \"0\"\n"
                       "\t\tdevice.bus = \"pci\"\n")
        else:
            sp_av = "not available"  # the plug is in: jack detection flags Speakers unavailable whichever port is active
            out.append(f"Sink #48\n\tState: SUSPENDED\n\tName: {SINK}\n\tDescription: Built-in Audio Analog Stereo\n\tDriver: PipeWire\n"
                       "\tProperties:\n\t\talsa.card = \"0\"\n\t\tdevice.bus = \"pci\"\n\t\tdevice.description = \"Built-in Audio Analog Stereo\"\n"
                       f"\tPorts:\n\t\tanalog-output-speaker: Speakers (type: Speaker, priority: 10000, availability group: Legacy 3, {sp_av})\n"
                       "\t\tanalog-output-headphones: Headphones (type: Headphones, priority: 9900, availability group: Legacy 2, available)\n"
                       f"\tActive Port: {self.active_port}\n\tFormats:\n\t\tpcm\n")
            out.append(f"Sink #50\n\tName: {HDMI}\n\tDescription: Built-in Audio Digital Stereo (HDMI)\n\tProperties:\n\t\talsa.card = \"0\"\n"
                       "\tPorts:\n\t\thdmi-output-0: HDMI / DisplayPort (type: HDMI, priority: 5900, not available)\n\tActive Port: hdmi-output-0\n")
        out.append("Sink #70\n\tName: bluez_output.00_1B_66_AA_BB_CC.1\n\tDescription: JBL Flip 5\n\tProperties:\n\t\tdevice.bus = \"bluetooth\"\n")
        for mid, (kind, name, desc, master) in self.modules.items():
            out.append(f"Sink #{100 + int(mid) % 100}\n\tName: {name}\n\tDescription: {desc}\n\tOwner Module: {mid}\n\tProperties:\n\t\tdevice.description = \"{desc}\"\n")
        return "".join(out)

    def _cards(self):
        prof = ("\t\tpro-audio: Pro Audio (sinks: 1, sources: 1, priority: 1, available: yes)\n" if self.pro_audio else "")
        return (f"Card #47\n\tName: {CARD}\n\tDriver: alsa\n\tProperties:\n\t\talsa.card = \"0\"\n\t\tdevice.description = \"Built-in Audio\"\n"
                "\tProfiles:\n\t\toff: Off (sinks: 0, sources: 0, priority: 0, available: yes)\n"
                "\t\toutput:analog-stereo+input:analog-stereo: Analog Stereo Duplex (sinks: 1, sources: 1, priority: 6565, available: yes)\n"
                + prof + f"\tActive Profile: {self.profile}\n"
                "\tPorts:\n\t\tanalog-output-speaker: Speakers (type: Speaker, priority: 10000, latency offset: 0 usec, not available)\n"
                "\t\t\tProperties:\n\t\t\t\tport.type = \"speaker\"\n"
                "\t\tanalog-output-headphones: Headphones (type: Headphones, priority: 9900, latency offset: 0 usec, available)\n")

    def _sources(self):
        if self.profile == "pro-audio":
            return f"Source #61\n\tName: {PRO_IN}\n\tDescription: Built-in Audio Pro\n\tProperties:\n\t\talsa.card = \"0\"\n"
        return f"Source #49\n\tName: {SRC}\n\tDescription: Built-in Audio Analog Stereo\n\tProperties:\n\t\talsa.card = \"0\"\n"

    def _short_sinks(self):
        names = [SINK, HDMI] if self.profile != "pro-audio" else [PRO_OUT]
        names += [m[1] for m in self.modules.values()]
        return "".join(f"{i}\t{n}\tPipeWire\ts16le 2ch 48000Hz\tSUSPENDED\n" for i, n in enumerate(names))

    def _amixer_get(self, ctl):
        if ctl == "Auto-Mute Mode":
            return f"Simple mixer control 'Auto-Mute Mode',0\n  Capabilities: enum\n  Items: 'Disabled' 'Enabled'\n  Item0: '{self.automute_item}'\n"
        v = self.speaker if ctl == "Speaker" else self.master
        return (f"Simple mixer control '{ctl}',0\n  Capabilities: pvolume pswitch\n  Front Left: Playback {v['pct'] * 87 // 100} [{v['pct']}%] [-10.00dB] "
                f"[{'on' if v['on'] else 'off'}]\n")

    def __call__(self, args, timeout=15.0):
        self.calls.append(list(args))
        a = list(args)
        if a[0] == "sudo":
            raise AssertionError("never sudo")
        if a[0] == "pactl":
            sub = a[1:]
            if sub == ["info"]:
                srv = "PulseAudio (on PipeWire 1.0.5)" if self.pipewire else "pulseaudio"
                return 0, f"Server String: /run/user/1000/pulse/native\nServer Name: {srv}\nDefault Sink: {self.default_sink}\nDefault Source: {self.default_source}\n", ""
            if sub == ["list", "cards"]:
                return 0, self._cards(), ""
            if sub == ["list", "sinks"]:
                return 0, self._sinks(), ""
            if sub == ["list", "sources"]:
                return 0, self._sources(), ""
            if sub == ["list", "short", "sinks"]:
                return 0, self._short_sinks(), ""
            if sub[0] == "set-sink-port":
                if sub[1] != SINK or self.profile == "pro-audio":
                    return 1, "", "Failure: No such entity"
                if self.port_sticks or (self.restarted and self.sticks_after_restart and self.rule_exists()):
                    self.active_port = sub[2]
                return 0, "", ""
            if sub[0] == "set-card-profile":
                if sub[2] == "pro-audio" and not self.pro_audio:
                    return 1, "", "Failure: No such entity"
                self.profile = sub[2]
                return 0, "", ""
            if sub[0] == "set-default-source":
                self.default_source = sub[1]
                return 0, "", ""
            if sub[0] == "set-default-sink":
                self.default_sink = sub[1]
                return 0, "", ""
            if sub[0] == "load-module":
                kv = dict(x.split("=", 1) for x in sub[2:])
                if sub[1] == "module-alsa-sink" and (self.proc / "card0/pcm0p/sub0/status").read_text().strip() != "closed":
                    return 1, "", "Failure: Module initialization failed"
                mid = str(536870913 + len(self.modules))
                desc = re.search(r"device.description='([^']*)'", kv.get("sink_properties", "")).group(1)
                self.modules[mid] = (sub[1], kv["sink_name"], desc, kv.get("master"))
                if self.grab_default:
                    self.default_sink = kv["sink_name"]
                return 0, mid + "\n", ""
            if sub[0] == "unload-module":
                self.modules.pop(sub[1], None)
                return 0, "", ""
            if sub == ["--version"]:
                return 0, "pactl 16.1\nCompiled with libpulse 16.1.0\n", ""
            return 1, "", "unknown"
        if a[0] == "amixer":
            card, rest = a[2], a[3:]
            if card != "0":
                return 1, "", "Invalid card number"
            if rest == ["scontrols"]:
                ctl = ["Master", "Headphone", "Speaker", "PCM", "Capture"] + (["Auto-Mute Mode"] if self.automute else [])
                return 0, "".join(f"Simple mixer control '{c}',0\n" for c in ctl), ""
            if rest == ["scontents"]:
                return 0, self._amixer_get("Master") + (self._amixer_get("Auto-Mute Mode") if self.automute else ""), ""
            if rest[0] == "sget":
                if rest[1] == "Auto-Mute Mode" and not self.automute:
                    return 1, "", "Unable to find simple control 'Auto-Mute Mode',0"
                return 0, self._amixer_get(rest[1]), ""
            if rest[0] == "sset":
                if self.amixer_denied:
                    return 1, "", "amixer: Control hw:0 open error: Permission denied"
                ctl = rest[1]
                if ctl == "Auto-Mute Mode":
                    self.automute_item = rest[2]
                else:
                    v = self.speaker if ctl == "Speaker" else self.master
                    for x in rest[2:]:
                        if x.endswith("%"):
                            v["pct"] = int(x[:-1])
                        elif x in ("unmute", "mute"):
                            v["on"] = x == "unmute"
                return 0, "", ""
        if a[0] == "wireplumber":
            if not self.wp:
                return 127, "", "wireplumber: not installed"
            return 0, f"wireplumber\nCompiled with libwireplumber {self.wp}\nLinked with libwireplumber {self.wp}\n", ""
        if a[0] == "pipewire":
            return 0, "pipewire\nCompiled with libpipewire 1.0.5\n", ""
        if a[0] == "systemctl":
            self.restarted += 1
            self.active_port = "analog-output-headphones"  # a restart re-detects the jack
            return 0, "", ""
        if a[0] == "wpctl":
            return 0, "PipeWire 'pipewire-0' [1.0.5]\n", ""
        return 127, "", a[0] + ": not installed"

    def rule_exists(self):
        d = self.cfg / "wireplumber"
        return any(d.rglob(ao.RULE_NAME + "*"))


@pytest.fixture
def fake(tmp_path, monkeypatch):
    made = {}

    def make(**kw):
        fs = FakeSystem(tmp_path, **kw)
        fs.cfg = tmp_path / "xdg"
        monkeypatch.setattr(ao, "RUN", fs)
        monkeypatch.setattr(ao, "PROC", fs.proc)
        monkeypatch.setattr(ao, "PLATFORM", "linux")
        monkeypatch.setattr(ao, "SLEEP", lambda s: None)
        monkeypatch.setenv("XDG_CONFIG_HOME", str(fs.cfg))
        monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "khcfg"))
        made["fs"] = fs
        return fs
    return make


def _cmds(fs, prefix):
    return [c for c in fs.calls if c[:len(prefix)] == prefix]


# ------------------------------------------------------------------ parsing + status
def test_parse_pactl_ports_availability_and_status(fake):
    fs = fake()
    sinks = ao.parse_pactl(fs._sinks(), "Sink")
    a = sinks[0]
    assert a["name"] == SINK and a["active_port"] == "analog-output-headphones" and a["props"]["alsa.card"] == "0"
    sp = [p for p in a["ports"] if ao.is_speaker_port(p)][0]
    assert sp["name"] == "analog-output-speaker" and sp["available"] is False and sp["type"] == "Speaker"
    hp = [p for p in a["ports"] if ao.is_jack_port(p)][0]
    assert hp["available"] is True
    card = ao.parse_pactl(fs._cards(), "Card")[0]
    assert card["active_profile"].startswith("output:analog") and any(p["name"] == "pro-audio" for p in card["profiles"])
    assert ao.parse_amixer_get(fs._amixer_get("Auto-Mute Mode")) == {"items": ["Disabled", "Enabled"], "item": "Enabled"}
    assert ao.parse_amixer_get(fs._amixer_get("Speaker")) == {"pct": 40, "on": False}
    st = ao.status()
    assert st["speakers_hidden"] and st["speakers"][0]["shared_with_jack"] and st["speakers"][0]["port_available"] is False
    assert "hidden" in st["message"]


def test_outputs_list_every_output_and_laptop_speakers_even_when_hidden(fake):
    fake()
    o = ao.outputs()
    assert o["jack_in_use"] is True
    by = {x["id"]: x for x in o["outputs"]}
    assert by["speakers"]["virtual"] and by["speakers"]["sink"] == ao.SINK_NAME and "hidden by the jack" in by["speakers"]["label"]
    assert by["pulse:" + SINK]["kind"] == "jack" and by["pulse:" + SINK]["label"].endswith("— Headphones")
    assert by["pulse:" + HDMI]["kind"] == "hdmi" and by["pulse:bluez_output.00_1B_66_AA_BB_CC.1"]["kind"] == "bluetooth"
    assert o["outputs"][0]["id"] == "speakers"  # laptop speakers first


# ------------------------------------------------------------------ the ways, each on a system where it is the one that works
def test_way_1_port_forced_rule_written_named_sink_default_kept(fake):
    fs = fake(grab_default=True)
    rep = ao.speakers_on()
    assert rep["ok"] and rep["method"] == "port" and rep["tried"] == ["port"]
    assert ["pactl", "set-sink-port", SINK, "analog-output-speaker"] in fs.calls and fs.active_port == "analog-output-speaker"
    rule = fs.cfg / "wireplumber" / "wireplumber.conf.d" / f"{ao.RULE_NAME}.conf"
    txt = rule.read_text()
    assert "api.acp.auto-port = false" in txt and f'device.name = "{CARD}"' in txt and "monitor.alsa.rules" in txt
    assert fs.restarted == 0  # the port stayed: no WirePlumber restart
    (kind, name, desc, master), = fs.modules.values()
    assert kind == "module-remap-sink" and name == ao.SINK_NAME and desc == "Laptop speakers" and master == SINK
    assert fs.default_sink == SINK  # the new sink grabbed the default → put back: only the vibe music moves
    assert any("one sink" in n for n in rep["notes"]) and "Laptop speakers" in rep["message"] and rep["more"]
    assert not _cmds(fs, ["amixer", "-c", "0", "sset"])  # stopped at the first way that worked
    st = ao.status()
    assert st["our_sink"] and st["active"] and st["method"] == "port"
    assert not any(c[0] == "sudo" for c in fs.calls)


def test_way_1_port_flips_back_then_wireplumber_04_rule_and_restart(fake):
    fs = fake(port_sticks=False, wp="0.4.17")
    rep = ao.speakers_on()
    assert rep["ok"] and rep["method"] == "port" and fs.restarted == 1
    assert ["systemctl", "--user", "restart", "wireplumber"] in fs.calls
    lua = fs.cfg / "wireplumber" / "main.lua.d" / f"{ao.RULE_NAME}.lua"
    assert '["api.acp.auto-port"] = false' in lua.read_text() and CARD in lua.read_text()
    assert len(_cmds(fs, ["pactl", "set-sink-port"])) == 2 and fs.active_port == "analog-output-speaker"


def test_way_2_automute_when_the_port_never_stays(fake):
    fs = fake(port_sticks=False, sticks_after_restart=False)
    rep = ao.speakers_on()
    assert rep["ok"] and rep["method"] == "automute" and rep["tried"] == ["port", "automute"]
    assert ["amixer", "-c", "0", "sset", "Auto-Mute Mode", "Disabled"] in fs.calls
    assert fs.automute_item == "Disabled" and fs.speaker == {"pct": 80, "on": True} and fs.master["pct"] == 60
    assert ao.SINK_NAME in [m[1] for m in fs.modules.values()]


def test_way_3_pro_audio_moves_the_mic_default_and_names_the_output(fake):
    fs = fake(port_sticks=False, sticks_after_restart=False, automute=False)
    rep = ao.speakers_on()
    assert rep["ok"] and rep["method"] == "pro-audio" and rep["tried"] == ["port", "automute", "pro-audio"]
    assert ["pactl", "set-card-profile", CARD, "pro-audio"] in fs.calls and fs.profile == "pro-audio"
    assert fs.default_source == PRO_IN and rep["mic_changed"] and rep["mic_source"]["name"] == PRO_IN
    (kind, name, desc, master), = fs.modules.values()
    assert kind == "module-remap-sink" and master == PRO_OUT and desc == "Laptop speakers"
    assert any("renamed the mic" in n for n in rep["notes"])


def test_way_4_alsa_sink_only_when_the_pcm_is_free(fake):
    fs = fake(port_sticks=False, sticks_after_restart=False, automute=False, pro_audio=False, pcm_free=True)
    rep = ao.speakers_on()
    assert rep["ok"] and rep["method"] == "alsa-sink" and not rep["more"]
    (kind, name, desc, master), = fs.modules.values()
    assert kind == "module-alsa-sink" and name == ao.SINK_NAME
    assert ["pactl", "load-module", "module-alsa-sink", "device=hw:0,0", f"sink_name={ao.SINK_NAME}",
            "sink_properties=device.description='Laptop speakers'"] in fs.calls


def test_nothing_works_says_hardware_and_hdajackretask(fake):
    fs = fake(port_sticks=False, sticks_after_restart=False, automute=False, pro_audio=False, pcm_free=False)
    rep = ao.speakers_on()
    assert not rep["ok"] and rep["tried"] == list(ao.METHODS)
    assert "hdajackretask" in rep["message"] and "Jack detection" in rep["message"] and "USB" in rep["message"]
    assert not fs.modules and not any(c[0] == "sudo" for c in fs.calls)


def test_next_tries_the_way_after_the_last_one(fake):
    fs = fake()
    assert ao.speakers_on()["method"] == "port"
    rep = ao.speakers_on(next_way=True)
    assert rep["method"] == "automute" and rep["tried"] == ["automute"] and fs.automute_item == "Disabled"
    assert len(fs.modules) == 1  # "Laptop speakers" is not made twice


def test_permission_denied_prints_the_root_command_never_runs_sudo(fake):
    fs = fake(port_sticks=False, sticks_after_restart=False, amixer_denied=True, pro_audio=False)
    rep = ao.speakers_on(start="automute")
    assert "sudo amixer -c 0 sset 'Auto-Mute Mode' Disabled" in rep["needs_root"]
    assert "need root" in rep["message"] and not any(c[0] == "sudo" for c in fs.calls)


def test_off_restores_everything(fake):
    fs = fake(port_sticks=False, wp="0.5.6")
    assert ao.speakers_on()["method"] == "port"  # port + rule + restart
    ao.speakers_on(next_way=True)                # + automute
    ao.speakers_on(next_way=True)                # + pro-audio
    assert fs.profile == "pro-audio" and fs.default_source == PRO_IN and fs.modules
    rep = ao.speakers_off()
    assert rep["ok"]
    assert fs.profile == "output:analog-stereo+input:analog-stereo" and fs.default_source == SRC
    assert fs.active_port == "analog-output-headphones" and fs.automute_item == "Enabled"
    assert fs.speaker == {"pct": 40, "on": False} and fs.master["pct"] == 30
    assert not fs.modules and not fs.rule_exists() and not ao.state_file().exists()
    assert ao.speakers_off()["message"] == "Nothing to undo."


def test_not_linux_and_diagnose(fake, monkeypatch):
    fs = fake()
    txt = ao.diagnose()
    for want in ("/proc/asound/cards", "Codec: Realtek ALC256", "Pin Default 0x03211020: [Jack] HP Out", "amixer -c 0 scontents",
                 "Auto-Mute Mode", "pipewire --version", "libwireplumber 0.5.6", "pactl list cards", "analog-output-speaker",
                 "not available", "khordegir status"):
        assert want in txt, want
    monkeypatch.setattr(ao, "PLATFORM", "win32")
    assert ao.status()["linux"] is False and ao.outputs()["outputs"] == [] and not ao.speakers_on()["ok"]


def test_cli_audio_speakers_and_diagnose(fake, capsys):
    from khordegir.cli import main
    fake()
    assert main(["audio", "speakers", "--status"]) == 0
    assert "flagged unavailable" in capsys.readouterr().out
    assert main(["audio", "speakers", "--on", "--json"]) == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["method"] == "port"
    assert main(["audio", "speakers", "--off"]) == 0
    assert "Put everything back" in capsys.readouterr().out
    assert main(["audio", "diagnose"]) == 0
    assert "Codec:" in capsys.readouterr().out


# ------------------------------------------------------------------ the server-side fallback player
class _FakeStdout:
    def __init__(self, val):
        self.val = val

    def read(self, n):
        return (self.val.to_bytes(2, "little", signed=True)) * (n // 2)


class _FakeProc:
    def __init__(self, val=0):
        self.stdout = _FakeStdout(val)
        self.stdin = self
        self.data = []
        self.killed = False

    def write(self, b):
        self.data.append(b)

    def close(self):
        pass

    def kill(self):
        self.killed = True


def _level(chunk):
    import array
    a = array.array("h", chunk)
    return a[0] if a else 0


def test_server_player_fades_ducks_crossfades_and_pauses():
    clock = [0.0]
    players, decoders = [], {}
    vals = {"/m/atlantis.mp3": 10000, "/m/healing.mp3": -10000}

    def spawn_dec(path):
        decoders.setdefault(path, 0)
        decoders[path] += 1
        return _FakeProc(vals[path])

    def spawn_player(sink):
        p = _FakeProc()
        p.sink = sink
        players.append(p)
        return p
    p = vs.ServerVibe(spawn_decoder=spawn_dec, spawn_player=spawn_player, clock=lambda: clock[0], threaded=False)
    p.set(volume=100, fade=1.0, duck=True)
    p.play("audionautix-atlantis", "/m/atlantis.mp3", sink=ao.SINK_NAME)
    assert players[0].sink == ao.SINK_NAME
    levels = [_level(p.step()) for _ in range(60)]  # 1.2 s at 20 ms
    assert levels[0] < levels[10] < levels[40] and levels[-1] == 10000  # 1 s fade in, then full
    p.voice(True)
    lv = [_level(p.step()) for _ in range(15)]
    assert abs(lv[-1] - 10000 * 10 ** (-10 / 20)) < 30 and p.state()["ducked"]
    p.voice(False)
    for _ in range(60):
        p.step()
    assert _level(p.step()) == 10000
    p.set(volume=50)
    for _ in range(15):
        p.step()
    assert _level(p.step()) == 2500  # the page's slider curve: 50 % → 0.25
    p.set_track("km-healing", "/m/healing.mp3")  # crossfade (≥ 0.5 s)
    mid = [_level(p.step()) for _ in range(60)]
    assert mid[0] > 0 and mid[-1] == -2500 and p.state()["track"] == "km-healing"
    p.pause()
    out = [_level(p.step()) for _ in range(60)]
    assert out[-1] == 0 and not p.state()["playing"]
    p.play("km-healing", "/m/healing.mp3", sink="")  # another output → a new player process on that sink
    assert players[-1].sink == "" and players[0].killed
    clock[0] += vs.WATCHDOG_S + 1  # the page stopped pinging → fades out by itself
    for _ in range(60):
        p.step()
    assert not p.state()["playing"]
    p.stop()
    assert p.state()["track"] == "km-healing" and p.player is None


def test_server_player_handle_and_player_command(monkeypatch, tmp_path):
    class P:
        def __init__(self):
            self.calls = []

        def set(self, *a):
            self.calls.append(("set",) + a)

        def play(self, track, path, sink):
            self.calls.append(("play", track, path, sink))

        def set_track(self, track, path):
            self.calls.append(("next", track, path))

        def pause(self):
            self.calls.append(("pause",))

        def voice(self, s):
            self.calls.append(("voice", s))

        def ping(self):
            self.calls.append(("ping",))

        def stop(self):
            self.calls.append(("stop",))

        def state(self):
            return {"mode": "server", "playing": True}
    pl = P()
    mf = lambda t: tmp_path / (t + ".mp3")  # noqa: E731
    r = vs.handle({"action": "play", "track": "audionautix-atlantis", "sink": ao.SINK_NAME, "volume": 40}, mf, pl)
    assert r["ok"] and ("play", "audionautix-atlantis", str(tmp_path / "audionautix-atlantis.mp3"), ao.SINK_NAME) in pl.calls
    vs.handle({"action": "voice", "speaking": True}, mf, pl)
    vs.handle({"action": "next", "track": "km-healing"}, mf, pl)
    assert ("voice", True) in pl.calls and pl.calls[-1][0] == "next"
    monkeypatch.setattr(vs.shutil, "which", lambda n: "/usr/bin/" + n if n == "pacat" else None)
    cmd = vs.player_cmd(ao.SINK_NAME)
    assert cmd[:2] == ["pacat", "--playback"] and f"--device={ao.SINK_NAME}" in cmd
    assert not any("--device" in x for x in vs.player_cmd(""))  # "" = system default
    monkeypatch.setattr(vs.shutil, "which", lambda n: "/usr/bin/" + n if n == "pw-cat" else None)
    assert vs.player_cmd("x")[-3:] == ["--target", "x", "-"]
    # it only ever writes to a PLAYBACK sink: never records, never a monitor source
    src = (PKG_DIR / "vibe_server.py").read_text()
    code = re.sub(r'"""[\s\S]*?"""|#[^\n]*', "", src)
    assert "--record" not in code and "monitor" not in code and "parec" not in code


# ------------------------------------------------------------------ the page player (node)
NODE_HARNESS = r"""
const fs = require("fs");
const mod = { exports: {} };
new Function("module", fs.readFileSync(process.argv[process.argv.length - 1], "utf8"))(mod);
const V = mod.exports;
const sinkCalls = [], elSink = [];
let failIds = new Set(["gone-device"]);
function node(kind) { return { kind, connect(o) { return o; }, gain: { value: 1, cancelScheduledValues() {}, setValueAtTime() {}, linearRampToValueAtTime(x) { this.value = x; } } }; }
class Ctx { constructor() { this.state = "running"; this.destination = node("dest"); this.currentTime = 0; }
  createGain() { return node("gain"); } createAnalyser() { return node("analyser"); } createMediaElementSource() { return node("el"); } resume() { return Promise.resolve(); } close() { return Promise.resolve(); }
  setSinkId(id) { sinkCalls.push(id); return failIds.has(id) ? Promise.reject(new Error("NotFoundError: device not found")) : Promise.resolve(); } }
class OldCtx extends Ctx {} OldCtx.prototype.setSinkId = undefined;
const makeAudio = () => ({ src: "", currentTime: 0, duration: NaN, paused: true, play() { this.paused = false; return Promise.resolve(); }, pause() { this.paused = true; },
  addEventListener() {}, setSinkId(id) { elSink.push(id); return Promise.resolve(); } });
const timers = { setInterval() { return 1; }, clearInterval() {}, setTimeout(f) { f(); return 0; }, clearTimeout() {} };
(async () => {
  const out = {};
  const ev = [];
  const p = V.create({ AudioContext: Ctx, makeAudio, timers, onChange: (e) => ev.push(e) });
  out.pending = await p.setSink("usb-speaker-1");          // before the player exists: applied when it is built
  p.play(); await new Promise((r) => setTimeout(r, 5));
  out.afterPlay = sinkCalls.slice();
  out.ok = await p.setSink("bt-1");
  out.gone = await p.setSink("gone-device");                // vanished → error, quietly back to the default
  out.sinkNow = p.sink; out.calls = sinkCalls.slice(); out.elSink = elSink.slice();
  // without setSinkId on the AudioContext (Firefox): a clear "unsupported"
  const q = V.create({ AudioContext: OldCtx, makeAudio, timers });
  q.play(); out.old = await q.setSink("x");
  out.supported = [V.sinkSupported({}, Ctx), V.sinkSupported({}, OldCtx), V.sinkSupported({ HTMLMediaElement: { prototype: { setSinkId() {} } } }, null)];
  // no Web Audio: the <audio> elements themselves move
  elSink.length = 0;
  const r = V.create({ AudioContext: null, makeAudio, timers }); r.play(); out.noWA = await r.setSink("hdmi-1"); out.noWAEls = elSink.slice();
  // outputs: server sinks + browser devices merged; remembered by id, then by label; missing → default
  const server = { outputs: [
    { id: "speakers", sink: "khordegir_speakers", label: "Laptop speakers (hidden by the jack — choosing it makes them available)", description: "Laptop speakers", kind: "speakers", virtual: true },
    { id: "pulse:alsa_output.a.analog-stereo", sink: "alsa_output.a.analog-stereo", label: "Built-in Audio Analog Stereo — Headphones", description: "Built-in Audio Analog Stereo", kind: "jack" },
    { id: "pulse:alsa_output.a.hdmi-stereo", sink: "alsa_output.a.hdmi-stereo", label: "Built-in Audio Digital Stereo (HDMI)", description: "Built-in Audio Digital Stereo (HDMI)", kind: "hdmi" } ] };
  const devs = [ { kind: "audiooutput", deviceId: "default", label: "Default - Built-in Audio Analog Stereo" },
    { kind: "audiooutput", deviceId: "d1", label: "Built-in Audio Analog Stereo" }, { kind: "audioinput", deviceId: "m1", label: "Mic" },
    { kind: "audiooutput", deviceId: "d9", label: "USB Audio Speaker" } ];
  const list = V.mergeOutputs(server, devs);
  out.merged = list.map((o) => [o.id, o.browserId || null, o.kind]);
  out.byId = V.resolveOutput(list, "pulse:alsa_output.a.hdmi-stereo", "").entry.id;
  out.byLabel = V.resolveOutput(list, "browser:old-id", "USB Audio Speaker");
  out.missing = V.resolveOutput(list, "browser:zzz", "Gone speaker");
  out.spkVirtual = V.resolveOutput(list, "speakers", "Laptop speakers").entry.virtual;
  const list2 = V.mergeOutputs({ outputs: [ { id: "pulse:khordegir_speakers", sink: "khordegir_speakers", label: "Laptop speakers", description: "Laptop speakers", kind: "speakers" } ] },
    [ { kind: "audiooutput", deviceId: "ks", label: "Laptop speakers" } ]);
  const real = V.resolveOutput(list2, "speakers", "Laptop speakers").entry;
  out.plans = [ V.planOutput(null, { setSink: true }), V.planOutput(list.find((o) => o.virtual), { setSink: true, server: true }),
    V.planOutput(real, { setSink: true, server: true }), V.planOutput(real, { setSink: false, server: true }),
    V.planOutput(list.find((o) => o.kind === "hdmi"), { setSink: true, server: true }), V.planOutput(real, { setSink: false, server: false }) ];
  // the router: a playing track moves to the server player (and back) with the same controls
  const posts = [];
  const post = (b) => { posts.push(b); return Promise.resolve({ ok: true, time: 1.5 }); };
  const R = V.createRouted({ AudioContext: Ctx, makeAudio, timers, post });
  R.set({ track: "audionautix-atlantis", volume: 50, fade: 3, duck: true });
  R.play();
  await R.route({ mode: "server", sink: "khordegir_speakers" });
  out.mode = R.mode(); out.webPausedAfterMove = !R.web.state().playing; out.srvPlaying = R.state().playing;
  out.firstPost = posts.find((b) => b.action === "play");
  R.voice(-20); R.voice(-18); out.voicePosts = posts.filter((b) => b.action === "voice").length; // only the transition
  R.setTrack("km-healing"); out.nextPost = posts[posts.length - 1];
  await R.route({ mode: "browser", browserId: "d1" });
  out.backMode = R.mode(); out.stopPost = posts.some((b) => b.action === "stop"); out.webPlaying = R.web.state().playing;
  out.lastSink = sinkCalls[sinkCalls.length - 1];
  console.log(JSON.stringify(out));
})();
"""


@needs_node
def test_page_player_output_device_merge_plan_and_router():
    r = subprocess.run(["node", "-e", NODE_HARNESS, str(LIVE_UI / "vibe-music.js")], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    o = json.loads(r.stdout.strip().splitlines()[-1])
    assert o["pending"]["pending"] is True and o["afterPlay"] == ["usb-speaker-1"]
    assert o["ok"] == {"ok": True}
    assert o["gone"]["ok"] is False and "not found" in o["gone"]["error"] and o["sinkNow"] == ""
    assert o["calls"] == ["usb-speaker-1", "bt-1", "gone-device", ""]
    assert o["elSink"] == []  # with Web Audio only the player's AudioContext moves, not the elements
    assert o["old"]["unsupported"] is True
    assert o["supported"] == [True, False, True]
    assert o["noWA"]["ok"] is True and o["noWAEls"] == ["hdmi-1", "hdmi-1"]
    assert o["merged"] == [["speakers", None, "speakers"], ["pulse:alsa_output.a.analog-stereo", "d1", "jack"],
                           ["pulse:alsa_output.a.hdmi-stereo", None, "hdmi"], ["browser:d9", "d9", "usb"]]
    assert o["byId"] == "pulse:alsa_output.a.hdmi-stereo"
    assert o["byLabel"]["entry"]["id"] == "browser:d9" and o["byLabel"]["relabel"] == "browser:d9"
    assert o["missing"] == {"entry": None, "missing": True} and o["spkVirtual"] is True
    p = o["plans"]
    assert p[0] == {"mode": "browser", "browserId": ""} and p[1]["mode"] == "enable"
    assert p[2] == {"mode": "browser", "browserId": "ks"} and p[3] == {"mode": "server", "sink": "khordegir_speakers"}
    assert p[4] == {"mode": "server", "sink": "alsa_output.a.hdmi-stereo"}  # a sink the browser doesn't list
    assert p[5]["unreachable"] is True
    assert o["mode"] == "server" and o["webPausedAfterMove"] and o["srvPlaying"]
    assert o["firstPost"]["sink"] == "khordegir_speakers" and o["firstPost"]["track"] == "audionautix-atlantis" and o["firstPost"]["volume"] == 50
    assert o["voicePosts"] == 1 and o["nextPost"] == {"volume": 50, "fade": 3, "duck": True, "action": "next", "track": "km-healing"}
    assert o["backMode"] == "browser" and o["stopPost"] and o["webPlaying"] and o["lastSink"] == "d1"


# ------------------------------------------------------------------ wiring: only the vibe player moves; defaults; reset
def test_static_wiring_only_the_vibe_music_moves():
    js = (LIVE_UI / "studio.js").read_text(encoding="utf-8")
    html = (LIVE_UI / "studio.html").read_text(encoding="utf-8")
    vibe = (LIVE_UI / "vibe-music.js").read_text(encoding="utf-8")
    assert "setSinkId" not in re.sub(r"//[^\n]*", "", js)  # the Studio never moves any other sound (mic monitor, previews …)
    assert "ctx.setSinkId(sinkId)" in vibe and "el.setSinkId(sinkId)" in vibe
    for el in ("vibeOut", "vibeOutNote", "vibeSpk", "vibeSpkNext", "vibeSpkOff", "vibeDiag", "vibeBleed"):
        assert f'id="{el}"' in html, el
    assert "System default" in js and "USB and Bluetooth speakers show up in the list by themselves" in html
    assert "it still ducks while you speak" in html
    assert "Chrome or the desktop app" in js  # the note when the browser has no setSinkId
    assert 'addEventListener("devicechange"' in js and "prefs.vibeOutPicked = true" in js
    for k in ("vibeOut", "vibeOutLabel", "vibeOutPicked"):
        assert k in mu.VIBE_DEFAULTS  # reset with the section (/^vibe/), autosaved with the other prefs
    assert mu.VIBE_DEFAULTS["vibeOut"] == "" and mu.VIBE_DEFAULTS["vibeOutPicked"] is False
    main = (ROOT.parent / "desktop" / "main.js").read_text(encoding="utf-8")
    assert len(re.findall(r'"speaker-selection"\]\.includes\(perm\)', main)) == 2  # request + check handler


# ------------------------------------------------------------------ endpoints
def _serve(app):
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@pytest.mark.skipif(not (DECK / "video.yaml").is_file(), reason="deck not present")
def test_endpoints(fake, tmp_path, monkeypatch):
    from khordegir.live import LiveApp
    fs = fake()
    dst = tmp_path / DECK.name
    shutil.copytree(DECK, dst, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "studio-prefs.json"))
    seen = []
    monkeypatch.setattr(vs, "handle", lambda body, mf, p=None: seen.append((body, str(mf("audionautix-atlantis")))) or {"ok": True, "mode": "server"})
    srv, base = _serve(LiveApp(dst))

    def post(path, body):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
        return json.loads(_NOPROXY.open(req, timeout=20).read())
    try:
        outs = json.loads(_NOPROXY.open(base + "/live/audio/outputs", timeout=20).read())
        assert outs["jack_in_use"] and outs["outputs"][0]["id"] == "speakers" and "server_player" in outs
        assert json.loads(_NOPROXY.open(base + "/live/audio/speakers", timeout=20).read())["speakers_hidden"]
        rep = post("/live/audio/speakers", {"action": "on"})
        assert rep["ok"] and rep["method"] == "port" and fs.active_port == "analog-output-speaker"
        assert post("/live/audio/speakers", {"action": "off"})["ok"] and fs.active_port == "analog-output-headphones"
        txt = _NOPROXY.open(base + "/live/audio/diagnose", timeout=20).read().decode()
        assert "Codec: Realtek ALC256" in txt
        assert post("/live/vibe/server", {"action": "play", "track": "audionautix-atlantis", "sink": "khordegir_speakers"})["ok"]
        assert seen[-1][0]["sink"] == "khordegir_speakers" and seen[-1][1].endswith(".mp3")
    finally:
        srv.shutdown()
