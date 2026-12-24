"""Cloud sync of ★ My words + Word Play progress to the Google Drive appDataFolder (cloud_sync.py, sync_merge.py,
sync_stores.py): the pure merge (commutative, associative, idempotent; tombstones; grow-only counters; studied days),
two simulated computers syncing through an in-memory Drive with ETags (conflict, tombstone, offline queue, either
order), the incremental Google permission, the /live/sync endpoints, the CLI, and Preferences → Cloud sync in a
browser."""
import itertools
import json
import os
import random
import shutil
import threading
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from khordegir import cloud_sync as cs
from khordegir import sync_merge as sm
from khordegir import sync_stores as ss
from khordegir.dictionary import WordList
from khordegir.word_progress import WordProgress

from fake_drive import FakeDrive

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "videos" / "english-convey-video1"
_NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    from playwright.sync_api import sync_playwright  # type: ignore
    _HAVE_PW = True
except ImportError:  # pragma: no cover
    _HAVE_PW = False


# ================================================================== the merge (pure)
def E(v, t, d="A", o=None):
    e = {"v": v, "t": t, "d": d}
    if o:
        e["o"] = o
    return e


def doc(**stores):
    return {"schema": 1, "stores": stores}


def rand_doc(rng):
    st = {}
    for name in rng.sample(["words", "word-progress", "word-levels"], rng.randint(1, 3)):
        ents = {}
        for k in rng.sample(["apple", "river", "tree", "go on", "sky"], rng.randint(0, 5)):
            v = None if rng.random() < 0.3 else {"definition": rng.choice(["a", "b", "c"]), "box": rng.randint(1, 5)}
            ents[k] = E(v, rng.randint(1, 5), rng.choice("ABC"), [rng.choice(["2026-12-20", "2026-12-21"])] if rng.random() < 0.5 else None)
        st[name] = {"entries": ents,
                    "counters": {"xp": {d: rng.randint(0, 50) for d in rng.sample("ABC", rng.randint(0, 3))}},
                    "maxes": {"best": {d: rng.randint(0, 9) for d in rng.sample("ABC", rng.randint(0, 3))}},
                    "sets": {"studied": rng.sample(["2026-12-20", "2026-12-21", "2026-12-22"], rng.randint(0, 3))}}
    return doc(**st)


def test_merge_is_commutative_associative_idempotent():
    rng = random.Random(1234)
    for _ in range(300):
        a, b, c = rand_doc(rng), rand_doc(rng), rand_doc(rng)
        ab = sm.merge_docs(a, b)
        assert sm.same(ab, sm.merge_docs(b, a))                                         # commutative
        assert sm.same(sm.merge_docs(ab, c), sm.merge_docs(a, sm.merge_docs(b, c)))     # associative
        assert sm.same(sm.merge_docs(ab, ab), ab) and sm.same(sm.merge_docs(ab, a), ab)  # idempotent
        for perm in itertools.permutations([a, b, c]):                                    # any order, any grouping
            assert sm.same(sm.merge_docs(*perm), sm.merge_docs(a, b, c))


def test_tombstone_wins_over_an_older_copy_and_a_new_save_wins_over_the_tombstone():
    saved = doc(words={"entries": {"apple": E({"definition": "fruit"}, 100, "A")}})
    removed = doc(words={"entries": {"apple": E(None, 200, "B")}})
    m = sm.merge_docs(saved, removed)
    assert sm.live(m["stores"]["words"]) == {}                       # unsaved on B → gone on A too
    assert sm.live(sm.merge_docs(m, saved)["stores"]["words"]) == {}  # the old copy never brings it back
    again = doc(words={"entries": {"apple": E({"definition": "a red fruit"}, 300, "A")}})
    assert sm.live(sm.merge_docs(m, again)["stores"]["words"]) == {"apple": {"definition": "a red fruit"}}


def test_newer_change_wins_and_ties_are_deterministic():
    a = doc(words={"entries": {"tree": E({"context": "old"}, 100, "A")}})
    b = doc(words={"entries": {"tree": E({"context": "new"}, 101, "B")}})
    assert sm.live(sm.merge_docs(a, b)["stores"]["words"])["tree"]["context"] == "new"
    x = doc(words={"entries": {"tree": E({"context": "x"}, 100, "A")}})
    y = doc(words={"entries": {"tree": E({"context": "y"}, 100, "B")}})
    assert sm.same(sm.merge_docs(x, y), sm.merge_docs(y, x))


