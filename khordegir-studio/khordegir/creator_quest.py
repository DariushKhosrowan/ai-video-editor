"""Creator Quest engine — the motivation layer behind ``/quest`` (stdlib only, pure functions + one JSON file).

Design goals (healthy motivation, no dark patterns):

* **Progress you can see**: XP + levels, progress bars toward the next real milestone (subs / views / videos),
  achievements with visible progress, a weekly recap.
* **Gentle streaks**: the streak counts *weeks* with an upload (default goal 1 / week, week starts Saturday).
  The current week is never "broken" while it is still running, and a missed week is covered automatically by a
  **freeze token** (start with 1, earn one every 4 kept weeks, hold at most 2). A broken streak is reported
  neutrally ("new streak starts with your next upload"), never with loss/shame copy.
* **Variable rewards without money**: surprise drops (creator tips, cosmetic page themes, small XP bonuses) with a
  pity counter so drops are never far apart. Purely cosmetic; can be switched off in settings.
* **Real stats**: :func:`ingest_stats` turns a normalised stats snapshot (YouTube API, manual entry or a YouTube
  Studio CSV export, see ``youtube_stats.py``) into uploads (→ streak), personal bests and achievements.
* **Momentum**: after a publish, a "start the next video" prompt with a small bonus if started within 48 h.
* **Stopping cues**: once today's quests are done the page says so and suggests resting; nothing nags.

State lives in ``<creator dir>/quest-state.json`` (gitignored, see :func:`creator_dir`). Everything here takes the
state dict, a ``today`` date / ``now`` timestamp and an optional ``random.Random`` so tests are deterministic.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

VERSION = 1
PKG_ROOT = Path(__file__).resolve().parent.parent  # khordegir-studio/


def creator_dir() -> Path:
    """Folder for the creator's local, private files (state, YouTube token + cache, OAuth client config)."""
    d = os.environ.get("KHORDEGIR_CREATOR_DIR")
    return Path(d).expanduser() if d else PKG_ROOT / ".creator"


# ------------------------------------------------------------------ levels
LEVEL_NAMES = [("تازه‌کار", "Rookie"), ("قصه‌گو", "Storyteller"), ("تدوین‌گر", "Editor"), ("کارگردان", "Director"),
               ("شوران", "Showrunner"), ("رئیس استودیو", "Studio Boss"), ("اسطوره", "Legend")]


def level_info(xp: int) -> Dict[str, Any]:
    """Level 1 needs 100 XP, each next level needs ×1.35 (rounded) more. Returns 1-based ``level``."""
    xp = max(0, int(xp))
    need, lvl, base = 100, 0, 0
    while xp >= base + need:
        base += need
        lvl += 1
        need = int(round(need * 1.35))
    fa, en = LEVEL_NAMES[min(lvl, len(LEVEL_NAMES) - 1)]
    return {"level": lvl + 1, "into": xp - base, "need": need, "xp": xp, "name_fa": fa, "name_en": en,
            "pct": round(100.0 * (xp - base) / need, 1)}


# ------------------------------------------------------------------ weeks + streak
WEEK_START = 5  # Saturday (Mon=0 … Sun=6); Persian week. Settings may override.


def as_date(x: Any) -> date:
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    s = str(x)[:10]
    return date.fromisoformat(s)


def week_start(d: Any, start: int = WEEK_START) -> date:
    d = as_date(d)
    return d - timedelta(days=(d.weekday() - start) % 7)


def week_id(d: Any, start: int = WEEK_START) -> str:
    return week_start(d, start).isoformat()


def compute_streak(upload_dates: List[Any], today: Any, goal: int = 1, start: int = WEEK_START,
                   initial_freezes: int = 1, earn_every: int = 4, max_freezes: int = 2) -> Dict[str, Any]:
    """Weekly upload streak with grace. Pure function of the upload dates and today.

    Walks every week from the first upload to the current one: a week with ``>= goal`` uploads extends the streak
    (and every ``earn_every`` kept weeks in a row earns a freeze, capped); a past week without enough uploads uses a
    freeze if one is left (streak kept, not extended) or resets the streak; the current week is "pending" until it
    ends, so the streak is never lost mid-week.
    """
    today = as_date(today)
    goal = max(1, int(goal))
    counts: Dict[date, int] = {}
    for u in upload_dates:
        try:
            ws = week_start(u, start)
        except (ValueError, TypeError):
            continue
        if as_date(u) <= today:
            counts[ws] = counts.get(ws, 0) + 1
    cur_ws = week_start(today, start)
    this_count = counts.get(cur_ws, 0)
    res = {"current": 0, "best": 0, "freezes": initial_freezes, "frozen": [], "this_week": this_count, "goal": goal,
           "this_week_done": this_count >= goal, "week_start": cur_ws.isoformat(),
           "days_left": 6 - (today - cur_ws).days, "weeks": [], "broke_at": None}
    if not counts:
        res["weeks"] = _week_strip(cur_ws, {}, set(), goal)
        return res
    w = min(counts)
    run, kept_in_row, freezes, best, frozen = 0, 0, initial_freezes, 0, []
    while w <= cur_ws:
        n = counts.get(w, 0)
        if n >= goal:
            run += 1
            kept_in_row += 1
            if earn_every and kept_in_row % earn_every == 0:
                freezes = min(max_freezes, freezes + 1)
        elif w == cur_ws:
            pass  # still running: pending, not broken
        elif run > 0 and freezes > 0:
            freezes -= 1
            frozen.append(w.isoformat())
            kept_in_row = 0
        else:
            if run > 0:
                res["broke_at"] = w.isoformat()
            run, kept_in_row = 0, 0
        best = max(best, run)
        w += timedelta(days=7)
    res.update(current=run, best=best, freezes=freezes, frozen=frozen,
               weeks=_week_strip(cur_ws, counts, set(frozen), goal))
    return res


