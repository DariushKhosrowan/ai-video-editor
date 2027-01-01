import json, yaml, sys, re
sys.path.insert(0, '/workspace/work/oswald')
from imgs import IMG, AI
from build import LOCAL  # noqa  (re-runs build, prints stats)

V = '/workspace/work/kh-oswald/khordegir-studio/videos/oswald-act-alone-en'
d = json.load(open('/workspace/work/oswald/out.json'))
slides, chapters, files, order = d['slides'], d['chapters'], d['files'], d['order']

TITLE = "Did Oswald Really Act Alone? The JFK Evidence on Trial"
ALTS = ["JFK: One Gunman or a Conspiracy? Both Sides on Trial",
        "The Tape That Said a Second Gunman Shot at JFK",
        "The JFK Files: Did Oswald Act Alone?"]
# chapter timestamps @150 wpm
def words(s): return len(re.sub(r'\[pause\]', ' ', s['say']).split())
t = 0.0; starts = {}
for s in slides:
    starts.setdefault(s['act'], t); t += words(s) / 150 * 60 + (1.4 if '[pause]' in s['say'] else 0)

def mmss(x): return f"{int(x//60)}:{int(x%60):02d}"
yt_ch = ["0:00 'I'm just a patsy'"] + [f"{mmss(starts[i])} {n}" for i, n in
         zip(range(2, 7), ["Dallas, 12:30", "The case for one gunman", "The case for a conspiracy", "The sound and the files", "The verdict"])]

SOURCES = [
 ("https://www.archives.gov/research/jfk/warren-commission-report", "Report of the President's Commission (Warren Report), 1964"),
 ("https://www.archives.gov/research/jfk/select-committee-report", "House Select Committee on Assassinations, Final Report, 1979"),
 ("https://en.wikipedia.org/wiki/Dictabelt_evidence_relating_to_the_assassination_of_John_F._Kennedy", "Dictabelt recording: BBN, Weiss & Aschkenasy, Barber, NAS 1982, FBI 1980, Thomas 2001, Linsker et al. 2005"),
 ("https://en.wikipedia.org/wiki/United_States_House_Select_Committee_on_Assassinations", "HSCA conclusions, ballistics, pathology and photo panels, Joannides"),
 ("https://en.wikipedia.org/wiki/Warren_Commission", "Warren Commission conclusions, internal disagreement, weak points, 'benign cover-up'"),
 ("https://en.wikipedia.org/wiki/Lee_Harvey_Oswald", "Oswald biography, rifle purchase, Walker, New Orleans, Mexico City, Tippit, arrest"),
 ("https://en.wikipedia.org/wiki/Single-bullet_theory", "Single-bullet theory, CE 399, FBI test firing"),
 ("https://en.wikipedia.org/wiki/President_John_F._Kennedy_Assassination_Records_Collection_Act_of_1992", "JFK Records Act, 2017–2025 releases"),
 ("https://nsarchive2.gwu.edu/NSAEBB/NSAEBB493/docs/intell_ebb_026.PDF", "Robarge, CIA Studies in Intelligence — McCone and the 'benign cover-up'"),
 ("https://oversight.house.gov/release/task-force-on-the-declassification-of-federal-secrets-releases-report-on-status-of-jfk-assassination-files/", "House Oversight task force report, 30 Nov 2026"),
 ("https://www.cbsnews.com/news/jfk-files-report-house-task-force-congress-cia/", "CBS News, 30 Nov 2026 — task force findings"),
 ("https://www.newsweek.com/jfk-assassination-report-full-pdf-cia-lee-harvey-oswald-12780016", "Newsweek, 30 Nov 2026 — what the report does not establish"),
 ("https://news.gallup.com/poll/514310/decades-later-americans-doubt-lone-gunman-killed-jfk.aspx", "Gallup, Nov 2023 — 65% believe others were involved"),
]
desc = f"""Did Lee Harvey Oswald really act alone? In 1964 the Warren Commission said yes. In 1979 a House committee said Kennedy was "probably assassinated as a result of a conspiracy" — because of one police recording. And in November 2026 a House task force said the CIA's interest in Oswald was "high-level and ongoing". I put both sides on trial and give my verdict at the end.

In this episode: what happened in Dealey Plaza on 22 November 1963; the case for one gunman — the rifle bought as "A. Hidell", the backyard photo, the bullets, the wounds and the witnesses; the case for a conspiracy — doubters on the Commission, the grassy knoll, Oswald's Cold War life, Mexico City and Jack Ruby; the Dictabelt recording and how it fell apart; and the secrets the CIA kept, from the "benign cover-up" to the 2025 files.

The verdict is my judgment, clearly marked; every fact is sourced. This is about a historical question, not about anyone's politics today.

Chapters
""" + "\n".join(yt_ch) + "\n\nSources\n" + "\n".join(f"{u} ({n})" for u, n in SOURCES) + """
Full claim-by-claim list: FACT-AUDIT.md in the project folder.

Pictures: public-domain U.S. government records (Warren Commission and HSCA exhibits, National Archives), Library of Congress photographs and Creative Commons images from Wikimedia Commons (credits in the video's licence file). A few symbolic scenes (a courtroom, a radio handset, a tape machine, redacted files) are AI illustrations, not historical evidence. No graphic images are shown.

(Chapter times are estimated at 150 words per minute; adjust after the voice-over is cut.)

Lone gunman or conspiracy? Tell me in the comments.

#jfk #history #asho"""