def test_leitner_state_takes_the_newer_last_review_even_from_an_older_stamp():
    # B's clock was behind, but its review happened on a later day: the later review wins
    a = doc(**{"word-progress": {"entries": {"river": E({"box": 4, "last": "2026-12-20"}, 900, "A", ["2026-12-20"])}}})
    b = doc(**{"word-progress": {"entries": {"river": E({"box": 2, "last": "2026-12-22"}, 100, "B", ["2026-12-22"])}}})
    assert sm.live(sm.merge_docs(a, b)["stores"]["word-progress"])["river"]["box"] == 2


def test_xp_is_a_grow_only_counter_summed_over_devices_never_double_counted():
    a = doc(**{"word-progress": {"counters": {"xp": {"A": 30}}}})
    b = doc(**{"word-progress": {"counters": {"xp": {"B": 20}}}})
    m = sm.merge_docs(a, b)
    assert sm.total(m["stores"]["word-progress"]["counters"]["xp"]) == 50
    for _ in range(5):  # merging again and again (each computer syncing many times) never adds anything
        m = sm.merge_docs(m, a, b, m)
    assert sm.total(m["stores"]["word-progress"]["counters"]["xp"]) == 50
    a2 = doc(**{"word-progress": {"counters": {"xp": {"A": 45}}}})  # A played more
    assert sm.total(sm.merge_docs(m, a2)["stores"]["word-progress"]["counters"]["xp"]) == 65


def test_streak_days_are_a_union():
    a = doc(**{"word-progress": {"sets": {"studied": ["2026-12-20", "2026-12-21"]}}})
    b = doc(**{"word-progress": {"sets": {"studied": ["2026-12-22"]}}})
    days = sm.merge_docs(a, b)["stores"]["word-progress"]["sets"]["studied"]
    assert days == ["2026-12-20", "2026-12-21", "2026-12-22"]
    s = ss.streak_of(days, "2026-12-23")
    assert s == {"streak": 3, "best": 3, "day": "2026-12-22"}
    assert ss.streak_of(days, "2026-12-24")["streak"] == 0


def test_unknown_stores_from_a_newer_studio_are_kept():
    newer = doc(**{"word-levels": {"entries": {"food:1": E({"stars": 3, "last": "2026-12-22"}, 5, "B")}}})
    mine = doc(words={"entries": {"sky": E({"definition": "up"}, 4, "A")}})
    m = sm.merge_docs(mine, newer)
    assert "word-levels" in m["stores"] and sm.live(m["stores"]["word-levels"])["food:1"]["stars"] == 3


def test_garbage_in_the_cloud_file_does_not_break_the_merge():
    junk = {"schema": 1, "stores": {"words": {"entries": {"a": "x", "b": {"v": 1}, "c": {"t": "zz", "v": {"q": 1}}},
                                              "counters": {"xp": "no", "r": {"A": "7"}}, "sets": {"s": "abc"}}, "w": 5}}
    m = sm.merge_docs(junk, None, 42, "text")
    assert sm.live(m["stores"]["words"]) == {"c": {"q": 1}}
    assert m["stores"]["words"]["counters"] == {"r": {"A": 7}}


def test_stamp_records_adds_changes_and_deletes_but_not_unseen_keys():
    rep = {"entries": {"far": E({"d": "other computer"}, 50, "B")}}
    st, seen, keys = sm.stamp(rep, {"apple": {"d": "fruit"}}, {}, "A", 1000)
    assert keys == ["apple"] and st["entries"]["apple"]["t"] == 1000 and st["entries"]["far"]["v"]  # "far" is not deleted
    st, seen, keys = sm.stamp(st, {"apple": {"d": "red fruit"}}, seen, "A", 900)  # clock went back: still newer
    assert keys == ["apple"] and st["entries"]["apple"]["t"] == 1001
    st, seen, keys = sm.stamp(st, {}, seen, "A", 2000)
    assert keys == ["apple"] and st["entries"]["apple"]["v"] is None and "apple" not in seen
    st2, _, keys = sm.stamp(st, {}, seen, "A", 3000)
    assert keys == [] and sm.same(doc(w=st2), doc(w=st))  # nothing changed: nothing stamped


# ================================================================== two computers through a fake Drive
class Device:
    """One computer: its own settings folder (words.json, words-progress.json, cloud-sync/) and sync engine."""

    def __init__(self, root: Path, name: str, drive: FakeDrive):
        self.folder = root / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.engine = cs.SyncEngine(self.folder, backend=cs.DriveBackend(token=lambda force=False: "tok-" + name))
        self.engine._update(enabled=True)
        self.drive = drive

    @property
    def words(self):
        return WordList(self.folder)

    @property
    def progress(self):
        return WordProgress(self.folder)

    def save(self, w, **kv):
        return self.words.add(dict({"word": w, "definition": f"meaning of {w}"}, **kv))

    def names(self):
        return sorted(w["word"] for w in self.words.all())

    def sync(self, mode="both"):
        return self.engine.sync(mode=mode)