def _week_strip(cur_ws: date, counts: Dict[date, int], frozen: set, goal: int, n: int = 8) -> List[Dict[str, Any]]:
    out, first = [], min(counts) if counts else cur_ws
    for i in range(n - 1, -1, -1):
        w = cur_ws - timedelta(days=7 * i)
        c = counts.get(w, 0)
        st = ("done" if c >= goal else "pending" if w == cur_ws else "frozen" if w.isoformat() in frozen
              else "before" if w < first else "missed")
        out.append({"week": w.isoformat(), "uploads": c, "status": st})
    return out


# ------------------------------------------------------------------ quests
# id, Persian, English, XP, kind ("self" = the creator ticks it, "auto:<rule>" = verified from data)
DAILY_POOL = [
    ("idea3", "۳ ایده‌ی ویدیو در یک خط بنویس", "Write 3 one-line video ideas", 20, "self"),
    ("script100", "۱۰۰ کلمه از فیلم‌نامه را بنویس", "Write 100 words of script", 25, "self"),
    ("hook", "قلاب ۱۵ ثانیه‌ی اول را بلند بخوان و کوتاه کن", "Read the first-15-s hook aloud and tighten it", 20, "self"),
    ("record1", "یک فصل را ضبط کن", "Record one chapter", 35, "self"),
    ("edit10", "۱۰ دقیقه تدوین کن", "Edit for 10 minutes", 25, "self"),
    ("thumb", "یک طرح تامبنیل بساز", "Sketch one thumbnail", 20, "self"),
    ("images5", "۵ تصویر از فهرست پکیج بساز", "Make 5 images from the package list", 25, "self"),
    ("reply5", "به ۵ کامنت جواب بده", "Reply to 5 comments", 20, "self"),
    ("titles", "۵ عنوان برای ویدیوی بعدی بنویس", "Write 5 titles for your next video", 20, "self"),
    ("stats", "آمار کانالت را یک بار نگاه کن", "Check your channel stats once", 10, "auto:stats_refreshed"),
    ("watch", "یک ویدیوی موفق در حوزه‌ات را تحلیل کن", "Study one successful video in your niche", 20, "self"),
]
WEEKLY_POOL = [
    ("publish", "یک ویدیو منتشر کن", "Publish a video", 120, "auto:uploaded_this_week"),
    ("daily4", "۴ روز از هفته کوئست روزانه انجام بده", "Finish a daily quest on 4 days", 60, "auto:daily_days>=4"),
    ("short", "یک شورتس از ویدیوی آخرت ببُر", "Cut a Short from your last video", 50, "self"),
    ("reply20", "به ۲۰ کامنت جواب بده", "Reply to 20 comments", 50, "self"),
    ("stages3", "۳ مرحله از نقشه‌ی ویدیو را تمام کن", "Clear 3 stages of a video plan", 60, "auto:stages>=3"),
    ("beat48", "ویدیوی آخرت از میانگین ۴۸ ساعته بگذرد", "Your latest video beats your 48-hour average", 80, "auto:beat48"),
    ("community", "یک پست کامیونیتی یا نظرسنجی بگذار", "Post a community post or poll", 40, "self"),
]
_DAILY = {q[0]: q for q in DAILY_POOL}
_WEEKLY = {q[0]: q for q in WEEKLY_POOL}


def _pick(pool: List[tuple], seed: str, n: int, always: Tuple[str, ...] = ()) -> List[tuple]:
    ranked = sorted(pool, key=lambda q: hashlib.sha1(f"{seed}:{q[0]}".encode()).hexdigest())
    fixed = [q for q in pool if q[0] in always]
    rest = [q for q in ranked if q[0] not in always]
    return fixed + rest[: max(0, n - len(fixed))]


def daily_quests(today: Any, n: int = 3) -> List[tuple]:
    return _pick(DAILY_POOL, "d:" + as_date(today).isoformat(), n)


def weekly_quests(wid: str, n: int = 3, has_stats: bool = False) -> List[tuple]:
    pool = WEEKLY_POOL if has_stats else [q for q in WEEKLY_POOL if q[0] != "beat48"]
    return _pick(pool, "w:" + wid, n, always=("publish",))


