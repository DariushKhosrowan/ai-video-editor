"""Verify candidate breakout videos: watch-page title/date/views/channel/subs-now + channel recent-upload median."""
import json, re, sys, statistics, concurrent.futures as cf
import yt


def num(s):
    if not s: return None
    s = s.replace(",", "").replace(" views", "").replace(" view", "").replace("subscribers", "").strip()
    m = re.match(r"([\d.]+)\s*(K|M|B|thousand|million)?", s)
    if not m: return None
    return int(float(m.group(1)) * {"K": 1e3, "thousand": 1e3, "M": 1e6, "million": 1e6, "B": 1e9}.get(m.group(2), 1))


def one(vid):
    out = {"id": vid}
    try:
        out.update(yt.video2(vid))
    except Exception as e:
        out["err"] = str(e); return out
    ch = out.get("channel_url")
    if ch:
        try:
            m = yt.channel(ch.lstrip("/"))
            vals = []
            for it in m["items"]:
                v = it.get("views") or (it.get("meta") or "").split(" · ")[0]
                n = num(v)
                if n is not None: vals.append((it.get("title"), n, it.get("meta") or it.get("age")))
            out["channel_subs_page"] = m["subs"]; out["channel_videos"] = m["videos"]
            recent = [n for _, n, _ in vals[:15]]
            out["recent_uploads_n"] = len(recent)
            out["recent_median_views"] = int(statistics.median(recent)) if recent else None
            out["recent_uploads"] = vals[:15]
        except Exception as e:
            out["ch_err"] = str(e)
    return out


if __name__ == "__main__":
    ids = [l.split()[0] for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, ids))
    json.dump(res, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
    for r in res:
        print(r.get("id"), "|", r.get("channel"), "|", r.get("channel_subs_now"), "|", (r.get("title") or "")[:60], "|",
              r.get("views"), "|", r.get("date"), "| median", r.get("recent_median_views"), "| n", r.get("recent_uploads_n"), r.get("err", ""))