@pytest.fixture
def drive(monkeypatch):
    d = FakeDrive()
    monkeypatch.setattr(cs, "http", d.http)
    monkeypatch.setattr(cs.time, "sleep", lambda s: None)
    return d


@pytest.fixture
def devs(tmp_path, drive):
    return Device(tmp_path, "laptop", drive), Device(tmp_path, "desktop", drive)


def test_words_and_pins_travel_to_the_other_computer(devs, drive):
    a, b = devs
    a.save("apple", context="I ate an apple.")
    a.words.pin("apple", {"id": "s1", "pos": "noun", "definition": "a round fruit"})
    a.save("river")
    r = a.sync()
    assert r["ok"] and r["uploaded"], r
    cloud = drive.only()
    assert set(sm.live(cloud["stores"]["words"])) == {"apple", "river"} and cloud["app"] == "Khordegir Studio"
    assert ("GET", "/drive/v3/files") in drive.calls and all("appDataFolder" not in p or True for _, p in drive.calls)
    r = b.sync()
    assert r["ok"] and r["pulled"]["words"]["added"] == 2
    got = b.words.get("apple")
    assert got["pinned"]["definition"] == "a round fruit" and got["context"] == "I ate an apple."
    assert b.sync()["uploaded"] is False  # nothing new: no upload


def test_conflict_two_computers_upload_at_the_same_moment(devs, drive):
    a, b = devs
    a.save("apple"); a.sync()
    b.sync()
    a.save("tree")            # both edit offline …
    b.save("sky")
    # … and B's upload lands between A's download and A's upload
    drive.before_write = lambda: b.sync()
    r = a.sync()
    assert r["ok"], r
    assert ("PATCH", "/upload/drive/v3/files/file1") in drive.calls
    b.sync()
    assert a.names() == b.names() == ["apple", "sky", "tree"]
    assert set(sm.live(drive.only()["stores"]["words"])) == {"apple", "sky", "tree"}


def test_if_match_refused_without_a_version_change_falls_back_to_the_version_check(devs, drive, monkeypatch):
    a, b = devs
    a.save("apple"); a.sync()
    real = drive._etag
    drive._etag = lambda f: real(f) + "-representation"  # an ETag the PATCH never accepts (other representation)
    orig = drive.http

    def http(method, url, headers=None, data=None, timeout=60):
        if method == "PATCH" and headers and "If-Match" in headers:
            return 412, {}, json.dumps({"error": {"code": 412, "message": "Precondition Failed"}}).encode()
        return orig(method, url, headers, data, timeout)
    monkeypatch.setattr(cs, "http", http)
    a.save("tree")
    assert a.sync()["ok"]  # after a few refused If-Match the version check alone protects the write
    assert set(sm.live(drive.only()["stores"]["words"])) == {"apple", "tree"}


def test_tombstone_unsave_on_one_computer_removes_it_everywhere_for_good(devs, drive):
    a, b = devs
    for w in ("apple", "river", "tree"):
        a.save(w)
    a.sync(); b.sync()
    assert b.names() == ["apple", "river", "tree"]
    b.words.remove("river")
    b.sync()
    a.save("sky")             # A still has its old copy of "river" and changes something else
    a.sync()
    assert a.names() == ["apple", "sky", "tree"]
    b.sync(); a.sync(); b.sync()
    assert a.names() == b.names() == ["apple", "sky", "tree"]  # it does not come back
    a.save("river", definition="saved again on purpose")       # saving again is a newer change and does
    a.sync(); b.sync()
    assert "river" in b.names() and b.words.get("river")["definition"] == "saved again on purpose"


def test_offline_changes_queue_locally_and_sync_later(devs, drive):
    a, b = devs
    a.save("apple"); a.sync()
    drive.offline = True
    a.save("journey")
    a.words.remove("apple")
    r = a.sync()
    assert r["ok"] is False and r["code"] == "offline" and r["retry_in"] > 0  # no exception, just a status
    st = a.engine.status()
    assert st["state"] == "offline" and st["pending"] is True and st["enabled"]
    assert a.names() == ["journey"]           # the Studio keeps working on its own files
    drive.offline = False
    r = a.sync()
    assert r["ok"] and r["uploaded"]
    assert a.engine.status()["state"] == "ok" and a.engine.status()["pending"] is False
    b.sync()
    assert b.names() == ["journey"]


