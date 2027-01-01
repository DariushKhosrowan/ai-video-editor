"""Tiny YouTube scraper for research verification (public pages only)."""
import json, re, sys, urllib.request, urllib.parse, html

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9", "Cookie": "CONSENT=YES+1; SOCS=CAI"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")


def _json_after(text, marker):
    i = text.find(marker)
    if i < 0:
        return None
    i = text.find("{", i)
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(text[i:])
    return obj


def video(vid):
    t = get(f"https://www.youtube.com/watch?v={vid}&hl=en")
    pr = _json_after(t, "ytInitialPlayerResponse =")
    vd = pr.get("videoDetails", {}) if pr else {}
    mf = (pr or {}).get("microformat", {}).get("playerMicroformatRenderer", {})
    caps = (pr or {}).get("captions", {}).get("playerCaptionsTracklistRenderer", {}).get("captionTracks", [])
    return {
        "id": vid, "title": vd.get("title"), "channel": vd.get("author"), "channel_id": vd.get("channelId"),
        "views": int(vd.get("viewCount", 0) or 0), "length_s": int(vd.get("lengthSeconds", 0) or 0),
        "published": mf.get("publishDate"), "uploaded": mf.get("uploadDate"),
        "owner_url": mf.get("ownerProfileUrl"), "category": mf.get("category"),
        "desc": (vd.get("shortDescription") or "")[:300],
        "caption_langs": [c.get("languageCode") + (":asr" if c.get("kind") == "asr" else "") for c in caps],
        "caption_url": next((c["baseUrl"] for c in caps if c.get("languageCode", "").startswith("en")), None),
    }


def transcript(vid, seconds=20):
    v = video(vid)
    u = v.get("caption_url")
    if not u:
        return None
    x = get(u)
    out = []
    for m in re.finditer(r'<text start="([\d.]+)"[^>]*>(.*?)</text>', x, re.S):
        st = float(m.group(1))
        if st > seconds:
            break
        out.append(html.unescape(html.unescape(m.group(2))).replace("\n", " "))
    return " ".join(out)


def _walk(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from _walk(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v, key)


def _txt(x):
    if not x:
        return ""
    if "simpleText" in x:
        return x["simpleText"]
    return "".join(r.get("text", "") for r in x.get("runs", []))


def channel(handle_or_id, tab="videos", sort_popular=False):
    base = f"https://www.youtube.com/{handle_or_id}" if handle_or_id.startswith("@") else f"https://www.youtube.com/channel/{handle_or_id}"
    t = get(base + f"/{tab}?hl=en")
    d = _json_after(t, "var ytInitialData =")
    meta = {}
    hdr = json.dumps(d)[:0]
    # subscriber text
    subs = re.search(r'"([\d.,]+(?: thousand| million|[KM])?) subscribers', t)
    vids = re.search(r'subscribers, ([\d,]+) videos', t) or re.search(r'"([\d,]+) videos"', t)
    title = re.search(r'<meta property="og:title" content="([^"]+)"', t)
    meta.update(subs=subs.group(1) if subs else None, videos=vids.group(1) if vids else None,
                name=html.unescape(title.group(1)) if title else None, url=base)
    items = []
    for r in _walk(d, "richItemRenderer"):
        c = r.get("content", {})
        v = c.get("videoRenderer")
        if v:
            items.append({"id": v.get("videoId"), "title": _txt(v.get("title")), "views": _txt(v.get("viewCountText")),
                          "age": _txt(v.get("publishedTimeText")), "len": _txt(v.get("lengthText"))})
        lv = c.get("lockupViewModel")
        if lv:
            md = lv.get("metadata", {}).get("lockupMetadataViewModel", {})
            rows = []
            for p in _walk(md, "metadataParts"):
                rows.append(" · ".join(q.get("text", {}).get("content", "") for q in p))
            items.append({"id": lv.get("contentId"), "title": md.get("title", {}).get("content"), "meta": " | ".join(rows)})
    meta["items"] = items
    return meta


def search(q, n=20):
    t = get("https://www.youtube.com/results?hl=en&search_query=" + urllib.parse.quote(q))
    d = _json_after(t, "var ytInitialData =")
    out = []
    for v in _walk(d, "videoRenderer"):
        out.append({"id": v.get("videoId"), "title": _txt(v.get("title")), "channel": _txt(v.get("ownerText")),
                    "views": _txt(v.get("viewCountText")), "age": _txt(v.get("publishedTimeText")),
                    "len": _txt(v.get("lengthText")),
                    "ch_url": (v.get("ownerText", {}).get("runs", [{}])[0].get("navigationEndpoint", {})
                               .get("browseEndpoint", {}).get("canonicalBaseUrl"))})
        if len(out) >= n:
            break
    return out


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    fn = {"video": video, "channel": channel, "search": search, "transcript": transcript}[cmd]
    print(json.dumps(fn(arg), ensure_ascii=False, indent=1))


def video2(vid):
    """Watch-page ytInitialData (works when the player response is bot-walled)."""
    t = get(f"https://www.youtube.com/watch?v={vid}&hl=en")
    d = _json_after(t, "var ytInitialData =") or {}
    out = {"id": vid, "url": f"https://www.youtube.com/watch?v={vid}"}
    for p in _walk(d, "videoPrimaryInfoRenderer"):
        out["title"] = _txt(p.get("title"))
        out["date"] = _txt(p.get("dateText"))
        vc = p.get("viewCount", {}).get("videoViewCountRenderer", {})
        out["views"] = int(vc.get("originalViewCount") or 0) or _txt(vc.get("viewCount"))
        break
    for s in _walk(d, "videoOwnerRenderer"):
        out["channel"] = _txt(s.get("title"))
        out["channel_subs_now"] = _txt(s.get("subscriberCountText"))
        out["channel_url"] = s.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("canonicalBaseUrl")
        break
    m = re.search(r'"lengthSeconds":"(\d+)"', t)
    if m:
        out["length_s"] = int(m.group(1))
    return out