TAGS = ["jfk assassination", "lee harvey oswald", "did oswald act alone", "jfk files", "jfk conspiracy", "warren commission",
        "grassy knoll", "magic bullet", "single bullet theory", "hsca", "dictabelt", "jack ruby", "history debate",
        "history explained", "asho history"]

def find(fr):
    for i, s in enumerate(slides, 1):
        if fr in s['say']: return i
    raise KeyError(fr)
shorts = [{"beats": [1, 4], "seconds": 20, "hook_caption": "HIS LAST WORDS TO REPORTERS", "title": "'I'm just a patsy': the line that started 60 years of doubt"}]
a = find("Then, in the final weeks, came a recording"); shorts.append({"beats": [a, a + 4], "seconds": 35, "hook_caption": "THE TAPE THAT FOUND A 2ND GUNMAN", "title": "The police tape that 'proved' a second JFK gunman"})
b = find("The first crack came from"); shorts.append({"beats": [b, b + 3], "seconds": 35, "hook_caption": "THEN SOMEONE HEARD A VOICE", "title": "How one voice destroyed the JFK second-gunman tape"})
c = find("And the CIA's own chief historian"); shorts.append({"beats": [c, c + 2], "seconds": 30, "hook_caption": "THE CIA ADMITTED A 'COVER-UP'", "title": "The CIA's 'benign cover-up' of the JFK case, explained"})
v = find("Here's my verdict"); shorts.append({"beats": [v, v + 3], "seconds": 35, "hook_caption": "MY VERDICT ON OSWALD", "title": "Did Oswald act alone? My verdict in 30 seconds"})