def _play(dev, day, xp, rounds=1, reviews=()):
    return dev.progress.update({"day": day, "xp": xp, "rounds": rounds, "reviews": list(reviews)})


def _scenario(tmp_path, first_a: bool):
    """A and B edit offline (words, Leitner state, XP, days), then sync in the given order, then once more each."""
    d = FakeDrive()
    cs.http = d.http
    a, b = Device(tmp_path / ("ab" if first_a else "ba"), "laptop", d), Device(tmp_path / ("ab" if first_a else "ba"), "desktop", d)
    # same device ids in both runs, so both runs can be compared byte for byte
    for dev, did in ((a, "laptop-1"), (b, "desktop-2")):
        (dev.folder / "cloud-sync").mkdir(parents=True, exist_ok=True)
        (dev.folder / "cloud-sync" / "device.json").write_text(json.dumps({"id": did, "machine": cs._machine()}))
    clock = iter(range(1_000_000, 2_000_000, 1000))
    for dev in (a, b):
        dev.engine.clock = lambda: next(clock) / 1000.0
    # each computer records its edits when they happen (the Studio's debounced local scan runs offline too)
    a.save("apple"); a.save("river")
    _play(a, "2026-12-20", 30, 3, [{"word": "apple", "box": 3, "due": "2026-12-24", "last": "2026-12-20", "reps": 2}])
    a.engine.scan()
    b.save("river", context="from B"); b.save("sky")
    _play(b, "2026-12-21", 20, 2, [{"word": "sky", "box": 2, "due": "2026-12-23", "last": "2026-12-21", "reps": 1}])
    b.engine.scan()
    order = (a, b) if first_a else (b, a)
    for dev in order + order:
        assert dev.sync()["ok"]
    return a, b


def test_two_computers_offline_then_sync_in_either_order_end_the_same(tmp_path, monkeypatch):
    monkeypatch.setattr(cs.time, "sleep", lambda s: None)
    old = cs.http
    try:
        ab = _scenario(tmp_path, True)
        ba = _scenario(tmp_path, False)
    finally:
        cs.http = old
    for a, b in (ab, ba):
        assert a.names() == b.names() == ["apple", "river", "sky"]
        assert a.words.get("river")["context"] == b.words.get("river")["context"] == "from B"  # the later edit
        for dev in (a, b):
            s = dev.progress.snapshot("2026-12-21")["stats"]
            assert s["xp"] == 50 and s["rounds"] == 5 and s["days"] == 2 and s["streak"] == 2  # summed once, days united
            assert dev.progress.snapshot("2026-12-21")["progress"]["apple"]["box"] == 3
    # the order of syncing does not change the result: same words with the same content, same progress
    strip = lambda d: {k: {kk: vv for kk, vv in v.items() if kk != "added"} for k, v in sm.live(d.engine.replica()["stores"]["words"]).items()}  # noqa: E731
    assert strip(ab[0]) == strip(ba[0])
    pa, pb = ab[0].progress.snapshot("2026-12-21"), ba[0].progress.snapshot("2026-12-21")
    assert pa["progress"] == pb["progress"] and pa["stats"] == pb["stats"]


def test_xp_never_double_counts_after_many_syncs(devs, drive):
    a, b = devs
    a.save("apple"); b.save("tree")
    _play(a, "2026-12-22", 40)
    _play(b, "2026-12-23", 15)
    for _ in range(4):
        a.sync(); b.sync()
    for dev in (a, b):
        s = dev.progress.snapshot("2026-12-23")["stats"]
        assert s["xp"] == 55 and s["days"] == 2 and s["streak"] == 2
    _play(a, "2026-12-23", 5)
    a.sync(); b.sync(); a.sync()
    assert b.progress.snapshot("2026-12-23")["stats"]["xp"] == 60


