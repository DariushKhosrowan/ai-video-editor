"""Dictionary / Word Play pictures: each Wikimedia picture is downloaded once and then served from the disk cache."""
from __future__ import annotations

import io

from khordegir import dictionary as dic

JPEG = b"\xff\xd8\xff\xe0" + b"x" * 2000
URL = "https://commons.wikimedia.org/wiki/Special:FilePath/Apple.jpg?width=330"


class _Resp(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self._url = url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_downloaded_once_then_from_disk_and_pruned(tmp_path, monkeypatch):
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path))
    calls = []

    def fake_open(req, timeout=0):
        calls.append(req.full_url)
        return _Resp(JPEG, "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Apple.jpg/330px-Apple.jpg")

    monkeypatch.setattr(dic.urllib.request, "urlopen", fake_open)
    data, ctype, how = dic.cached_image(URL)
    assert (data, ctype, how) == (JPEG, "image/jpeg", "miss") and len(calls) == 1
    data, ctype, how = dic.cached_image(URL)
    assert how == "hit" and data == JPEG and len(calls) == 1  # no second download
    st = dic.img_cache_stats()
    assert st["files"] == 1 and st["bytes"] == len(JPEG)

    # offline: a cached picture still shows, a new one is None (the page falls back to the icon)
    def offline(req, timeout=0):
        raise OSError("offline")
    monkeypatch.setattr(dic.urllib.request, "urlopen", offline)
    assert dic.cached_image(URL)[2] == "hit"
    assert dic.cached_image(URL.replace("Apple", "Pear")) is None

    # only Wikimedia https addresses
    assert dic.cached_image("https://example.com/x.jpg") is None and not dic.img_allowed("http://commons.wikimedia.org/x")

    # the size cap: the least recently used pictures go first
    monkeypatch.setattr(dic, "IMG_CACHE_MAX", len(JPEG) * 2)
    monkeypatch.setattr(dic.urllib.request, "urlopen", fake_open)
    import os, time
    old = dic.img_cache_dir() / (dic.hashlib.sha256(URL.encode()).hexdigest() + ".img")
    os.utime(old, (time.time() - 100, time.time() - 100))
    dic.cached_image(URL.replace("Apple", "B"))
    dic.cached_image(URL.replace("Apple", "C"))
    assert not old.exists() and dic.img_cache_stats()["files"] == 2


def test_pronunciation_finds_the_us_recording_caches_it_and_remembers_none(tmp_path, monkeypatch):
    import json as _json
    monkeypatch.setenv("KHORDEGIR_DICT_DIR", str(tmp_path))
    OGG = b"OggS" + b"\0" * 500
    calls = []

    def fake_open(req, timeout=0):
        u = req.full_url; calls.append(u)
        if u.startswith(dic.WIKT_API):
            imgs = [{"title": "File:En-uk-thorough.ogg"}, {"title": "File:En-us-thorough.ogg"}, {"title": "File:Map.png"}] if "thorough" in u else []
            return _Resp(_json.dumps({"query": {"pages": [{"title": "x", "images": imgs}]}}).encode(), u)
        if u.startswith(dic.COMMONS_API):
            return _Resp(_json.dumps({"query": {"pages": [
                {"title": "File:En-us-thorough.ogg", "imageinfo": [{"url": "https://upload.wikimedia.org/wikipedia/commons/b/b0/En-us-thorough.ogg?utm=x"}]},
                {"title": "File:En-uk-thorough.ogg", "imageinfo": [{"url": "https://upload.wikimedia.org/x/En-uk-thorough.ogg"}]}]}}).encode(), u)
        return _Resp(OGG, u)

    monkeypatch.setattr(dic.urllib.request, "urlopen", fake_open)
    data, ct, how = dic.pronunciation("thorough")
    assert (data, ct, how) == (OGG, "audio/ogg", "miss")
    assert calls[-1] == "https://upload.wikimedia.org/wikipedia/commons/b/b0/En-us-thorough.ogg"  # en-us first
    n = len(calls)
    assert dic.pronunciation("thorough")[2] == "hit" and len(calls) == n  # cached: nothing downloaded
    assert dic.pronunciation("zzqxw") is None
    n = len(calls)
    assert dic.pronunciation("zzqxw") is None and len(calls) == n  # "no recording" remembered
    assert dic.pronunciation("two words") is None