# ------------------------------------------------------------------ rewards (cosmetic only)
THEMES = [  # id, Persian, English — the page maps ids to colour sets (live_ui/quest.src.html)
    ("gold", "طلایی", "Gold"), ("neon", "نئون", "Neon"), ("sunset", "غروب", "Sunset"), ("mint", "نعنایی", "Mint"),
    ("ocean", "اقیانوس", "Ocean"), ("rose", "رز", "Rose"), ("royal", "سلطنتی", "Royal"),
]
TIPS = [
    ("t01", "۳ ثانیه‌ی اول را با تصویر شروع کن، نه با «سلام دوستان».", "Open on a visual, not on a greeting."),
    ("t02", "عنوان و تامبنیل یک سؤال بپرسند؛ ویدیو جوابش را بدهد.", "Title + thumbnail ask; the video answers."),
    ("t03", "هر ۶۰ تا ۹۰ ثانیه یک «ولی صبر کن…» یا سؤال تازه بگذار.", "Re-hook every 60–90 s."),
    ("t04", "کامنت سنجاق‌شده را یک سؤال یک‌خطی کن تا جواب‌دادن آسان باشد.", "Pin a one-line question."),
    ("t05", "به کامنت‌های ساعت اول جواب بده؛ گفت‌وگو بیننده را برمی‌گرداند.", "Reply in the first hour."),
    ("t06", "تامبنیل را در اندازه‌ی بندانگشتی روی گوشی تست کن.", "Test thumbnails at phone size."),
    ("t07", "حداکثر ۴ کلمه روی تامبنیل؛ کمتر بهتر.", "Max 4 words on a thumbnail."),
    ("t08", "نمودار «ماندگاری مخاطب» را باز کن و اولین افت بزرگ را پیدا کن.", "Find the first big retention drop."),
    ("t09", "فصل‌ها (chapters) را در توضیحات بگذار؛ جست‌وجو بهتر می‌شود.", "Add chapters to the description."),
    ("t10", "یک شورتس از بهترین ۳۰ ثانیه‌ی ویدیو، تریلر رایگان توست.", "A Short from your best 30 s is a free trailer."),
    ("t11", "ثبات بیشتر از حجم مهم است؛ هفته‌ای یکی که دوامش بالاست.", "Consistency beats volume."),
    ("t12", "پایان ویدیو را به ویدیوی بعدی‌ات وصل کن (end screen).", "End by pointing to your next video."),
    ("t13", "اولین جمله‌ی فیلم‌نامه را ۵ بار بازنویسی کن.", "Rewrite your first line five times."),
    ("t14", "صدای خوب از تصویر خوب مهم‌تر است؛ میکروفون را نزدیک بگذار.", "Audio matters more than video."),
    ("t15", "قبل از ضبط، فیلم‌نامه را یک بار بلند بخوان و کلمات سنگین را بردار.", "Read aloud, cut heavy words."),
    ("t16", "عنوان زیر ۶۰ کاراکتر بماند تا روی گوشی بریده نشود.", "Keep titles under 60 characters."),
    ("t17", "ویدیوهای موفقت را دسته‌بندی کن؛ الگو را تکرار کن، نه ویدیو را.", "Repeat the pattern, not the video."),
    ("t18", "استراحت هم بخشی از کار است؛ ذهن تازه قلاب بهتری می‌نویسد.", "Rest is part of the work."),
]
_TIP = {t[0]: t for t in TIPS}
_THEME = {t[0]: t for t in THEMES}
LOOT_CHANCE = 0.25
LOOT_PITY = 4  # at most this many eligible actions without a drop


# ------------------------------------------------------------------ achievements
# id, icon, Persian name, English name, Persian description, XP bonus, progress(ctx) -> (current, target)
def _ach() -> List[tuple]:
    return [
        ("first_video", "🌱", "اولین ویدیو", "First video", "اولین ویدیویت را منتشر کن", 100, lambda c: (c["videos"], 1)),
        ("videos_10", "🎬", "ده‌تایی", "Ten videos", "۱۰ ویدیو منتشر کن", 250, lambda c: (c["videos"], 10)),
        ("videos_50", "🎞️", "پنجاه‌تایی", "Fifty videos", "۵۰ ویدیو منتشر کن", 800, lambda c: (c["videos"], 50)),
        ("views_1k", "👀", "هزار بازدید", "1K views", "۱٬۰۰۰ بازدید کل", 150, lambda c: (c["views"], 1000)),
        ("views_10k", "🔭", "ده هزار بازدید", "10K views", "۱۰٬۰۰۰ بازدید کل", 400, lambda c: (c["views"], 10000)),
        ("views_100k", "🌋", "صد هزار بازدید", "100K views", "۱۰۰٬۰۰۰ بازدید کل", 1000, lambda c: (c["views"], 100000)),
        ("subs_100", "🤝", "صد مشترک", "100 subscribers", "۱۰۰ مشترک", 200, lambda c: (c["subs"], 100)),
        ("subs_1k", "🏰", "هزار مشترک", "1K subscribers", "۱٬۰۰۰ مشترک", 600, lambda c: (c["subs"], 1000)),
        ("retention_50", "🧲", "آهن‌ربا", "Magnet", "میانگین درصد تماشای یک ویدیو بالای ۵۰٪", 300,
         lambda c: (c["best_avg_pct"], 50)),
        ("beat48", "⚡", "شروع طوفانی", "Fast start", "ویدیوی آخر از میانگین ۴۸ ساعته‌ات بگذرد", 200,
         lambda c: (1 if c["beat48"] else 0, 1)),
        ("streak_4", "🔥", "چهار هفته پشت‌سرهم", "4-week streak", "۴ هفته‌ی پیاپی ویدیو", 250, lambda c: (c["streak_best"], 4)),
        ("streak_12", "☄️", "فصل کامل", "12-week streak", "۱۲ هفته‌ی پیاپی ویدیو", 700, lambda c: (c["streak_best"], 12)),
        ("level_5", "⭐", "سطح ۵", "Level 5", "به سطح ۵ برس", 0, lambda c: (c["level"], 5)),
        ("level_10", "🌟", "سطح ۱۰", "Level 10", "به سطح ۱۰ برس", 0, lambda c: (c["level"], 10)),
        ("quests_10", "🗺️", "ماجراجو", "Adventurer", "۱۰ کوئست روزانه انجام بده", 100, lambda c: (c["daily_total"], 10)),
        ("quests_50", "🧭", "کاشف", "Explorer", "۵۰ کوئست روزانه انجام بده", 300, lambda c: (c["daily_total"], 50)),
        ("community", "💬", "میزبان", "Host", "۵ بار کوئست جواب به کامنت‌ها", 150, lambda c: (c["replies"], 5)),
        ("connected", "🔗", "وصل شدم", "Connected", "آمار یوتیوب را وصل یا وارد کن", 50, lambda c: (1 if c["has_stats"] else 0, 1)),
        ("personal_best", "🏅", "رکورد شخصی", "Personal best", "یک رکورد شخصی تازه بزن", 100, lambda c: (c["pbs"], 1)),
        ("momentum", "🚀", "پشت‌سرهم", "Momentum", "ظرف ۴۸ ساعت بعد از انتشار، ویدیوی بعدی را شروع کن", 80,
         lambda c: (c["momentum"], 1)),
    ]