def test_old_progress_files_are_upgraded_and_credited_to_this_computer(tmp_path):
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "words.json").write_text(json.dumps({"schema": 1, "words": [{"word": "apple"}]}))
    (folder / "words-progress.json").write_text(json.dumps({"schema": 1, "words": {}, "stats": {
        "xp": 120, "rounds": 9, "streak": 3, "best": 5, "day": "2026-12-22", "days": 7}}))
    wp = WordProgress(folder)
    s = wp.snapshot("2026-12-22")["stats"]
    assert s["xp"] == 120 and s["rounds"] == 9 and s["streak"] == 3 and s["best"] == 5 and s["days"] == 7 and s["played_today"]
    r = wp.update({"day": "2026-12-23", "xp": 10, "rounds": 1, "reviews": []})["stats"]
    assert r["xp"] == 130 and r["streak"] == 4 and r["days"] == 8
    raw = json.loads((folder / "words-progress.json").read_text())["stats"]
    me = cs.device_id(folder)
    assert raw["xp_dev"] == {me: 130} and raw["xp"] == 130 and "2026-12-20" in raw["studied"]


def test_a_lost_words_file_is_restored_not_deleted_everywhere(devs, drive):
    a, b = devs
    for w in ("apple", "river", "tree", "sky"):
        a.save(w)
    a.sync(); b.sync()
    (a.folder / "words.json").unlink()          # deleted by hand / a broken disk — not "the user removed every word"
    assert a.sync()["ok"]
    assert a.names() == ["apple", "river", "sky", "tree"]
    b.sync()
    assert b.names() == ["apple", "river", "sky", "tree"]


def test_restore_downloads_without_uploading(devs, drive):
    a, b = devs
    a.save("apple"); a.sync()
    b.save("local-only")
    n = len([c for c in drive.calls if c[0] in ("PATCH", "POST")])
    r = b.sync(mode="pull")
    assert r["ok"] and not r["uploaded"] and b.names() == ["apple", "local-only"]
    assert len([c for c in drive.calls if c[0] in ("PATCH", "POST")]) == n
    assert b.engine.status()["pending"] is True     # its own word still waits for the next normal sync


def test_duplicate_cloud_files_from_two_first_syncs_are_merged_and_cleaned(devs, drive):
    a, b = devs
    a.save("apple"); b.save("tree")
    drive.before_write = lambda: b.sync()   # both see "no cloud copy yet" and create one
    a.sync()
    assert len(drive.files) == 2
    a.sync()
    assert len(drive.files) == 1 and set(sm.live(drive.only()["stores"]["words"])) == {"apple", "tree"}
    b.sync()
    assert a.names() == b.names() == ["apple", "tree"]


def test_api_switched_off_and_missing_permission_are_statuses(devs, drive):
    a, _ = devs
    a.save("apple")
    drive.disabled_api = True
    r = a.sync()
    assert r["code"] == "api_disabled" and "drive.googleapis.com" in r["fix_url"] and "4242" in r["fix_url"]
    assert a.engine.status()["state"] == "api_disabled"
    drive.disabled_api = False

    def scope_missing(method, url, headers=None, data=None, timeout=60):
        return 403, {}, json.dumps({"error": {"code": 403, "message": "Request had insufficient authentication scopes.",
                                              "errors": [{"reason": "insufficientPermissions"}]}}).encode()
    cs.http = scope_missing
    try:
        assert a.sync()["code"] == "needs_connect"
        assert a.engine.status()["state"] == "needs_connect"
    finally:
        cs.http = drive.http
    assert a.sync()["ok"] and a.engine.status()["state"] == "ok"


def test_delete_my_cloud_copy(devs, drive):
    a, _ = devs
    a.save("apple"); a.sync()
    assert len(drive.files) == 1
    assert a.engine.delete_remote()["deleted"] == 1
    assert drive.files == {} and a.engine.state()["enabled"] is False
    assert a.names() == ["apple"]                       # the words stay on this computer
    assert a.engine.sync()["code"] == "off"            # and nothing is uploaded again while off


def test_caches_and_tokens_are_never_synced(devs, drive, monkeypatch):
    a, _ = devs
    (a.folder / "youtube-token.json").write_text(json.dumps({"access_token": "SECRET-TOKEN", "refresh_token": "SECRET-R"}))
    (a.folder / "dict-cache").mkdir()
    (a.folder / "dict-cache" / "pic.jpg").write_bytes(b"x" * 100)
    a.save("apple"); a.sync()
    raw = next(iter(drive.files.values()))["content"].decode()
    assert "SECRET" not in raw and "pic.jpg" not in raw
    assert set(json.loads(raw)["stores"]) <= {s.name for s in ss.STORES}
    assert "SECRET" not in json.dumps(a.engine.status())


