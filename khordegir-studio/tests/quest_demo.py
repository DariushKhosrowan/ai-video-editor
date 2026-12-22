"""Demo data for the Creator Quest page (used by the Chromium test and for screenshots; no network).

    python3 tests/quest_demo.py out.png          # serve a seeded demo on a free port, screenshot /quest
"""
import json
import random
import sys
import threading
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from khordegir import creator_quest as cq  # noqa: E402
from khordegir.creator_api import CreatorHub, make_server, set_hub  # noqa: E402
from khordegir.youtube_stats import YouTubeStats  # noqa: E402


def demo_snapshot(today: date, now: float) -> dict:
    d = lambda n: (today - timedelta(days=n)).isoformat()  # noqa: E731
    titles = ["چرا همیشه «بله» می‌گوییم؟", "آزمایش اَش: فشار جمع", "پول خوشبختی می‌آورد؟", "ذهن تنبل ما", "اثر لنگر در خرید",
              "چرا دیر می‌خوابیم", "دروغ‌های کوچک روزانه", "قانون ۲۰ ثانیه"]
    vids = []
    for i, t in enumerate(titles):
        age = 3 + i * 7
        vids.append({"id": f"vid{i}", "title": t, "published": d(age), "views": [1840, 960, 2210, 1300, 870, 1120, 640, 1530][i],
                     "likes": [212, 88, 240, 131, 70, 101, 52, 160][i], "comments": [41, 12, 37, 22, 9, 16, 6, 25][i],
                     "views_48h": [612, 330, 540, 410, 280, 350, 190, 430][i],
                     "avg_view_pct": [52.4, 38.1, 47.9, 44.0, 36.5, 41.2, 33.0, 45.6][i]})
    return {"source": "youtube", "fetched_at": int(now), "channel": {"id": "UCdemo", "title": "خوردگیر · Khordegir", "subs": 1347, "views": 18420, "videos": 14},
            "videos": vids, "period": {"d7": {"views": 2380, "minutes": 9120, "avg_view_pct": 46.3, "subs_gained": 41, "subs_lost": 3},
                                       "d28": {"views": 7900, "minutes": 30100, "avg_view_pct": 43.0, "subs_gained": 128, "subs_lost": 9}},
            "daily": [{"date": d(27 - i), "views": int(180 + 90 * ((i * 7) % 5) + i * 9 + (260 if i in (24, 25) else 0))} for i in range(28)],
            "warnings": []}


def seed(cdir: Path, today: date = None, now: float = None) -> CreatorHub:
    """A creator dir that looks connected (client + token + fresh cache) with some history."""
    now = now or time.time()
    today = today or date.fromtimestamp(now)
    cdir.mkdir(parents=True, exist_ok=True)
    (cdir / "youtube-client.json").write_text(json.dumps({"installed": {"client_id": "demo.apps.googleusercontent.com", "client_secret": "x"}}))
    (cdir / "youtube-token.json").write_text(json.dumps({"refresh_token": "demo"}))
    snap = demo_snapshot(today, now)
    (cdir / "youtube-cache.json").write_text(json.dumps(snap, ensure_ascii=False))
    st, rng = cq.default_state(), random.Random(7)
    c = cq.Ctx(today=today - timedelta(days=1), now=now - 86400, rng=rng)
    cq.ingest_stats(st, {**snap, "videos": snap["videos"][1:]}, c)        # history first …
    st["xp"] += 420
    for q in cq.daily_quests(today - timedelta(days=1)):
        if q[4] == "self":
            cq.apply_action(st, {"type": "quest", "scope": "daily", "id": q[0]}, c)
    c2 = cq.Ctx(today=today, now=now, rng=rng, snapshot=snap)
    cq.ingest_stats(st, snap, c2)                                         # … then the newest upload arrives
    q = next(q for q in cq.daily_quests(today) if q[4] == "self")
    cq.apply_action(st, {"type": "quest", "scope": "daily", "id": q[0]}, c2)
    st["last_ingest"] = f"youtube:{snap['fetched_at']}"
    cq.save_state(st, cdir / "quest-state.json")

    def offline(*a):
        raise AssertionError("demo makes no network calls")
    return CreatorHub(cdir, yt=YouTubeStats(cdir, transport=offline), rng=random.Random(1))


def serve_demo(cdir: Path):
    set_hub(seed(cdir))
    srv = make_server("127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


if __name__ == "__main__":
    import tempfile
    from playwright.sync_api import sync_playwright
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "quest.png")
    width = int(sys.argv[2]) if len(sys.argv) > 2 else 1280
    with tempfile.TemporaryDirectory() as td:
        srv, base = serve_demo(Path(td))
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(base + "/quest")
            pg.wait_for_selector("#yt .stats3")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(out), full_page=True)
            b.close()
        srv.shutdown()
        print("errors:", errs)
        print("wrote", out)
