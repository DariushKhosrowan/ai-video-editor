import re, sys, yaml, json, collections
sys.path.insert(0, '/workspace/work/oswald')
from imgs import IMG, AI
from beats import B, CH

OUT = sys.argv[1] if len(sys.argv) > 1 else '/workspace/work/oswald/out'
IMGFIELDS = ('photo', 'image', 'a_image', 'b_image', 'map')
LOCAL = {
 'endcard_alex': ('/workspace/work/kh-oswald/khordegir-studio/videos/alexander-two-memories-en/thumbnail.jpg',
                  {'name': "Asho History's own thumbnail", 'author': 'Asho History', 'source': 'videos/alexander-two-memories-en/thumbnail.jpg'}),
 'endcard_shroud': ('/workspace/work/kh-oswald/khordegir-studio/videos/shroud-of-turin-en/thumbnail.jpg',
                  {'name': "Asho History's own thumbnail", 'author': 'Asho History', 'source': 'videos/shroud-of-turin-en/thumbnail.jpg'}),
}
def base(k):
    if k in IMG or k in AI or k in LOCAL: return k
    b = k[:-1] if k[-1].isdigit() else k
    if b in IMG or b in AI or b in LOCAL: return b
    raise KeyError(k)

files = {}      # base -> filename
uses = collections.Counter()
order = []

def fname(k, beat):
    b = base(k)
    if b not in files:
        files[b] = f"b{beat:03d}-{b.replace('_', '')}.jpg"
        order.append((b, beat))
    uses[b] += 1
    return files[b]

slides = []
chap_titles = [c[0] for c in CH]
for i, s in enumerate(B, 1):
    s = json.loads(json.dumps(s))
    for f in IMGFIELDS:
        if isinstance(s.get(f), str) and not s[f].startswith('cam/'):
            s[f] = fname(s[f], i)
    for lst in ('panels', 'videos'):
        for p in s.get(lst, []) or []:
            for f in ('image', 'photo'):
                if isinstance(p.get(f), str):
                    p[f] = fname(p[f], i)
    s['chapter_title'] = chap_titles[s['act'] - 1]
    slides.append(s)

# ---- post-process: camera moves, template variety, pattern interrupts
MOVES = [({'x': 50, 'y': 45, 'z': 1.0}, {'x': 50, 'y': 45, 'z': 1.22}), ({'x': 45, 'y': 50, 'z': 1.2}, {'x': 55, 'y': 50, 'z': 1.2}),
         ({'x': 50, 'y': 55, 'z': 1.25}, {'x': 50, 'y': 45, 'z': 1.05}), ({'x': 58, 'y': 50, 'z': 1.18}, {'x': 42, 'y': 50, 'z': 1.18})]
INTER = {'but_wait', 'chapter_progress', 'question_hook', 'true_false', 'stat_counter', 'versus_split', 'top_countdown', 'map_pin', 'kinetic_words', 'montage', 'zoom_to_detail', 'chapter_map', 'chapter_title', 'chapter_overview', 'number_morph', 'group_chat', 'data_reveal', 'annotate_text', 'big_number', 'vote_tally', 'stamp_sequence', 'map_dots', 'subscribe_nudge', 'rehook_card', 'split_crack', 'number_grid'}
SLAM = {}
run = 0; tsec = 0.0; last_int = 0.0; mv = 0
STOP = set('that this with from their there which would about where after before every other these those could never still'.split())
for s in slides:
    s.pop('on_camera', None)
    if s['template'] == 'viral_podcast':
        run += 1
        if run == 3:
            s['template'] = 'parallax_photo'; s['image'] = s.pop('photo'); s['title'] = s.pop('text', '')[:50]
            s['move'] = ['push', 'pan', 'rise', 'pull'][mv % 4]; s.pop('motion', None); run = 0
        else:
            a, b = MOVES[mv % 4]; s['shot'] = {'from': a, 'to': b}
        mv += 1
    else:
        run = 0
    dur = len(re.sub(r'\[pause\]', ' ', s['say']).split()) / 150 * 60
    if s['template'] in INTER:
        last_int = tsec + dur
    elif tsec + dur - last_int > 22 and s['template'] in ('viral_podcast', 'parallax_photo', 'kinetic_text', 'quote_cinematic', 'quote_highlight', 'checklist_reveal', 'timeline_track', 'split_screen', 'bad_vs_good'):
        cands = [w.strip('.,?!:;"\'') for w in re.sub(r'\[pause\]', ' ', s['say']).split()]
        cands = [w for w in cands if w.isalpha() and len(w) >= 5 and w.lower() not in STOP]
        if cands:
            w = max(cands, key=len)
            for pref, ww in SLAM.items():
                if s['say'].startswith(pref): w = ww
            s['cine_slam'] = [{'word': w, 'text': w.upper() + '.'}]
            last_int = tsec + dur
    tsec += dur

chapters = []
for t, short, k in CH:
    chapters.append({'title': t, 'short': short, 'image': files.get(base(k)) or fname(k, 1)})

words = sum(len(re.sub(r'\[pause\]', ' ', s['say']).split()) for s in slides)
print('beats', len(slides), 'words', words, 'min@150', round(words / 150, 2))
over = {k: v for k, v in uses.items() if v > 2}
print('over-used', over)
# consecutive repeats
prev = set()
for i, s in enumerate(slides, 1):
    cur = {s.get(f) for f in IMGFIELDS if s.get(f)} | {p.get('image') or p.get('photo') for p in s.get('panels', []) or []}
    cur.discard(None)
    if cur & prev:
        print('consecutive repeat at beat', i, cur & prev)
    prev = cur
for i, s in enumerate(slides, 1):
    first = re.split(r'(?<=[.?!])\s+', s['say'])[0]
    if i == 1: print('first line words', len(first.split()))
json.dump({'slides': slides, 'chapters': chapters, 'files': files, 'order': order}, open(OUT + '.json', 'w'), indent=1)
