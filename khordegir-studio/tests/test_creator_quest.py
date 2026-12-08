"""Creator Quest: master prompt package ingest, image expectations/placement, quest page in sync."""
import shutil
import subprocess
from pathlib import Path

import pytest

from khordegir.images import build_quest_html, expected_images, new_project, parse_package, place_images

ROOT = Path(__file__).resolve().parents[1]
PKG = """## 2. TITLES
1. Why we say yes
## 4. VIDEO.YAML
```yaml
title: "Why we say yes"
edit_style: cinematic
slides:
  - template: viral_podcast
    say: "Picture a table."
    photo: img/b001-table.jpg
    text: "A *table*"
  - template: montage
    say: "Fear, judgment and pressure."
    panels:
      - {photo: img/b002-fear.jpg, text: "Fear"}
      - {photo: img/b001-table.jpg, text: "Pressure", at: pressure}
```
## 5. IMAGES
```images
img/b001-table.jpg | cinematic cafe table, 16:9, no text
img/b002-fear.jpg | rainy window, 16:9, no text
```
## 6. THUMBNAIL
```thumbnail
one expressive face, 16:9
```
"""


def test_new_project_from_package(tmp_path):
    res = new_project("Why We Say Yes", PKG, tmp_path)
    d = Path(res["dir"])
    assert d.name == "why-we-say-yes" and res["beats"] == 2 and res["prompts"] == 2
    assert (d / "video.yaml").exists() and (d / "img").is_dir() and (d / "drop").is_dir()
    assert "b002-fear.jpg" in (d / "image-prompts.txt").read_text()
    assert (d / "thumbnail-prompt.txt").exists() and (d / "quest.json").exists()
    assert expected_images(d) == ["b001-table.jpg", "b002-fear.jpg"]   # de-duplicated, img/ prefix stripped
    with pytest.raises(FileExistsError):
        new_project("why-we-say-yes", PKG, tmp_path)
    with pytest.raises(ValueError):
        parse_package("no yaml here")


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg needed")
def test_images_drop_in_cropped_to_1080p(tmp_path):
    d = Path(new_project("demo", PKG, tmp_path)["dir"])
    # a portrait PNG saved under the expected name (other extension, other case) in drop/
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=800x1200", "-frames:v", "1",
                    str(d / "drop" / "B001-Table.png")], check=True)
    res = place_images(d)
    rows = {r["name"]: r for r in res["rows"]}
    assert rows["b001-table.jpg"]["status"] == "placed" and any("aspect" in n for n in rows["b001-table.jpg"]["notes"])
    assert res["missing"] == ["b002-fear.jpg"]
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x",
                          str(d / "img" / "b001-table.jpg")], capture_output=True, text=True).stdout.strip()
    assert out == "1920x1080"
    assert not any((d / "drop").iterdir())  # consumed


def test_quest_page_embeds_master_prompt():
    html = build_quest_html(write=False)
    mp = (ROOT / "MASTER-PROMPT.md").read_text(encoding="utf-8")
    assert mp.strip()[:60] in html and "@@MASTER_PROMPT@@" not in html
    assert (ROOT / "khordegir" / "live_ui" / "quest.html").read_text(encoding="utf-8") == html, "run build_quest_html()"
    for sec in ("## 4. VIDEO.YAML", "```images", "## 7. DESCRIPTION", "## 11. SHORTS", "img/b012-office-meeting.jpg"):
        assert sec in mp
