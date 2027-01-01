import json, re, sys, concurrent.futures as cf
import yt

def num(s):
    if s is None: return None
    s = s.replace(",", "").replace(" views", "").replace(" view", "").replace("subscribers", "").strip()
    m = re.match(r"([\d.]+)\s*(K|M|B|thousand|million)?", s)
    if not m: return None
    v = float(m.group(1)); u = m.group(2)
    mult = {"K": 1e3, "thousand": 1e3, "M": 1e6, "million": 1e6, "B": 1e9}.get(u, 1)
    return int(v * mult)

queries = [l.strip() for l in open(sys.argv[1]) if l.strip()]
out_path = sys.argv[2]
res = {}
def do_q(q):
    try: return q, yt.search(q, 20)
    except Exception as e: return q, []
with cf.ThreadPoolExecutor(8) as ex:
    for q, items in ex.map(do_q, queries):
        for it in items:
            it["query"] = q
            it["views_n"] = num(it["views"]) if it["views"] else None
            if it["id"] not in res: res[it["id"]] = it
chans = {it["ch_url"] for it in res.values() if it.get("ch_url") and (it["views_n"] or 0) >= 100000}
try: cache = json.load(open("chan_cache.json"))
except Exception: cache = {}
def do_c(c):
    if c in cache: return c, cache[c]
    try:
        m = yt.channel(c.lstrip("/") if c.startswith("/@") else c.split("/")[-1])
        return c, {"subs": m["subs"], "videos": m["videos"], "name": m["name"]}
    except Exception as e: return c, {"err": str(e)}
with cf.ThreadPoolExecutor(8) as ex:
    for c, m in ex.map(do_c, chans): cache[c] = m
json.dump(cache, open("chan_cache.json", "w"), indent=1)
rows = []
for it in res.values():
    c = cache.get(it.get("ch_url"))
    if not c or it["views_n"] is None: continue
    subs = num(c.get("subs"))
    if not subs: continue
    it["subs_now"] = subs; it["ratio"] = round(it["views_n"] / subs, 1)
    rows.append(it)
rows.sort(key=lambda r: -r["ratio"])
json.dump(rows, open(out_path, "w"), indent=1, ensure_ascii=False)
for r in rows:
    if r["subs_now"] < 60000 and r["ratio"] >= 8:
        print(f'{r["ratio"]:>7} {r["subs_now"]:>7} {r["views_n"]:>9} {r["len"]:>7} {r["age"]:>12} | {r["channel"]} | {r["title"]} | {r["id"]}')