ACHIEVEMENTS = _ach()
_ACH = {a[0]: a for a in ACHIEVEMENTS}

MILESTONES = {
    "subs": [10, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000],
    "views": [100, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000, 500000, 1000000, 5000000, 10000000],
    "videos": [1, 3, 5, 10, 15, 25, 50, 75, 100, 150, 200, 300, 500],
}


def milestone(metric: str, value: float) -> Dict[str, Any]:
    steps = MILESTONES[metric]
    prev = 0
    for s in steps:
        if value < s:
            return {"metric": metric, "value": value, "prev": prev, "next": s,
                    "pct": round(100.0 * (value - prev) / (s - prev), 1) if s > prev else 0.0, "left": s - value}
        prev = s
    nxt = int(steps[-1] * 2 if value < steps[-1] * 2 else value * 2)
    return {"metric": metric, "value": value, "prev": prev, "next": nxt,
            "pct": round(100.0 * (value - prev) / (nxt - prev), 1), "left": nxt - value}


# ------------------------------------------------------------------ state
def default_state() -> Dict[str, Any]:
    return {
        "version": VERSION, "xp": 0, "events": [], "uploads": [], "achievements": {},
        "daily": {"date": "", "done": []}, "weekly": {"week": "", "done": []},
        "daily_days": [], "daily_total": 0, "replies": 0, "task_keys": [],
        "loot": {"since": 0, "drops": 0, "pending": []}, "unlocks": {"themes": ["gold"], "tips": []},
        "pb": {}, "pbs": 0, "momentum": None, "momentum_done": 0, "celebrations": [],
        "recap_seen": "", "stats_refreshed": "", "created": "",
        "settings": {"sound": True, "motion": True, "surprises": True, "theme": "gold", "weekly_goal": 1,
                     "week_start": WEEK_START, "refresh_minutes": 15, "daily_count": 3, "lang": "fa"},
    }


def normalize_state(st: Any) -> Dict[str, Any]:
    base = default_state()
    if not isinstance(st, dict):
        return base
    for k, v in base.items():
        if k not in st or type(st[k]) is not type(v) and v is not None:
            st[k] = copy.deepcopy(v)
    for k, v in base["settings"].items():
        st["settings"].setdefault(k, v)
    for k, v in base["loot"].items():
        st["loot"].setdefault(k, v)
    for k, v in base["unlocks"].items():
        st["unlocks"].setdefault(k, v)
    return st


def load_state(path: Optional[Path] = None) -> Dict[str, Any]:
    path = Path(path or creator_dir() / "quest-state.json")
    try:
        return normalize_state(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return default_state()


def save_json_atomic(path: Path, obj: Any, private: bool = False) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=1)
        if private:
            os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_state(st: Dict[str, Any], path: Optional[Path] = None) -> None:
    save_json_atomic(Path(path or creator_dir() / "quest-state.json"), st)


# ------------------------------------------------------------------ core mechanics
class Ctx:
    """Everything an action needs that is not state: clock, randomness, latest stats snapshot."""

    def __init__(self, today: Any = None, now: Optional[float] = None, rng: Optional[random.Random] = None,
                 snapshot: Optional[Dict[str, Any]] = None):
        self.now = time.time() if now is None else float(now)
        self.today = as_date(today) if today is not None else datetime.fromtimestamp(self.now).date()
        self.rng = rng or random.Random()
        self.snapshot = snapshot or {}


def _event(st: Dict[str, Any], c: Ctx, kind: str, xp: int = 0, **kw: Any) -> None:
    st["events"].append({"ts": round(c.now), "date": c.today.isoformat(), "kind": kind, "xp": int(xp), **kw})
    del st["events"][:-600]


def gain_xp(st: Dict[str, Any], amount: int, reason: str, c: Ctx, effects: List[Dict[str, Any]], **kw: Any) -> None:
    amount = int(amount)
    if amount <= 0:
        return
    before = level_info(st["xp"])["level"]
    st["xp"] += amount
    _event(st, c, reason, amount, **kw)
    effects.append({"type": "xp", "amount": amount, "reason": reason})
    after = level_info(st["xp"])
    if after["level"] > before:
        effects.append({"type": "levelup", "level": after["level"], "name_fa": after["name_fa"], "name_en": after["name_en"]})


def roll_loot(st: Dict[str, Any], c: Ctx, effects: List[Dict[str, Any]], guaranteed: bool = False) -> Optional[Dict[str, Any]]:
    """Variable reward: ``LOOT_CHANCE`` per eligible action, guaranteed after ``LOOT_PITY`` misses (or when asked)."""
    if not st["settings"].get("surprises", True) and not guaranteed:
        return None
    lo = st["loot"]
    if not (guaranteed or lo["since"] + 1 >= LOOT_PITY or c.rng.random() < LOOT_CHANCE):
        lo["since"] += 1
        return None
    lo["since"] = 0
    lo["drops"] += 1
    r = c.rng.random()
    locked_themes = [t for t in THEMES if t[0] not in st["unlocks"]["themes"]]
    new_tips = [t for t in TIPS if t[0] not in st["unlocks"]["tips"]]
    if r < 0.25 and locked_themes:
        t = locked_themes[c.rng.randrange(len(locked_themes))]
        st["unlocks"]["themes"].append(t[0])
        drop = {"type": "loot", "kind": "theme", "id": t[0], "fa": t[1], "en": t[2], "rarity": "rare"}
    elif r < 0.75 and new_tips:
        t = new_tips[c.rng.randrange(len(new_tips))]
        st["unlocks"]["tips"].append(t[0])
        drop = {"type": "loot", "kind": "tip", "id": t[0], "fa": t[1], "en": t[2], "rarity": "common"}
    else:
        amt = c.rng.choice([10, 15, 25, 25, 50])
        drop = {"type": "loot", "kind": "xp", "amount": amt, "rarity": "epic" if amt >= 50 else "common"}
    effects.append(drop)
    _event(st, c, "loot", 0, loot=drop.get("kind"), id=drop.get("id"))
    if drop["kind"] == "xp":
        gain_xp(st, drop["amount"], "loot_xp", c, effects)
    return drop


