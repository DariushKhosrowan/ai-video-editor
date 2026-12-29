"""Copy templates/_convey/kit.js verbatim into every template that carries the convey-kit markers.

    python3 khordegir/templates/_convey/sync_kit.py          # rewrite the copies
    python3 khordegir/templates/_convey/sync_kit.py --check  # exit 1 if a copy drifted (tests do the same)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
BEGIN, END = "/* @convey-kit:begin", "/* @convey-kit:end */"
_RE = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)


def kit_source() -> str:
    return (HERE / "kit.js").read_text(encoding="utf-8").strip()


def kit_users() -> list[Path]:
    return sorted(p for p in TPL.glob("*/template.js") if BEGIN in p.read_text(encoding="utf-8"))


def sync(check: bool = False) -> list[Path]:
    src, bad = kit_source(), []
    for p in kit_users():
        txt = p.read_text(encoding="utf-8")
        new = _RE.sub(lambda _m: src, txt, count=1)
        if new != txt:
            bad.append(p)
            if not check:
                p.write_text(new, encoding="utf-8")
    return bad


if __name__ == "__main__":
    chk = "--check" in sys.argv
    out = sync(check=chk)
    for p in out:
        print(("drifted: " if chk else "synced: ") + str(p.relative_to(TPL)))
    sys.exit(1 if (chk and out) else 0)