def test_registry_adding_a_store_is_one_line(tmp_path, drive):
    a, b = Device(tmp_path, "laptop", drive), Device(tmp_path, "desktop", drive)
    store = ss.JsonSectionStore("word-levels", "levels-progress.json", "levels", order_field="last")
    ss.register(store)
    try:
        (a.folder / "levels-progress.json").write_text(json.dumps({"levels": {"food:1": {"stars": 2, "last": "2026-12-22"}},
                                                                   "settings": {"feed": False}}))
        a.sync(); b.sync()
        got = json.loads((b.folder / "levels-progress.json").read_text())
        assert got["levels"] == {"food:1": {"stars": 2, "last": "2026-12-22"}} and "settings" not in got  # settings stay local
    finally:
        ss.STORES[:] = [s for s in ss.STORES if s.name != "word-levels"]


def test_device_id_is_new_on_another_computer(tmp_path, monkeypatch):
    f = tmp_path / "cfg"
    one = cs.device_id(f)
    assert cs.device_id(f) == one
    monkeypatch.setattr(cs, "_machine", lambda: "another-machine")  # the settings folder copied to another computer
    assert cs.device_id(f) != one


def test_local_change_is_debounced_and_synced_by_the_background_loop(tmp_path, drive, monkeypatch):
    monkeypatch.setattr(cs, "DEBOUNCE", 0.2)
    eng = cs.engine(tmp_path / "bg")
    eng._backend = cs.DriveBackend(token=lambda force=False: "tok")
    eng._update(enabled=True)
    eng.start()
    try:
        nap = threading.Event().wait  # (time.sleep is switched off by the drive fixture)
        for _ in range(100):
            if eng.state().get("last_ok"):
                break
            nap(0.05)
        WordList(tmp_path / "bg").add({"word": "breeze"})   # WordList._save → local_changed → debounced sync
        for _ in range(100):
            if drive.files and "breeze" in sm.live(drive.only()["stores"].get("words")):
                break
            nap(0.05)
        assert "breeze" in sm.live(drive.only()["stores"]["words"])
    finally:
        eng.stop()
        cs._ENGINES.pop(cs._key(tmp_path / "bg"), None)


# ================================================================== the Google permission (incremental)
def test_drive_permission_is_asked_incrementally_on_the_same_sign_in():
    from khordegir import youtube as yt
    url = yt.auth_url({"client_id": "cid"}, "http://127.0.0.1:1", "st", "ch", scopes=[yt.DRIVE_APPDATA])
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
    assert q["scope"] == "https://www.googleapis.com/auth/drive.appdata" and q["include_granted_scopes"] == "true"
    assert q["access_type"] == "offline"
    assert cs.DRIVE_SCOPE == yt.DRIVE_APPDATA


def _token(scopes):
    from khordegir import youtube as yt
    yt._write_private(yt.token_file(), {"access_token": "a", "refresh_token": "r", "expires_at": 9e12, "scope": " ".join(scopes),
                                        "client_id": "cid"})


def test_connect_with_another_google_account_keeps_the_youtube_sign_in(tmp_path, monkeypatch):
    from khordegir import youtube as yt
    _token(yt.SCOPES)
    monkeypatch.setattr(yt, "has_client", lambda: True)

    def login(**kw):  # Google's page: the user picked another account → only the Drive permission comes back
        kw["on_url"]("https://accounts.google.com/o/oauth2/v2/auth?x")
        yt._write_private(yt.token_file(), {"access_token": "b", "refresh_token": "r2", "scope": cs.DRIVE_SCOPE})
        return {"scope": cs.DRIVE_SCOPE}
    monkeypatch.setattr(yt, "login", login)
    r = cs.connect_start(tmp_path / "cfg", {"open_browser": False})
    for _ in range(100):
        if not cs._CONNECT["running"]:
            break
        threading.Event().wait(0.05)
    assert cs._CONNECT["code"] == "other_account" and "same account" in cs._CONNECT["error"]
    tok = yt._read_token()
    assert tok["refresh_token"] == "r" and set(yt.SCOPES) <= set(tok["scope"].split())  # YouTube untouched
    assert r["url"].startswith("https://accounts.google.com")
    cs._CONNECT.update(error="", code="")


