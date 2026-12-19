"""Entrypoint for `python3 -m khordegir`."""

from __future__ import annotations

import sys

if __name__ == "__main__":
    # On the system Python (PEP 668 "externally managed") switch into <repo>/.venv first, where the optional
    # packages live; KHORDEGIR_NO_VENV=1 opts out. See autosetup.py.
    from .autosetup import maybe_reexec
    maybe_reexec()
    from .cli import main
    sys.exit(main())