def _roll_day(st: Dict[str, Any], c: Ctx) -> None:
    d = c.today.isoformat()
    if st["daily"].get("date") != d:
        st["daily"] = {"date": d, "done": []}
    w = week_id(c.today, st["settings"].get("week_start", WEEK_START))
    if st["weekly"].get("week") != w:
        st["weekly"] = {"week": w, "done": []}


def _upload_dates(st: Dict[str, Any]) -> List[str]:
    return [u["date"] for u in st["uploads"] if u.get("date")]


def streak_of(st: Dict[str, Any], c: Ctx) -> Dict[str, Any]:
    s = st["settings"]
    return compute_streak(_upload_dates(st), c.today, goal=s.get("weekly_goal", 1), start=s.get("week_start", WEEK_START))


def _has_stats(snap: Dict[str, Any]) -> bool:
    return bool(snap and (snap.get("channel") or snap.get("videos")))


def stats_context(st: Dict[str, Any], c: Ctx) -> Dict[str, Any]:
    snap = c.snapshot or {}
    ch = snap.get("channel") or {}
    vids = snap.get("videos") or []
    pcts = [v.get("avg_view_pct") for v in vids if isinstance(v.get("avg_view_pct"), (int, float))]
    return {
        "videos": max(int(ch.get("videos") or 0), len(st["uploads"])),
        "views": int(ch.get("views") or sum(int(v.get("views") or 0) for v in vids)),
        "subs": int(ch.get("subs") or 0),
        "best_avg_pct": round(max(pcts), 1) if pcts else 0,
        "beat48": bool((insight_48h(snap) or {}).get("beat")),
        "streak_best": streak_of(st, c)["best"],
        "level": level_info(st["xp"])["level"],
        "daily_total": st["daily_total"], "replies": st["replies"], "has_stats": _has_stats(snap),
        "pbs": st["pbs"], "momentum": st["momentum_done"],
    }


def check_achievements(st: Dict[str, Any], c: Ctx, effects: List[Dict[str, Any]]) -> List[str]:
    """Unlock every achievement whose progress reached its target; each gives its XP bonus once."""
    new: List[str] = []
    for _ in range(3):  # bonus XP can level up → level achievements; settle in a few passes
        ctx = stats_context(st, c)
        added = False
        for aid, icon, fa, en, desc, xp, prog in ACHIEVEMENTS:
            if aid in st["achievements"]:
                continue
            cur, target = prog(ctx)
            if cur >= target:
                st["achievements"][aid] = c.today.isoformat()
                new.append(aid)
                added = True
                effects.append({"type": "achievement", "id": aid, "icon": icon, "fa": fa, "en": en, "xp": xp})
                gain_xp(st, xp, "achievement", c, effects, id=aid)
        if not added:
            break
    return new


def _auto_ok(rule: str, st: Dict[str, Any], c: Ctx) -> bool:
    if rule == "auto:stats_refreshed":
        return st.get("stats_refreshed") == c.today.isoformat()
    if rule == "auto:uploaded_this_week":
        return streak_of(st, c)["this_week"] >= 1
    if rule == "auto:daily_days>=4":
        w = week_id(c.today, st["settings"].get("week_start", WEEK_START))
        return sum(1 for d in st["daily_days"] if week_id(d, st["settings"].get("week_start", WEEK_START)) == w) >= 4
    if rule == "auto:stages>=3":
        w = week_start(c.today, st["settings"].get("week_start", WEEK_START)).isoformat()
        return sum(1 for e in st["events"] if e.get("kind") == "stage" and e.get("date", "") >= w) >= 3
    if rule == "auto:beat48":
        return bool((insight_48h(c.snapshot) or {}).get("beat"))
    return False


def auto_complete_quests(st: Dict[str, Any], c: Ctx, effects: List[Dict[str, Any]]) -> None:
    _roll_day(st, c)
    for q in daily_quests(c.today, st["settings"].get("daily_count", 3)):
        if q[4].startswith("auto:") and q[0] not in st["daily"]["done"] and _auto_ok(q[4], st, c):
            _complete_daily(st, q, c, effects)
    for q in weekly_quests(st["weekly"]["week"], has_stats=_has_stats(c.snapshot)):
        if q[4].startswith("auto:") and q[0] not in st["weekly"]["done"] and _auto_ok(q[4], st, c):
            _complete_weekly(st, q, c, effects)


def _complete_daily(st: Dict[str, Any], q: tuple, c: Ctx, effects: List[Dict[str, Any]]) -> None:
    st["daily"]["done"].append(q[0])
    st["daily_total"] += 1
    if q[0] == "reply5":
        st["replies"] += 1
    d = c.today.isoformat()
    if d not in st["daily_days"]:
        st["daily_days"].append(d)
        del st["daily_days"][:-120]
    effects.append({"type": "quest", "scope": "daily", "id": q[0], "fa": q[1], "en": q[2]})
    gain_xp(st, q[3], "daily", c, effects, id=q[0])
    roll_loot(st, c, effects)
    todays = daily_quests(c.today, st["settings"].get("daily_count", 3))
    if all(x[0] in st["daily"]["done"] for x in todays):
        effects.append({"type": "rest", "fa": "کوئست‌های امروز تمام شد. عالی بود — بقیه‌ی روز مال خودت.",
                        "en": "Today's quests are done. Great work — the rest of the day is yours."})


