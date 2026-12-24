"""Entrypoint for `python3 -m khordegir`."""

from __future__ import annotations

import sys

if __name__ == "__main__":
    # On the system Python (PEP 668 "externally managed") switch into <repo>/.venv first, where the optional
    # packages live; KHORDEGIR_NO_VENV=1 opts out. See autosetup.py.
    from .autosetup import maybe_reexec
    maybe_reexec()
    from .cli import main
    from .pausectl import PAUSED_CODE, Paused
    try:
        sys.exit(main())
    except Paused as e:  # the user paused this background job at a safe point: everything finished is on disk
        print(f"⏸ paused{(' — ' + e.where) if e.where else ''} — press Resume to continue from here", flush=True)
        sys.exit(PAUSED_CODE)