CQ = "Did Oswald act alone, or was there a conspiracy? Pick a side in the comments."
doc = {
 'title': TITLE, 'style': 'viral-v2', 'theme': 'mazda-media', 'presenter': 'hidden', 'episode_format': 'debate',
 'authenticity': {'opening': 'source-quote',
                  'angle': "Separate two questions everyone mixes up — who fired, and what the government hid — and show the physical evidence answers the first while the declassified files only prove the second."},
 'debate': {'claim': "Lee Harvey Oswald assassinated President Kennedy alone.",
            'sides': ["Lone-gunman view (Warren Commission 1964; HSCA ballistics, photo and pathology panels; NAS 1982; DOJ 1988): the rifle bought as 'A. Hidell', three cases at the window, bullets matched to his rifle to the exclusion of all others, wounds from behind and above, Tippit's murder",
                      "Conspiracy view (HSCA 1979 'probably a conspiracy'; Commission doubters Russell, Cooper, Boggs; critics of the single-bullet theory): the Dictabelt acoustics (95%), witnesses at the grassy knoll, Oswald's Soviet/Cuban contacts, Ruby's silencing of him, and proven CIA/FBI concealment (Robarge 2014; House task force 2026)"],
            'verdict': "Oswald fired the shots and almost certainly acted alone; the only scientific evidence of a second gunman collapsed. The agencies' concealment is proven and explains the doubt, but it proves secrecy, not a second shooter. Verdict on the historical question only.",
            'closing_question': CQ,
            'shorts': [f"beats {s['beats'][0]}–{s['beats'][1]}: {s['title']}" for s in shorts]},
 'stance': {'iran_related': False},
 'chapters': chapters,
 'youtube': {'title': TITLE, 'alternate_titles': ALTS,
             'thumbnail': {'file': 'thumbnail.jpg', 'text': 'ONE GUNMAN?',
                           'concept': "Dariush's own real photo on the right, looking up and left, sceptical; left: the real sixth-floor corner window of the Texas School Book Depository (Library of Congress, PD) with a thin gold ring on the window; big white text ONE GUNMAN? Title asks 'acted alone'; thumbnail asks how many — complementary, no repeated words.",
                           'composition': 'window-ring-host-right', 'face': 'host-photo'},
             'description': desc, 'chapters': yt_ch, 'tags': TAGS, 'category': 27, 'made_for_kids': False,
             'playlist': 'history-on-trial', 'playlist_position': 2, 'publish_at': '2027-01-04T20:00:00Z',
             'synthetic_media': False, 'pinned_comment': CQ, 'shorts': shorts},
 'slides': slides,
}
hdr = f"""# Asho History · {TITLE} — SOURCE OF TRUTH (edit this file). Style kit: viral-v2 · theme mazda-media (asho-history).
# Debate format (PRINCIPLES.md #26, #36, #37). {len(slides)} beats. Host on camera: beats with template host_cam (cam/*.webm are PLACEHOLDERS — replace with Dariush's own takes, see HANDOFF.md).
# Real public-domain / CC pictures first (img/LICENSES.md); AI only for symbolic scenes (no real person's likeness).
# say = teleprompter text. Check: python3 -m khordegir lint .   Review: python3 -m khordegir stills .
"""
open(f'{V}/video.yaml', 'w').write(hdr + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=150))

# generate.yaml
CROP = {k: 'blur' for k in ['mug','mugbw','oswaldportrait','jfk','jfkwarren','tsbd1963','tsbdloc','frontpage','dailynews','brennan','earlwarren','warrenreport','backyard','hidell','kleinsad','hscareport','hscapage','minsk','marina','leaflets','leaflet2','walker','shells','riflefound','sniperelm','sniperhouston','dealeymap','aerial','hscaroom','fd302','archivesnight','grave','wanted','tippitsim','revolver','sbt','magic','theater1963','waveform','bus','ruby','fragment','cartridge','clip','ce399','tippitx','knoll','sixthview','crowds','garrison','cia','archives','umbrella','tramps']}
imgs = []
for b, beat in order:
    f = files[b]
    e = {'file': f, 'beat': beat, 'subject': b}
    if b in IMG: e['commons'] = IMG[b]
    if b in CROP: e['crop'] = CROP[b]
    elif b in AI: e['ai'] = AI[b]
    elif b in LOCAL:
        e['local'] = LOCAL[b][0]; e['licence'] = LOCAL[b][1]
    imgs.append(e)
gen = {'size': [1920, 1080], 'quality': 90, 'build': 'none', 'lint': False, 'images': imgs}
open(f'{V}/generate.yaml', 'w').write(yaml.safe_dump(gen, allow_unicode=True, sort_keys=False, width=150))
open(f'{V}/image-prompts.txt', 'w').write("\n\n".join(f"{files[b]}: {AI[b]}" for b, _ in order if b in AI) + "\n")
meta = {'slug': 'oswald-act-alone-en', 'style': 'viral-v2', 'theme': 'mazda-media', 'beats': len(slides), 'title': TITLE,
        'alternate_titles': ALTS, 'thumbnail': doc['youtube']['thumbnail'],
        'hook_15s': " ".join(s['say'].replace('[pause]', '') for s in slides[:2]),
        'description': desc, 'chapters': yt_ch, 'tags': TAGS, 'pinned_comment': CQ, 'shorts': shorts,
        'end_screen': [x['title'] for x in slides[-1]['videos']],
        'estimated_runtime': mmss(t), 'narration_words': sum(words(s) for s in slides),
        'sources': [u for u, _ in SOURCES], 'publish_at': '2027-01-04T20:00:00Z', 'playlist': 'history-on-trial'}
json.dump(meta, open(f'{V}/metadata.json', 'w'), indent=1, ensure_ascii=False)
print('runtime', mmss(t), 'shorts', [s['beats'] for s in shorts], yt_ch)
