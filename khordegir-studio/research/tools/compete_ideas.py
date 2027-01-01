"""Competition check: for each planned episode, the top YouTube search results, their channel size, views and age."""
import json, concurrent.futures as cf, statistics
import yt
from verify import num

TOPICS_OLD = {
 "oswald-act-alone-en": "did oswald act alone",
 "pyramids-built-by-slaves-en": "were the pyramids built by slaves",
 "exodus-really-happen-en": "did the exodus really happen",
 "cleopatra-egyptian-greek-en": "was cleopatra egyptian or greek",
 "was-300-a-lie-en": "300 movie historical accuracy",
 "columbus-hero-or-villain-en": "columbus hero or villain",
 "library-of-alexandria-burned-en": "who burned the library of alexandria",
 "richard-iii-child-killer-en": "richard iii princes in the tower",
 "nero-monster-or-framed-en": "was nero a monster",
 "rumi-persian-turkish-afghan-en": "rumi persian turkish or afghan",
 "shroud-of-turin-en": "shroud of turin real or fake",
}
TOPICS = {
 "idea-xerxes": "was xerxes a tyrant",
 "idea-persians-look": "what did ancient persians actually look like",
 "idea-persepolis-burn": "why did alexander burn persepolis",
 "idea-cyrus-cylinder": "cyrus cylinder first human rights charter",
 "idea-khwarizmi": "was al khwarizmi persian or arab",
 "idea-immortals": "persian immortals real history",
}
cache = json.load(open("chan_cache.json"))

def chan(c):
    if c in cache: return cache[c]
    try:
        m = yt.channel(c.lstrip("/")); cache[c] = {"subs": m["subs"], "videos": m["videos"], "name": m["name"]}
    except Exception as e: cache[c] = {"err": str(e)}
    return cache[c]

out = {}
def do(slug):
    q = TOPICS[slug]
    items = yt.search(q, 15)
    for it in items:
        it["views_n"] = num(it["views"])
        c = chan(it["ch_url"]) if it.get("ch_url") else {}
        it["subs_n"] = num(c.get("subs"))
    return slug, q, items

with cf.ThreadPoolExecutor(6) as ex:
    for slug, q, items in ex.map(do, TOPICS):
        top = items[:10]
        vs = [i["views_n"] or 0 for i in top]
        big = sum(1 for i in top if (i["subs_n"] or 0) >= 1_000_000)
        small_hits = [i for i in top if (i["subs_n"] or 10**9) < 50_000 and (i["views_n"] or 0) >= 100_000]
        out[slug] = {"query": q, "top10_median_views": int(statistics.median(vs)) if vs else 0,
                     "top10_channels_1M_plus": big, "small_channel_hits_in_top10": len(small_hits), "results": top}
        print(f"\n## {slug} ({q}) median {out[slug]['top10_median_views']:,} | 1M+ channels {big}/10 | small hits {len(small_hits)}")
        for i in top:
            print(f"  {i['views_n'] or 0:>10,} | subs {i['subs_n'] or 0:>9,} | {i['age']:>10} | {i['len']:>8} | {i['channel'][:22]:22} | {i['title'][:70]}")
json.dump(cache, open("chan_cache.json", "w"), indent=1)
json.dump(out, open("competition_ideas.json", "w"), indent=1, ensure_ascii=False)