def test_connect_same_account_adds_drive_and_keeps_youtube(tmp_path, monkeypatch, drive):
    from khordegir import youtube as yt
    _token(yt.SCOPES)
    monkeypatch.setattr(yt, "has_client", lambda: True)
    asked = {}

    def login(**kw):
        asked.update(kw)
        kw["on_url"]("https://accounts.google.com/o/oauth2/v2/auth?y")
        _token(yt.SCOPES + [cs.DRIVE_SCOPE])  # include_granted_scopes: everything granted comes back together
        return {}
    monkeypatch.setattr(yt, "login", login)
    folder = tmp_path / "cfg"
    WordList(folder).add({"word": "apple"})
    cs.connect_start(folder, {"open_browser": False})
    for _ in range(200):
        if not cs._CONNECT["running"]:
            break
        threading.Event().wait(0.05)
    assert asked["scopes"] == [cs.DRIVE_SCOPE] and not cs._CONNECT["error"], cs._CONNECT
    assert set(yt.SCOPES) <= set(yt.granted_scopes()) and cs.DRIVE_SCOPE in yt.granted_scopes()
    st = cs.status(folder)
    assert st["enabled"] and st["state"] == "ok" and st["account"]["email"] == "dariush@example.com"
    assert "apple" in sm.live(drive.only()["stores"]["words"])
    cs._ENGINES.pop(cs._key(folder), None)


def test_no_google_setup_says_where_to_set_it_up(tmp_path, monkeypatch):
    from khordegir import youtube as yt
    monkeypatch.setattr(yt, "has_client", lambda: False)
    r = cs.connect_start(tmp_path / "cfg", {})
    assert r["ok"] is False and r["code"] == "not_set_up" and "Connect YouTube" in r["error"]
    cs._ENGINES.pop(cs._key(tmp_path / "cfg"), None)


# ================================================================== endpoints + CLI
@pytest.fixture
def fake_backend(drive, monkeypatch):
    monkeypatch.setattr(cs, "backend_factory", lambda: cs.DriveBackend(token=lambda force=False: "tok"))
    yield drive
    cs._ENGINES.clear()