def _complete_weekly(st: Dict[str, Any], q: tuple, c: Ctx, effects: List[Dict[str, Any]]) -> None:
    st["weekly"]["done"].append(q[0])
    if q[0] == "reply20":
        st["replies"] += 1
    effects.append({"type": "quest", "scope": "weekly", "id": q[0], "fa": q[1], "en": q[2]})
    gain_xp(st, q[3], "weekly", c, effects, id=q[0])
    roll_loot(st, c, effects, guaranteed=True)  # a weekly quest always opens a chest


def _publish(st: Dict[str, Any], c: Ctx, effects: List[Dict[str, Any]], title: str = "", vid: str = "",
             when: Optional[str] = None, source: str = "manual") -> None:
    when = when or c.today.isoformat()
    st["uploads"].append({"id": vid or f"manual-{int(c.now)}", "date": when, "title": title, "source": source})
    before = streak_of(st, c)
    effects.append({"type": "publish", "title": title})
    gain_xp(st, 150, "publish", c, effects, title=title)
    roll_loot(st, c, effects, guaranteed=True)
    st["momentum"] = {"title": title, "at": c.now, "date": when}
    effects.append({"type": "momentum", "title": title})
    if before["current"] >= 2 and before["current"] == before["best"]:
        effects.append({"type": "streak", "weeks": before["current"], "best": True})


def apply_action(st: Dict[str, Any], action: Dict[str, Any], c: Ctx) -> List[Dict[str, Any]]:
    """Mutates ``st`` and returns the effects the page should play (xp, levelup, achievement, loot, …)."""
    st = normalize_state(st)
    if not st.get("created"):
        st["created"] = c.today.isoformat()
    _roll_day(st, c)
    effects: List[Dict[str, Any]] = []
    kind = str(action.get("type") or "")
    if kind == "task":  # a tick in the per-video plan; XP once per (video, key); client XP clamped
        key = f"{str(action.get('video') or '')[:80]}|{str(action.get('key') or '')[:40]}"
        if key not in st["task_keys"]:
            st["task_keys"].append(key)
            del st["task_keys"][:-3000]
            gain_xp(st, max(1, min(60, int(action.get("xp") or 10))), "task", c, effects, key=key)
            if c.rng.random() < 0.5:  # tasks are frequent: half the eligible rolls
                roll_loot(st, c, effects)
            if action.get("stage_done"):
                _event(st, c, "stage", 0, key=key)
                effects.append({"type": "stage", "name": str(action.get("stage") or "")[:80]})
    elif kind == "quest":
        qid, scope = str(action.get("id") or ""), str(action.get("scope") or "daily")
        if scope == "daily":
            q = next((x for x in daily_quests(c.today, st["settings"].get("daily_count", 3)) if x[0] == qid), None)
            if not q or q[0] in st["daily"]["done"] or q[4] != "self":
                raise ValueError("quest not available")
            _complete_daily(st, q, c, effects)
        else:
            q = next((x for x in weekly_quests(st["weekly"]["week"], has_stats=_has_stats(c.snapshot)) if x[0] == qid), None)
            if not q or q[0] in st["weekly"]["done"] or q[4] != "self":
                raise ValueError("quest not available")
            _complete_weekly(st, q, c, effects)
    elif kind == "publish":
        _publish(st, c, effects, title=str(action.get("title") or "")[:140])
    elif kind == "start_next":
        m = st.get("momentum")
        if m and c.now - float(m.get("at") or 0) <= 48 * 3600:
            st["momentum_done"] += 1
            effects.append({"type": "momentum_bonus"})
            gain_xp(st, 30, "momentum", c, effects)
        st["momentum"] = None
    elif kind == "dismiss":
        what = str(action.get("what") or "")
        if what == "momentum":
            st["momentum"] = None
        elif what == "recap":
            st["recap_seen"] = str(action.get("week") or "")
        elif what == "celebrations":
            st["celebrations"] = []
    elif kind == "settings":
        s = st["settings"]
        v = action.get("settings") or {}
        for k in ("sound", "motion", "surprises"):
            if k in v:
                s[k] = bool(v[k])
        if v.get("theme") in st["unlocks"]["themes"]:
            s["theme"] = v["theme"]
        if "weekly_goal" in v:
            s["weekly_goal"] = max(1, min(7, int(v["weekly_goal"])))
        if "refresh_minutes" in v:
            s["refresh_minutes"] = max(5, min(240, int(v["refresh_minutes"])))
        if "daily_count" in v:
            s["daily_count"] = max(1, min(5, int(v["daily_count"])))
        if v.get("lang") in ("fa", "en"):
            s["lang"] = v["lang"]
        if "week_start" in v and int(v["week_start"]) in range(7):
            s["week_start"] = int(v["week_start"])
    elif kind == "refresh":
        pass
    else:
        raise ValueError(f"unknown action {kind!r}")
    auto_complete_quests(st, c, effects)
    check_achievements(st, c, effects)
    return effects


# ------------------------------------------------------------------ real stats → game
PB_METRICS = [("views_48h", "بیشترین بازدید ۴۸ ساعت اول", "Most views in the first 48 h"),
              ("avg_view_pct", "بالاترین درصد تماشا", "Highest average % viewed"),
              ("likes", "بیشترین لایک", "Most likes"),
              ("views", "پربازدیدترین ویدیو", "Most viewed video")]


