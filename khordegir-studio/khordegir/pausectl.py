"""Pause / resume of a background export or upload — the part the running command sees.

The background worker (``bg_worker.BgQueue``) runs every job's command with ``KHORDEGIR_PAUSE_FILE`` set to that job's
``pause/<id>`` flag in the queue folder. **Pause** creates the flag; the command looks at it only at *safe points* and
stops there with :data:`PAUSED_CODE`:

* between two steps of a ``steps.Job`` (every finished step is kept, as always);
* between two beats of the crisp render (``reel.render_reel`` with per-beat checkpoints: the finished beats are kept,
  the next run continues at the next beat — the joined result is bit-identical to an uninterrupted run);
* between two chunks of a YouTube upload (``youtube.upload_video``: the resumable session URI and the byte offset YouTube
  confirmed are kept; the next run asks YouTube for the offset and continues with the next byte).

A step with no safe point inside (an ffmpeg encode, a voice clean-up) is given ``KHORDEGIR_PAUSE_GRACE`` seconds to
reach the next one; after that the worker stops the command (SIGTERM to its process group). That step is then redone
on Resume, from its own checkpoints where it has them; the finished steps before it are never redone.

:class:`Paused` is a ``BaseException`` so that no ``except Exception`` on the way up turns a pause into a failure.
"""
from __future__ import annotations

import os
import time
from typing import Optional

PAUSE_ENV = "KHORDEGIR_PAUSE_FILE"
PAUSED_CODE = 75  # EX_TEMPFAIL: "paused at a safe point — run me again to continue"
_cache = {"t": 0.0, "v": False}


class Paused(BaseException):
    """The user paused this job; raised at a safe point. Everything finished so far is on disk."""

    def __init__(self, where: str = "") -> None:
        super().__init__(where or "paused")
        self.where = where


def pause_file() -> Optional[str]:
    return os.environ.get(PAUSE_ENV) or None


def requested(max_age: float = 0.0) -> bool:
    """Has the user pressed Pause for the job this process runs? (``max_age``: reuse a check that recent, so a tight
    loop does not stat the file every iteration.)"""
    f = pause_file()
    if not f:
        return False
    now = time.time()
    if max_age and now - _cache["t"] < max_age:
        return bool(_cache["v"])
    v = os.path.exists(f)
    _cache.update(t=now, v=v)
    return v


def check(where: str = "") -> None:
    """A safe point: stop here (raise :class:`Paused`) when a pause was requested."""
    if requested():
        raise Paused(where)