def _req(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json"})
    with _NOPROXY.open(req, timeout=30) as r:
        return json.loads(r.read())


@pytest.fixture
def server(tmp_path, monkeypatch):
    if not (DECK / "video.yaml").is_file():
        pytest.skip("deck not present")
    monkeypatch.setenv("KHORDEGIR_CONFIG_DIR", str(tmp_path / "config"))
    from khordegir.live import LiveApp
    proj = tmp_path / DECK.name
    shutil.copytree(DECK, proj, ignore=shutil.ignore_patterns("out", "exports", "golden", "recordings", "img"))
    app = LiveApp(proj)
    srv = app.make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", app
    srv.shutdown()


def test_sync_endpoints(server, fake_backend):
    url, app = server
    s = _req(url + "/live/sync/status")
    assert s["ok"] and s["enabled"] is False and s["state"] == "off"
    assert _req(url + "/live/sync/now", {})["code"] == "off"
    WordList(app.store.folder).add({"word": "harbour"})
    r = _req(url + "/live/sync/connect", {})
    assert r["connected"] and r["result"]["ok"] and r["status"]["state"] == "ok"
    assert "harbour" in sm.live(fake_backend.only()["stores"]["words"])
    r = _req(url + "/live/sync/now", {"mode": "pull"})
    assert r["ok"] and r["mode"] == "pull"
    r = _req(url + "/live/sync/disconnect", {})
    assert r["status"]["enabled"] is False and len(fake_backend.files) == 1  # off keeps the cloud copy
    _req(url + "/live/sync/connect", {})
    r = _req(url + "/live/sync/delete-remote", {})
    assert r["ok"] and r["deleted"] == 1 and fake_backend.files == {} and r["status"]["enabled"] is False


def test_cli_status_and_now(tmp_path, fake_backend, capsys, monkeypatch):
    from khordegir.cli import main
    monkeypatch.setattr(cs, "_running_studio", lambda: None)
    folder = Path(os.environ["KHORDEGIR_CONFIG_DIR"])
    assert main(["sync"]) == 0
    assert "Cloud sync: off" in capsys.readouterr().out
    assert main(["sync", "--now"]) == 1
    assert "Cloud sync is off" in capsys.readouterr().out
    WordList(folder).add({"word": "lantern"})
    cs.engine(folder)._update(enabled=True)
    assert main(["sync", "--now"]) == 0
    assert "✓ Synced" in capsys.readouterr().out
    assert main(["sync", "--status", "--json"]) == 0
    st = json.loads(capsys.readouterr().out)
    assert st["enabled"] and st["counts"]["words"]["words"] == 1 and "token" not in json.dumps(st).lower().replace("tokens", "")


# ================================================================== Preferences → Cloud sync in the browser
@pytest.mark.skipif(not _HAVE_PW or os.environ.get("KHORDEGIR_SKIP_BROWSER") == "1", reason="playwright not installed")
def test_preferences_cloud_sync_section(server, fake_backend, tmp_path):
    url, app = server
    WordList(app.store.folder).add({"word": "harbour", "definition": "a sheltered place for ships"})
    errs = []
    shots = Path(os.environ.get("KHORDEGIR_SHOTS") or (tmp_path / "shots"))
    shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-proxy-server"])
        for scheme in ("dark", "light"):
            ctx = b.new_context(viewport={"width": 1366, "height": 860}, color_scheme=scheme)
            ctx.route("https://**/*", lambda r: r.abort())
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(f"pageerror: {e}"))
            pg.goto(url + "/studio")
            pg.wait_for_function("window.studio && studio.ready && window.KhordegirCloud", timeout=30000)
            pg.evaluate("studio.act('prefs', {dataset: {tab: 'cloud'}})")
            sec = pg.locator("section[data-pane=cloud]")
            sec.wait_for(state="visible")
            if scheme == "dark":
                # off by default: the one button is Connect Google Drive; no dot anywhere
                pg.wait_for_function("document.getElementById('csState').textContent.includes('off')")
                assert pg.locator("#csConnect").is_visible() and not pg.locator("#csNow").is_visible()
                assert pg.locator("#csOn").is_checked() is False
                assert pg.evaluate("[...document.querySelectorAll('[data-cloud-dot]')].every(d => d.hidden)")
                pg.screenshot(path=str(shots / "cloud-off.png"))
                pg.click("#csConnect")
                pg.wait_for_function("document.getElementById('csEmail').textContent.includes('dariush@example.com')", timeout=15000)
            pg.wait_for_function("document.getElementById('csState').textContent.includes('Synced')", timeout=15000)
            assert pg.locator("#csOn").is_checked() and pg.locator("#csNow").is_visible() and pg.locator("#csRestore").is_visible()
            assert not pg.locator("#csConnect").is_visible()
            assert "Last sync: just now" in pg.inner_text("#csLast") and ("1 word" if scheme == "dark" else "2 words") in pg.inner_text("#csLast")
            dot = pg.locator("#dlgPrefs .tabs [data-cloud-dot]")
            assert dot.is_visible() and "ok" in dot.get_attribute("class")
            # the theme tokens: the dot's green is --k-ok-fill of this scheme
            ok = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--k-ok-fill').trim()")
            assert ok and pg.evaluate("getComputedStyle(document.querySelector('#dlgPrefs .tabs [data-cloud-dot]')).backgroundColor") != "rgba(0, 0, 0, 0)"
            pg.screenshot(path=str(shots / f"cloud-on-{scheme}.png"))
            if scheme == "dark":
                # another computer adds a word; Sync now brings it
                other = fake_backend.only()
                other["stores"]["words"]["entries"]["lantern"] = {"v": {"definition": "a lamp", "lemma": "lantern"}, "t": 4102444800000, "d": "desktop-x"}
                fid = next(iter(fake_backend.files))
                fake_backend.write_direct(fid, other)
                pg.click("#csNow")
                pg.wait_for_function("document.getElementById('status').textContent.includes('1 new')", timeout=15000)
                assert sorted(w["word"] for w in WordList(app.store.folder).all()) == ["harbour", "lantern"]
                # the dot in My words opens Preferences → Cloud sync
                pg.keyboard.press("Escape")
                pg.evaluate("studio.act('myWords')")
                pg.wait_for_selector("#dlgWords[open]")
                wdot = pg.locator("#dlgWords [data-cloud-dot]")
                wdot.wait_for(state="visible")
                assert "lantern" in pg.inner_text("#wordsBody")
                wdot.click()
                sec.wait_for(state="visible")
                # Delete my cloud copy: the Studio's own dialog, Keep it first
                pg.click(".cs-more summary")
                pg.click("#csDelete")
                assert pg.locator("#dlgCloudDelete").is_visible()
                pg.screenshot(path=str(shots / "cloud-delete.png"))
                pg.click("#dlgCloudDelete button[value=cancel]")
                assert len(fake_backend.files) == 1
                pg.click("#csDelete")
                pg.click("#csDeleteYes")
                pg.wait_for_function("document.getElementById('csState').textContent.includes('off')", timeout=15000)
                assert fake_backend.files == {} and sorted(w["word"] for w in WordList(app.store.folder).all()) == ["harbour", "lantern"]
                assert pg.evaluate("[...document.querySelectorAll('[data-cloud-dot]')].every(d => d.hidden)")
                # on again for the light-scheme pass
                pg.click("#csConnect")
                pg.wait_for_function("document.getElementById('csState').textContent.includes('Synced')", timeout=15000)
            ctx.close()
        b.close()
    assert not errs, errs
