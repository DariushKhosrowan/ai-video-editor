"""Theme registration as seen from Python (the Stage registers themes in the browser via Stage.defineTheme).

``registered_themes()`` reads every ``themes/*.js`` file that ``index.load_theme_files`` lists for
``themes/_list.js`` and extracts the ``name`` (and optional ``version`` / atlas tokens) passed to
``Stage.defineTheme``. Lint uses it so a project naming an unregistered theme fails loudly instead of the
Stage silently falling back to ``khordegir-dark`` (stage/core.js ``S.useTheme``).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

from ..index import STUDIO_PKG_DIR, load_theme_files
from . import contract as C
from .determinism import file_sha256

_DEFINE = re.compile(r"Stage\.defineTheme\s*\(")
_NAME = re.compile(r"""\bname\s*:\s*["']([^"']+)["']""")
_VERSION = re.compile(r"""\bversion\s*:\s*["']([^"']+)["']""")
_TOKEN = re.compile(r"""\b(atlas[A-Za-z]+)\s*:\s*["']([^"']+)["']""")

# names the editor resolves itself; the export path does not (see known issue in docs/historical-visual-system/HANDOFF.md)
PSEUDO_THEMES = ("random", "تصادفی")


@dataclass
class ThemeInfo:
    name: str
    file: str
    sha256: str
    version: str = ""
    atlas_tokens: Dict[str, str] = field(default_factory=dict)

    def atlas_fallbacks(self) -> List[str]:
        """Atlas tokens this theme does not define (the contract default is used — explicit, documented)."""
        return sorted(k for k in C.ATLAS_TOKENS if k not in self.atlas_tokens)


# Aliases (2027-01-01 rename to Asho History): the ids mazda-media / mazda-media-fa are kept (projects, tests, file paths);
# the new names resolve to them. Mirrored in stage/core.js S.THEME_ALIASES.
THEME_ALIASES: Dict[str, str] = {"asho-history": "mazda-media", "asho-history-fa": "mazda-media-fa"}


def resolve_theme(name: Any) -> Any:
    """The registered theme id for ``name`` (an alias such as ``asho-history`` → ``mazda-media``); other values unchanged."""
    return THEME_ALIASES.get(str(name).strip(), name) if isinstance(name, str) else name


def registered_themes(pkg_dir: Path = STUDIO_PKG_DIR) -> Dict[str, ThemeInfo]:
    out: Dict[str, ThemeInfo] = {}
    for fname in load_theme_files(pkg_dir):
        p = pkg_dir / "themes" / fname
        src = p.read_text(encoding="utf-8")
        m = _DEFINE.search(src)
        if not m:
            continue
        body = src[m.end():]
        nm = _NAME.search(body)
        if not nm:
            continue
        ver = _VERSION.search(body)
        out[nm.group(1)] = ThemeInfo(
            name=nm.group(1), file=fname, sha256=file_sha256(p),
            version=ver.group(1) if ver else "",
            atlas_tokens={k: v for k, v in _TOKEN.findall(src)},
        )
    for alias, target in THEME_ALIASES.items():
        if target in out and alias not in out:
            out[alias] = out[target]
    return dict(sorted(out.items()))


def manifest_is_current(pkg_dir: Path = STUDIO_PKG_DIR) -> Tuple[bool, str]:
    """themes/_list.js equals what `python3 -m khordegir index` would write."""
    import json
    want = f"window.THEME_FILES = {json.dumps(load_theme_files(pkg_dir), ensure_ascii=False)};\n"
    have = (pkg_dir / "themes" / "_list.js").read_text(encoding="utf-8")
    return want == have, want