def ingest_stats(st: Dict[str, Any], snap: Dict[str, Any], c: Ctx) -> List[Dict[str, Any]]:
    """Merge a stats snapshot: uploads (→ streak), new-upload publish rewards, personal bests, quests, achievements."""
    st = normalize_state(st)
    if not st.get("created"):
        st["created"] = c.today.isoformat()
    c.snapshot = snap
    effects: List[Dict[str, Any]] = []
    _roll_day(st, c)
    st["stats_refreshed"] = c.today.isoformat()
    known = {u.get("id") for u in st["uploads"]}
    first_sync = not any(u.get("source") in ("youtube", "csv") for u in st["uploads"])
    wk = st["settings"].get("week_start", WEEK_START)
    for v in sorted(snap.get("videos") or [], key=lambda v: str(v.get("published") or "")):
        vid, pub = v.get("id"), str(v.get("published") or "")[:10]
        if not vid or not pub or vid in known:
            continue
        try:
            as_date(pub)
        except ValueError:
            continue
        fresh = (c.today - as_date(pub)).days <= 7 and not first_sync
        manual = next((u for u in st["uploads"] if u.get("source") == "manual" and not u.get("matched")
                       and week_id(u["date"], wk) == week_id(pub, wk)), None)
        if manual:  # the creator already pressed "I published" → link it, no double reward
            manual.update(matched=vid, id=vid, date=pub, title=v.get("title") or manual.get("title"), source=snap.get("source", "youtube"))
            known.add(vid)
            continue
        if fresh:
            _publish(st, c, effects, title=v.get("title") or "", vid=vid, when=pub, source=snap.get("source", "youtube"))
        else:
            st["uploads"].append({"id": vid, "date": pub, "title": v.get("title") or "", "source": snap.get("source", "youtube")})
        known.add(vid)
    # personal bests: celebrate only when the record holder changes (not when the same video keeps growing)
    for m, fa, en in PB_METRICS:
        cands = [v for v in snap.get("videos") or [] if isinstance(v.get(m), (int, float))]
        if not cands:
            continue
        top = max(cands, key=lambda v: v[m])
        old = st["pb"].get(m)
        if old is None:
            st["pb"][m] = {"value": top[m], "video": top.get("id"), "title": top.get("title", ""), "date": c.today.isoformat()}
        elif top[m] > old["value"]:
            changed = top.get("id") != old.get("video")
            st["pb"][m] = {"value": top[m], "video": top.get("id"), "title": top.get("title", ""), "date": c.today.isoformat()}
            if changed:
                st["pbs"] += 1
                eff = {"type": "pb", "metric": m, "fa": fa, "en": en, "value": top[m], "prev": old["value"],
                       "title": top.get("title", "")}
                effects.append(eff)
                st["celebrations"] = (st["celebrations"] + [eff])[-5:]
                gain_xp(st, 60, "pb", c, effects, metric=m)
    auto_complete_quests(st, c, effects)
    check_achievements(st, c, effects)
    return effects


