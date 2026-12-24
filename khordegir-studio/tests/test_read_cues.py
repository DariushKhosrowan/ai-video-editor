"""Read aloud never speaks stage directions: [pause 1s] waits a second, [breath] and the like are skipped."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_cues_are_not_read():
    out = subprocess.run(["node", str(Path(__file__).with_name("read_cues.cjs"))], capture_output=True, text=True, check=True).stdout
    r = json.loads(out.strip().splitlines()[-1])
    assert r["chunks"] == [["He woke early.", 0], ["Later that day he read.", 1000], ["End", 500], ["now", 650]]
    assert "[" not in "".join(c[0] for c in r["chunks"])
    assert "⏸ pause 2s" in r["html"] and "not read aloud" in r["html"]