def insight_48h(snap: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Latest video's first-48-hour views vs the average of the previous ones (needs ``views_48h``)."""
    vids = sorted([v for v in (snap or {}).get("videos") or [] if isinstance(v.get("views_48h"), (int, float))],
                  key=lambda v: str(v.get("published") or ""))
    if len(vids) < 2:
        return None
    last, prev = vids[-1], vids[-11:-1]
    avg = sum(v["views_48h"] for v in prev) / len(prev)
    return {"video": last.get("id"), "title": last.get("title", ""), "value": last["views_48h"], "avg": round(avg, 1),
            "beat": last["views_48h"] > avg, "ratio": round(last["views_48h"] / avg, 2) if avg else None}


def insights(snap: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Short, kind, data-backed sentences for the stats card (Persian + English)."""
    out: List[Dict[str, Any]] = []
    i48 = insight_48h(snap)
    if i48:
        if i48["beat"]:
            out.append({"tone": "win", "fa": f"ویدیوی آخرت ({i48['title']}) در ۴۸ ساعت اول {fa_num(i48['value'])} بازدید گرفت؛ "
                                             f"بیشتر از میانگین {fa_num(round(i48['avg']))} ویدیوهای قبلی!",
                        "en": f"Your latest video got {i48['value']} views in its first 48 h — above your {round(i48['avg'])} average!"})
        else:
            out.append({"tone": "tip", "fa": f"ویدیوی آخرت {fa_num(i48['value'])} بازدید در ۴۸ ساعت اول داشت (میانگین: {fa_num(round(i48['avg']))}). "
                                             "یک شورتس یا پست کامیونیتی می‌تواند هلش بدهد.",
                        "en": f"Latest video: {i48['value']} views in 48 h (avg {round(i48['avg'])}). A Short or community post can nudge it."})
    vids = [v for v in (snap or {}).get("videos") or [] if isinstance(v.get("avg_view_pct"), (int, float))]
    if vids:
        best = max(vids, key=lambda v: v["avg_view_pct"])
        out.append({"tone": "info", "fa": f"بهترین ماندگاری: «{best.get('title', '')}» با {fa_num(round(best['avg_view_pct']))}٪ — "
                                          "قلابش را الگو کن.",
                    "en": f"Best retention: “{best.get('title', '')}” at {round(best['avg_view_pct'])}% — reuse its hook."})
    p7 = ((snap or {}).get("period") or {}).get("d7") or {}
    p28 = ((snap or {}).get("period") or {}).get("d28") or {}
    if p7.get("views") is not None and p28.get("views"):
        weekly_avg = p28["views"] / 4.0
        if p7["views"] >= weekly_avg:
            out.append({"tone": "win", "fa": f"این ۷ روز {fa_num(p7['views'])} بازدید — بالاتر از میانگین هفتگی ۲۸ روز اخیر.",
                        "en": f"{p7['views']} views in 7 days — above your 28-day weekly average."})
        else:
            out.append({"tone": "info", "fa": f"این ۷ روز {fa_num(p7['views'])} بازدید (میانگین هفتگی: {fa_num(round(weekly_avg))}). "
                                              "ویدیوی تازه بهترین موتور رشد است.",
                        "en": f"{p7['views']} views in 7 days (weekly avg {round(weekly_avg)}). A new upload is the best engine."})
    if p7.get("subs_gained"):
        out.append({"tone": "win", "fa": f"{fa_num(p7['subs_gained'])} مشترک تازه در ۷ روز اخیر. خوش آمدند!",
                    "en": f"{p7['subs_gained']} new subscribers in the last 7 days."})
    return out


def fa_num(x: Any) -> str:
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    s = f"{x:,}" if isinstance(x, int) else str(x)
    return s.translate(str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫"))


# ------------------------------------------------------------------ weekly recap
def weekly_recap(st: Dict[str, Any], c: Ctx, which: str = "last") -> Dict[str, Any]:
    wk = st["settings"].get("week_start", WEEK_START)
    cur = week_start(c.today, wk)
    ws = cur - timedelta(days=7) if which == "last" else cur
    we = ws + timedelta(days=7)
    evs = [e for e in st["events"] if ws.isoformat() <= e.get("date", "") < we.isoformat()]
    ups = [u for u in st["uploads"] if ws.isoformat() <= str(u.get("date", "")) < we.isoformat()]
    p7 = ((c.snapshot or {}).get("period") or {}).get("d7") or {}
    xp = sum(int(e.get("xp") or 0) for e in evs)
    quests = sum(1 for e in evs if e.get("kind") in ("daily", "weekly"))
    days = len({e["date"] for e in evs if e.get("xp")})
    if ups:
        line = ("این هفته منتشر کردی. همین ثبات کانال را می‌سازد.", "You shipped this week. Consistency builds channels.")
    elif xp:
        line = ("کار جلو رفت، حتی بدون انتشار. هر قدم حساب است.", "Progress without a publish still counts.")
    else:
        line = ("هفته‌ی آرامی بود. استراحت هم لازم است؛ یک قدم کوچک کافی است.", "A quiet week. Rest is fine — one small step is enough.")
    return {"week": ws.isoformat(), "end": (we - timedelta(days=1)).isoformat(), "xp": xp, "quests": quests,
            "uploads": len(ups), "active_days": days, "titles": [u.get("title", "") for u in ups][:3],
            "views_7d": p7.get("views"), "subs_7d": p7.get("subs_gained"), "watch_hours_7d":
            round(p7["minutes"] / 60.0, 1) if isinstance(p7.get("minutes"), (int, float)) else None,
            "fa": line[0], "en": line[1], "seen": st.get("recap_seen") == ws.isoformat(),
            "achievements": [a for a, d in st["achievements"].items() if ws.isoformat() <= d < we.isoformat()]}


# ------------------------------------------------------------------ the page's view
def view(st: Dict[str, Any], c: Ctx) -> Dict[str, Any]:
    """Everything the Quest page renders, computed (state is not mutated except the day roll-over)."""
    st = normalize_state(st)
    _roll_day(st, c)
    snap = c.snapshot or {}
    ctx = stats_context(st, c)
    has = _has_stats(snap)
    daily = [{"id": q[0], "fa": q[1], "en": q[2], "xp": q[3], "auto": q[4] != "self", "done": q[0] in st["daily"]["done"]}
             for q in daily_quests(c.today, st["settings"].get("daily_count", 3))]
    weekly = [{"id": q[0], "fa": q[1], "en": q[2], "xp": q[3], "auto": q[4] != "self", "done": q[0] in st["weekly"]["done"]}
              for q in weekly_quests(st["weekly"]["week"], has_stats=has)]
    ach = []
    for aid, icon, fa, en, desc, xp, prog in ACHIEVEMENTS:
        cur, target = prog(ctx)
        ach.append({"id": aid, "icon": icon, "fa": fa, "en": en, "desc": desc, "xp": xp, "got": aid in st["achievements"],
                    "date": st["achievements"].get(aid), "cur": cur, "target": target,
                    "pct": round(min(100.0, 100.0 * cur / target), 1) if target else 100.0})
    ms = [milestone("subs", ctx["subs"]), milestone("views", ctx["views"]), milestone("videos", ctx["videos"])] if has or st["uploads"] else []
    mom = st.get("momentum")
    if mom and c.now - float(mom.get("at") or 0) > 7 * 86400:
        mom = None
    last = weekly_recap(st, c, "last")
    return {
        "today": c.today.isoformat(), "level": level_info(st["xp"]), "streak": streak_of(st, c),
        "daily": daily, "weekly": weekly, "daily_all_done": all(q["done"] for q in daily),
        "achievements": ach, "milestones": ms, "insights": insights(snap) if has else [],
        "momentum": mom and {**mom, "bonus_open": c.now - float(mom.get("at") or 0) <= 48 * 3600},
        "recap": last, "recap_now": weekly_recap(st, c, "this"),
        "themes": [{"id": t[0], "fa": t[1], "en": t[2], "unlocked": t[0] in st["unlocks"]["themes"]} for t in THEMES],
        "tips": [{"id": t[0], "fa": t[1], "en": t[2]} for t in TIPS if t[0] in st["unlocks"]["tips"]],
        "tips_total": len(TIPS), "pb": st["pb"], "celebrations": st["celebrations"], "settings": st["settings"],
        "loot": {"drops": st["loot"]["drops"], "pity_in": max(0, LOOT_PITY - st["loot"]["since"])},
        "uploads": len(st["uploads"]), "xp": st["xp"],
    }
