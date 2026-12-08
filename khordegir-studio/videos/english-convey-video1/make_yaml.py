"""English Convey · Video #1 — build the recording deck (video.yaml) from script-final.md.

v2 (2026-12-07): viral-podcast pacing — one visual change every ~4–10 s of narration (≈1 beat per 1–3 script
sentences), many photos, presenter hidden ("hide me": no camera box; full-frame visuals, voice still recorded).

* Every beat's `say` is the exact script text it covers (asterisks removed). `check_alignment()` proves that the
  beats, joined in order, reproduce the whole spoken script (Parts 1–5, [PAUSE] cues -> "(pause)"), so the
  teleprompter shows the right line for every slide and nothing is skipped or invented.
* Every number / study claim on screen comes from ../FACT-CHECK.md and ../research/FACT-SHEET.md (see STYLE-GUIDE.md
  "fact rules"); interpretations are labelled ("our interpretation", "in our view", "untested").
* Photos: names without a folder resolve to slides/img/ (Wikimedia Commons photos, `wm-*`, + episode images)
  or to the studio library khordegir/assets/. Licences: slides/img/LICENSES.md.

Usage (from this folder):  python3 make_yaml.py ../script-final.md   -> video.yaml (+ alignment check)
Build/review with the studio (ai-video-editor/khordegir-studio):
  python3 -m khordegir lint   <this folder>
  python3 -m khordegir stills <this folder>            # contact-sheet.png + slides.pdf + QA report
  python3 -m khordegir build  <this folder>            # slide-NN.mp4 + steps.json + prompter.html
"""
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SCRIPT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "script-final.md"

# ------------------------------------------------------------------ helpers (one per visual grammar)


def vp(photo, text="", motion="zoom-in", look="pure-cinema", font="viral-sans", pos="lower", stat=None, label=None):
    """Full-bleed photo b-roll beat (Ken Burns + optional short kinetic caption)."""
    d = dict(template="viral_podcast", photo=photo, motion=motion, visual_look=look, font_style=font, text_position=pos)
    if text:
        d["text"] = text
    if stat:
        d["stat_value"], d["stat_label"] = stat, label or ""
    return d


def bg(image, dim=0.72):
    return {"image": image, "dim": dim}


ASCH = "Asch (1955), Scientific American 193(5), 31–35"
FLYNN = "Flynn & Lake (2008), JPSP 95(1), 128–143"
GIVI = "Givi & Kirk (2024), JPSP 126(6), 1103–1115"
MONIN = "Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93"
GOFF = "Goffman (1959), The Presentation of Self in Everyday Life"

CH1, CH2, CH3, CH4, CH5 = "THE PAUSE", "FORCE 1 · FEAR IN YOUR HEAD", "FORCE 2 · SILENT JUDGMENT", "FORCE 3 · GROUP PRESSURE", "SAYING NO CALMLY"

# ------------------------------------------------------------------ the beats: (say, slide fields)
# act / chapter switch with the script's Parts.
BEATS = [
    # ── Part 1 — Five Seconds of Tension
    (1, CH1, "Picture four friends at a café table.",
     vp("cafe-friends.jpg", "Four friends. *One* table.", "zoom-in", "vibrant-hook", pos="center")),
    (1, CH1, "Someone lifts a phone to film the table for social media.",
     vp("wm-phone-bokeh.jpg", "Phone up. *Recording.*", "push-drift")),
    (1, CH1, "Three friends lean into the shot.",
     vp("dinner-party-wine.jpg", "Three lean *in*…", "pan-right")),
    (1, CH1, "The fourth smiles and quietly says, \"I'm good, thanks.\"",
     dict(template="kinetic_text", eyebrow="THE FOURTH FRIEND", text="*\"I'm good, thanks.\"*", subtext="Two quiet words.", bg_image="warm-boundary-cafe.jpg")),
    (1, CH1, "No explanation. No apology. No anger. Just that calm refusal. (pause)",
     vp("calm-coffee.jpg", "No explanation. No apology. *No anger.*", "drift-up", "noir-doc", "cinema-impact")),
    (1, CH1, "For a moment, the conversation stops. Someone looks down at their phone. Another friend looks away.",
     vp("rainy-window-cafe.jpg", "The conversation *stops*.", "pan-left", "noir-doc")),
    (1, CH1, "Why can two quiet words make a room freeze?",
     dict(template="hook_title", kicker="THE QUESTION", title="Why can two quiet words", accent_line="make a room freeze?", background=bg("wm-cafe-table-phone.jpg", 0.62))),
    (1, CH1, "Of course, a quiet \"no\" doesn't literally make everyone uncomfortable. Sometimes the heaviest tension lives inside your own head.",
     dict(template="title_card", eyebrow="ENGLISH CONVEY · PSYCHOLOGY", title="Why Quietly Saying *\"No\"* Makes Everyone Uncomfortable", subtitle="Three forces behind a five-second silence", image="evening-sidewalk-cafe.jpg")),
    (1, CH1, "Other times, the room really does tighten up.",
     vp("coworker-office-pause.jpg", "Sometimes the room *tightens*.", "zoom-out")),
    (1, CH1, "Three forces explain that pause. Fear in your head, silent judgment, and group pressure.",
     dict(template="three_cards", title="Three forces behind the *pause*", cards=[
         {"icon": "1", "label": "Fear in your head", "image": "rainy-window-cafe.jpg"},
         {"icon": "2", "label": "Silent judgment", "image": "theater-stage.jpg"},
         {"icon": "3", "label": "Group pressure", "image": "wm-street-crowd.jpg"}])),

    # ── Part 2 — Force 1: the discomfort inside your own head
    (2, CH2, "Let's start with the person thinking about saying \"no.\" Before anyone else reacts, you feel the discomfort first.",
     dict(template="chapter_card", prefix="FORCE", number="1", title="Fear *Inside* Your Own Head", subtitle="Before anyone reacts, you feel it first.", background=bg("wm-woman-portrait-dusk.jpg", 0.55))),
    (2, CH2, "Look first from the asker's side. In one Columbia study, students asked strangers to walk them to the gym.",
     dict(template="lower_third", tag="STUDY · 2008", name="Flynn & Lake (2008)", role="Columbia students · Journal of Personality and Social Psychology", background=bg("wm-columbia-low-library.jpg", 0.25), source=FLYNN)),
    (2, CH2, "Before starting, they guessed they would ask 7.2 people for one yes.",
     dict(template="big_number", eyebrow="THEIR GUESS", number="7.2", color="danger", caption="people they expected to ask for *one* yes", image="gym-campus-stranger.jpg", source=FLYNN + " · Study 2")),
    (2, CH2, "In reality, they needed an average of 2.3 people for one yes.",
     dict(template="big_number", eyebrow="REALITY", number="2.3", color="accent", caption="people they actually needed, on average", image="wm-gym-entrance.jpg", source=FLYNN + " · Study 2")),
    (2, CH2, "They expected to ask roughly three times as many people as needed.",
     dict(template="study_card", eyebrow="STUDY · 2008", sample="Columbia students", authors="Flynn & Lake (2008)", journal="Journal of Personality and Social Psychology",
          finding="They expected to ask roughly *three times* as many people as needed.", stats="Predicted asks: 7.2 | danger\nActual asks: 2.3 | accent",
          caveat="Study 2 · averages per participant", image="wm-columbia-college-walk.jpg", source=FLYNN)),
    (2, CH2, "Why were their guesses so far off? Askers focus on the favor.",
     vp("columbia-campus.jpg", "Askers focus on the *favor*.", "pan-right", "warm-essay")),
    (2, CH2, "They underestimate how uncomfortable it feels to refuse a face-to-face request.",
     dict(template="kinetic_text", eyebrow="WHAT ASKERS MISS", text="How uncomfortable it feels to *refuse* face-to-face", bg_image="wm-two-hands-coffee.jpg", source=FLYNN)),
    (2, CH2, "That social pressure helps explain why people sometimes agree.",
     vp("couple-dinner.jpg", "Why people sometimes say *yes*", "zoom-in", "warm-essay")),
    (2, CH2, "That was the asker's side. Now flip the camera: what happens when you turn down an invitation?",
     dict(template="split_compare", eyebrow="FLIP THE CAMERA", title="Two sides of a *no*", a_title="The person asking", a_body="Flynn & Lake (2008)\nUnderestimate how hard refusing feels",
          a_tone="muted", a_image="gym-campus-stranger.jpg", b_title="The person saying no", b_body="Givi & Kirk (2024)\nOverestimate how badly the no will land", b_tone="accent", b_image="couple-dinner-invitation.jpg")),
    (2, CH2, "That's what Givi and Kirk studied.",
     dict(template="lower_third", tag="STUDY · 2024", name="Givi & Kirk (2024)", role="\"Saying no\" · Journal of Personality and Social Psychology", background=bg("couple-dinner-invitation.jpg", 0.3), source=GIVI)),
    (2, CH2, "In a small pilot survey of 51 people, 77 percent said they had accepted an unwanted invitation.",
     dict(template="waffle_chart", eyebrow="PILOT SURVEY · 51 PEOPLE", title="Said *yes* to an invitation they didn't want", percent=77, highlight_label="77% had accepted an unwanted invitation", rest_label="the rest", takeaway="A small pilot — 77% of 51 respondents, not \"77% of people\"", source=GIVI + " (pilot)")),
    (2, CH2, "They feared what declining would cause.",
     vp("dinner-party-wine.jpg", "Afraid of what a *no* would cause", "zoom-out", "noir-doc")),
    (2, CH2, "Then in 2024, they reported five studies with over 2,000 participants.",
     dict(template="big_number", eyebrow="2024 · FIVE STUDIES", number="2000", suffix="+", color="accent", caption="participants across five studies", image="library-research-archive.jpg", source=GIVI)),
    (2, CH2, "One study even used real couples. One partner wrote a real invitation. The other was instructed to decline it. Both partners then reported their reactions.",
     dict(template="three_cards", title="The *real couples* study", cards=[
         {"icon": "1", "label": "One partner wrote a real invitation", "image": "couple-dinner-invitation.jpg"},
         {"icon": "2", "label": "The other was told to decline it", "image": "couple-dinner.jpg"},
         {"icon": "3", "label": "Both reported their reactions", "image": "journal-writing-desk.jpg"}], source=GIVI)),
    (2, CH2, "The pattern was consistent. People saying no overestimated how upset the person inviting would feel.",
     vp("couple-dinner.jpg", "We *overestimate* how upset they'll be", "pan-left", "warm-essay")),
    (2, CH2, "They also overestimated how likely they were to lose future invitations.",
     vp("phone-group-chat.jpg", "Fewer invites later? *Overestimated.*", "zoom-in", "noir-doc")),
    (2, CH2, "Why did they misread the reaction? People saying no think the focus stays on the bare \"no.\"",
     vp("wm-latte-dark.jpg", "Focus on the bare *\"no\"*?", "drift-up", "noir-doc", "cinema-impact", "center")),
    (2, CH2, "But people inviting reported thinking more about the thoughts behind the decision.",
     dict(template="split_compare", eyebrow="THE MIND GAP", title="What decliners *expect* vs what inviters *report*", a_title="You expect", a_body="They focus on the bare \"NO\"", a_tone="danger",
          a_image="phone-group-chat.jpg", b_title="Inviters report", b_body="They think about the thoughts behind your decision", b_tone="accent", b_image="warm-boundary-cafe.jpg", source=GIVI)),
    (2, CH2, "Keep their scope in mind. These were mostly everyday, low-stakes invitations. Many were scenario studies, plus one study with real couples.",
     dict(template="bullet_list", eyebrow="KEEP THE SCOPE IN MIND", title="What Givi & Kirk *tested*", items=["Mostly everyday, low-stakes invitations", "Many scenario studies + one study with real couples"], image="wm-book-stack.jpg", source=GIVI)),
    (2, CH2, "They did not track long-term relationship damage. Big life events or different cultures may also work differently.",
     dict(template="bullet_list", eyebrow="LIMITS", title="What it *didn't* test", items=[{"text": "No long-term relationship tracking", "tone": "danger"}, {"text": "Big life events or other cultures may differ", "tone": "danger"}], background=bg("wm-library-reading-room.jpg", 0.82))),
    (2, CH2, "Still, with everyday invitations, we often overestimate how negatively the other person will react.",
     dict(template="quote_card", eyebrow="TAKEAWAY · FORCE 1", quote="With everyday invitations, we often *overestimate* how negatively the other person will react.", author="English Convey", role="Our summary of Givi & Kirk (2024)", image="wm-two-coffees-choice.jpg", tone="accent")),
    (2, CH2, "So why do some rooms still freeze?",
     vp("wm-wall-clock-dark.jpg", "So why do some rooms still *freeze*?", "zoom-in", "noir-doc", "cinema-impact", "center")),
    (2, CH2, "That brings us to the second force.",
     dict(template="chapter_card", prefix="FORCE", number="2", title="Boundary vs. *Principle*", subtitle="Silent judgment", background=bg("wm-theatre-red-seats.jpg", 0.6))),

    # ── Part 3 — Force 2: personal boundary vs principled refusal
    (3, CH3, "None of these studies tested our exact café scene. Together, they help explain why two quiet refusals land so differently.",
     vp("evening-sidewalk-cafe.jpg", "Why two quiet refusals land *differently*", "pan-right", "warm-essay")),
    (3, CH3, "You pick vanilla. Your friends pick chocolate.",
     vp("wm-chocolate-vanilla-scoops.jpg", "You: *vanilla*. Them: chocolate.", "zoom-in", "vibrant-hook")),
    (3, CH3, "Nobody feels judged, because your taste doesn't question theirs.",
     dict(template="split_compare", eyebrow="A SIMPLE PUZZLE", title="Why vanilla doesn't start an *argument*", a_title="Vanilla", a_body="Your personal taste", a_tone="accent", a_image="ice-cream-parlor.jpg",
          b_title="Chocolate", b_body="No verdict on theirs", b_tone="muted", b_image="chocolate-vanilla.jpg")),
    (3, CH3, "Now compare that with our central idea. A personal boundary tells people what you won't do.",
     dict(template="kinetic_text", eyebrow="THE CORE IDEA", text="A personal boundary tells people what *you* won't do.", bg_image="wm-latte-art-cup.jpg")),
    (3, CH3, "A principled refusal can make people question what they're doing.",
     dict(template="quote_card", eyebrow="THE CORE IDEA", quote="A personal boundary tells people what *you* won't do. A principled refusal can make people question what *they're* doing.", author="English Convey", role="The thesis of this video", image="theater-stage.jpg", tone="accent")),
    (3, CH3, "Compare two real moments. At a café, you say, \"I'm skipping coffee so I sleep tonight.\" That simply explains your limit.",
     vp("wm-latte-dark-table.jpg", "\"I'm skipping coffee so I sleep *tonight*.\"", "zoom-out", "warm-essay", "editorial-essay")),
    (3, CH3, "Now imagine a group chat where coworkers mock a colleague. One person refuses to join.",
     vp("wm-hand-phone-blank.jpg", "A group chat mocks a colleague. *One* refuses.", "push-drift", "noir-doc")),
    (3, CH3, "Someone replies, \"Come on, it's just a joke.\"",
     dict(template="pull_quote", eyebrow="IN THE GROUP CHAT", quote="“Come on, it's *just a joke*.”", speaker="A coworker", role="replying to the one who refused", background=bg("phone-group-chat.jpg", 0.8))),
    (3, CH3, "Without lecturing anyone, that quiet refusal makes others question what they're doing.",
     dict(template="split_compare", eyebrow="TWO REAL MOMENTS", title="Boundary or *principle*?", a_title="Personal limit", a_body="\"I'm skipping coffee so I sleep tonight.\"", a_tone="accent", a_image="calm-coffee.jpg",
          b_title="Principled stand", b_body="Refusing to join a group chat that mocks a colleague", b_tone="danger", b_image="office-desk-boundary.jpg")),
    (3, CH3, "Sociologist Erving Goffman offers a useful lens here. Applying his 1959 theory is our interpretation, not a lab finding.",
     dict(template="lower_third", tag="A LENS · 1959", name="Erving Goffman", role="The Presentation of Self in Everyday Life · our interpretation, not a lab finding", background=bg("wm-opera-auditorium.jpg", 0.3), source=GOFF)),
    (3, CH3, "Goffman compared social life to theater.",
     vp("wm-red-theatre-curtain.jpg", "Social life as *theater*", "zoom-in", "warm-essay", "editorial-essay", "center")),
    (3, CH3, "On the front stage, before an audience, we manage how we appear.",
     vp("wm-theatre-red-seats.jpg", "Front stage: we *manage* how we appear", "pan-left", "warm-essay")),
    (3, CH3, "Away from that audience, people can relax parts of their public performance.",
     dict(template="split_compare", eyebrow="GOFFMAN'S LENS (1959)", title="Front stage, *back stage*", a_title="Front stage", a_body="Before an audience\nWe manage how we appear", a_tone="accent", a_image="theater-stage.jpg",
          b_title="Back stage", b_body="Away from the audience\nWe relax parts of the act", b_tone="muted", b_image="backstage-dressing-room.jpg", verdict="Our interpretation — not a lab finding", source=GOFF)),
    (3, CH3, "To keep a gathering smooth, people often cooperate on the surface.",
     vp("conference-glass-table.jpg", "Everyone cooperates *on the surface*", "zoom-out", "warm-essay")),
    (3, CH3, "They protect a shared \"definition of the situation,\" as Goffman put it.",
     dict(template="pull_quote", eyebrow="GOFFMAN'S TERM", quote="“The definition of the *situation*”", speaker="Erving Goffman (1959)", role="the shared script a gathering protects", background=bg("wm-opera-auditorium.jpg", 0.78))),
    (3, CH3, "When one person steps off-script, the room pauses for a beat.",
     vp("wm-stopwatch.jpg", "Off-script → the room *pauses*", "zoom-in", "noir-doc")),
    (3, CH3, "When does a brief pause turn into real resentment?",
     dict(template="hook_title", kicker="THE NEXT QUESTION", title="When does a brief pause", accent_line="turn into resentment?", background=bg("solo-voice-crowd.jpg", 0.6))),
    (3, CH3, "In 2008, Monin and his team studied people who refuse on principle. They called that person a \"moral rebel.\"",
     dict(template="lower_third", tag="\"MORAL REBELS\" · 2008", name="Monin, Sawyer & Marquez (2008)", role="4 studies · US undergraduates · JPSP 95(1)", background=bg("moral-rebel-speech.jpg", 0.25), source=MONIN)),
    (3, CH3, "In one study, students recorded a speech against their own view.",
     vp("wm-studio-microphones.jpg", "Study 1: a speech *against* their own view", "push-drift")),
    (3, CH3, "Those who went along disliked a peer who refused. Meanwhile, outside observers preferred that refuser.",
     dict(template="split_compare", eyebrow="STUDY 1 · THE SPEECH", title="Who liked the *rebel*?", a_title="Went along", a_body="Disliked the peer who refused", a_tone="danger", a_image="university-lecture-seats.jpg",
          b_title="Outside observers", b_body="Preferred that refuser", b_tone="accent", b_image="moral-rebel-speech.jpg", verdict="Study 1 · groups were not randomly assigned", source=MONIN)),
    (3, CH3, "In another study, students chose the likely burglary suspect out of three. It was a racially biased suspect-choice task.",
     dict(template="image_text", eyebrow="STUDY 2", title="Pick the likely burglar — out of *three*", text="A racially biased suspect-choice task", image="suspect-lineup-dossier.jpg", source=MONIN)),
    (3, CH3, "Information was set up to point at the only Black suspect. The rebel refused, calling it biased.",
     dict(template="punch_in", eyebrow="STUDY 2 · THE REBEL", text="He *refused*", caption="The information was set up to point at the only Black suspect — he called the task biased", tone="accent", background=bg("archive-newspaper.jpg", 0.8))),
    (3, CH3, "People who went along tended to like the refuser less. Still, the gap was smaller this time.",
     vp("university-lecture-seats.jpg", "Went along: *tended* to like him less", "pan-right", "noir-doc")),
    (3, CH3, "Outside observers rated him as more moral, yet did not significantly prefer him.",
     dict(template="two_source_compare", eyebrow="STUDY 2 · RESULTS", title="A *smaller* gap this time", left_source="WENT ALONG", left_headline="Tended to like the refuser less", left_angle="The gap was smaller than in Study 1",
          right_source="OUTSIDE OBSERVERS", right_headline="Rated him as more moral", right_angle="…yet did not significantly prefer him", source=MONIN)),
    (3, CH3, "Why did going along spark dislike? A third test pointed to an explanation.",
     vp("journal-writing-desk.jpg", "Why the *dislike*?", "zoom-in", "warm-essay", "cinema-impact", "center")),
    (3, CH3, "People who went along expected the rebel to look down on them. That expected rejection helped explain their dislike.",
     dict(template="kinetic_text", eyebrow="STUDY 3", text="They expected the rebel to *look down on them*", subtext="That expected rejection helped explain their dislike.", bg_image="wm-lone-bench-fog.jpg", source=MONIN)),
    (3, CH3, "In the original study, writing first about a personal value removed that gap in liking.",
     dict(template="image_text", eyebrow="STUDY 4", title="Writing about a personal value first *removed the gap*", image="wm-notebook-writing.jpg", source=MONIN)),
    (3, CH3, "Still, keep two limits in mind. These were morally charged tasks, not dinner plans.",
     dict(template="bullet_list", eyebrow="TWO LIMITS", title="Treat this with *care*", items=[{"text": "Morally charged tasks — not dinner plans", "tone": "danger"}], background=bg("wm-book-stack.jpg", 0.82))),
    (3, CH3, "Also, a later online replication of that last study did not repeat the result. However, it was disputed.",
     dict(template="fact_check", eyebrow="REPLICATION · STUDY 4", claim="Writing about a personal value first removed the gap in liking (2008).", verdict="mixed", verdict_label="DISPUTED",
          evidence="A later online replication did not repeat the result (Holubar, 2015). The original author disputed it (Monin, 2015).", source="Holubar (2015) OSF a4fmg · Monin (2015) OSF 3s2zd")),
    (3, CH3, "The original author argued key details changed—both the writing task and the setting. So treat that finding with caution.",
     dict(template="two_source_compare", eyebrow="WHY IT'S DISPUTED", title="Treat that finding with *caution*", left_source="ORIGINAL · 2008", left_headline="Lab experiment", left_angle="Monin, Sawyer & Marquez",
          right_source="REPLICATION · 2015", right_headline="Online survey", right_angle="Writing task and setting changed (Monin, 2015)", takeaway="So treat that finding with caution",
          source="Holubar (2015) · Monin (2015) · Bressan (2019), Front. Psychol. 10:1884")),

    # ── Part 4 — Force 3: how three people feel like "everyone"
    (4, CH4, "In Force 2, people feel judged by your refusal. In Force 3, nobody needs to judge you.",
     dict(template="chapter_card", prefix="FORCE", number="3", title="Standing *Alone*", subtitle="Nobody needs to judge you.", background=bg("wm-lone-bench-fog.jpg", 0.5))),
    (4, CH4, "Standing alone feels heavy by itself. Even without moral judgment, matching the group pulls hard on us.",
     vp("solitary-park-bench.jpg", "Standing alone feels *heavy*", "drift-up", "noir-doc")),
    (4, CH4, "Think back to Solomon Asch's classic line tests. They ran in the early 1950s and were reported in 1955.",
     dict(template="lower_third", tag="CLASSIC · 1955", name="Solomon Asch", role="Line tests, early 1950s · \"Opinions and Social Pressure\", Scientific American, 1955",
          background=bg("asch-conformity.jpg", 0.3), source="Illustration (AI-generated, not an archival photo) · " + ASCH)),
    (4, CH4, "People matched line lengths on simple cards.",
     vp("asch-line-cards.jpg", "Which line *matches*?", "zoom-in", "noir-doc")),
    (4, CH4, "Under ordinary conditions, people got less than 1 percent wrong. The task was obvious.",
     dict(template="big_number", eyebrow="ORDINARY CONDITIONS", number="1", prefix="<", suffix="%", color="text", caption="wrong answers — the task was *obvious*", image="asch-line-cards.jpg", source=ASCH)),
    (4, CH4, "Then Asch placed one real participant with actors working for him. Everyone else gave the same wrong answer.",
     vp("asch-conformity.jpg", "Everyone else: the *same wrong* answer", "pan-left", "noir-doc")),
    (4, CH4, "Suddenly, 36.8 percent of those test answers turned wrong.",
     dict(template="big_number", eyebrow="UNDER GROUP PRESSURE", number="36.8", suffix="%", color="danger", caption="of those test answers turned *wrong*", detail="with a unanimous wrong majority", background=bg("wm-street-crowd.jpg", 0.85), source=ASCH)),
    (4, CH4, "Notice what that number means. That is 36.8 percent of answers, not people.",
     dict(template="mistake_vs_correct", eyebrow="READ THE NUMBER RIGHT", title="36.8% of *answers* — not people", wrong_label="Not this", wrong_text="\"36.8% of people conformed\"", right_label="This", right_text="36.8% of the test answers were wrong", source=ASCH)),
    (4, CH4, "About one quarter of participants never went along. Roughly three quarters went along at least sometimes. (pause)",
     dict(template="percentage_ring", eyebrow="ASCH (1955) · PEOPLE", title="How many people *ever* went along?", rings=[{"label": "≈ 1/4 never went along", "percent": 25, "color": "accent"}, {"label": "≈ 3/4 went along at least sometimes", "percent": 75, "color": "danger"}], note="Approximate shares of participants, as reported by Asch", source=ASCH)),
    (4, CH4, "Watch the pattern as the group grows. With one wrong opponent, errors sat at 3.6 percent.",
     dict(template="big_number", eyebrow="ONE WRONG OPPONENT", number="3.6", suffix="%", color="text", caption="errors with *one* wrong voice", image="wm-woman-portrait-dusk.jpg", source=ASCH)),
    (4, CH4, "With two, they jumped to 13.6 percent. With three, they hit 31.8 percent.",
     dict(template="stat_bars", eyebrow="ASCH (1955)", title="Errors by size of the wrong *majority*", items="1 opponent: 3.6\n2 opponents: 13.6\n3 opponents: 31.8", highlight="3 opponents", max=40, suffix="%", decimals=1, unit="share of answers that were wrong", source=ASCH)),
    (4, CH4, "After three voices, bigger majorities added very little.",
     dict(template="kinetic_text", eyebrow="THE PLATEAU", text="After three voices, bigger majorities added *very little*.", bg_image="wm-night-walkers.jpg", source=ASCH)),
    (4, CH4, "Of course, matching lines in a lab isn't real life. Still, look back at our four friends.",
     vp("cafe-friends.jpg", "Back to the *four friends*", "zoom-out", "warm-essay")),
    (4, CH4, "Three agree, and you are the fourth. Through this lens, just three people can start to feel like everyone.",
     dict(template="big_number", eyebrow="THREE AGREE · YOU'RE THE FOURTH", number="3", color="accent", caption="people can start to feel like *everyone*", detail="Through this lens — our interpretation of Asch's pattern", image="dinner-party-wine.jpg")),
    (4, CH4, "Yet Asch found one hopeful twist. With one truthful partner, people answered wrongly only one fourth as often.",
     dict(template="punch_in", eyebrow="THE ALLY EFFECT", text="*ONE* TRUTHFUL PARTNER", caption="Wrong answers only one fourth as often (Asch, 1955)", tone="accent", background=bg("truthful-ally.jpg", 0.7), source=ASCH)),
    (4, CH4, "In our view, that holds a quiet lesson. Even one person breaking a unanimous majority can make it easier to disagree.",
     dict(template="quote_card", eyebrow="IN OUR VIEW", quote="Even one person breaking a unanimous majority can make it *easier to disagree*.", author="English Convey", role="Our interpretation of Asch (1955)", image="truthful-ally.jpg", tone="accent")),
    (4, CH4, "Before we wrap up, let's check ourselves honestly. Not every silence comes from strength.",
     vp("subway-evening-window.jpg", "Not every silence is *strength*", "pan-left", "noir-doc")),
    (4, CH4, "Sometimes we stay quiet out of fear, bending to three loud voices. Other times, a sharp refusal tries to make people feel small.",
     dict(template="split_compare", eyebrow="CHECK YOURSELF", title="Two ways it goes *wrong*", a_title="Silence from fear", a_body="Bending to three loud voices", a_tone="danger", a_image="solo-voice-crowd.jpg",
          b_title="A sharp refusal", b_body="Trying to make people feel small", b_tone="danger", b_image="coworker-office-pause.jpg")),
    (4, CH4, "The real skill is telling fear apart from a limit or a principle.",
     dict(template="three_cards", title="Tell them *apart*", cards=[
         {"icon": "🙈", "label": "Fear", "text": "Hiding · going along", "image": "wm-lone-bench-fog.jpg"},
         {"icon": "🧭", "label": "A limit", "text": "A clear personal boundary", "image": "wm-teacup.jpg"},
         {"icon": "⚖️", "label": "A principle", "text": "Acting on values", "image": "wm-opera-auditorium.jpg"}])),

    # ── Part 5 — Saying "no" calmly
    (5, CH5, "How do you say \"no\" calmly, without turning coffee into a debate?",
     dict(template="chapter_card", prefix="PART", number="5", title="Saying *\"No\"* Calmly", subtitle="Without turning coffee into a debate", background=bg("wm-latte-art-cup.jpg", 0.55))),
    (5, CH5, "Here are three practical ideas inspired by the research. These habits were not tested in the studies—just simple tools to try.",
     dict(template="bullet_list", eyebrow="NOT TESTED IN THE STUDIES", title="Three ideas to *try*", items=["Pair a limit with a warm phrase", "State your limit, not their flaw", "Let the pause settle calmly"], image="wm-tea-pot-table.jpg")),
    (5, CH5, "First, pair an everyday boundary with a short, warm phrase. Remember Givi and Kirk didn't test what exact words you say.",
     dict(template="kinetic_text", eyebrow="IDEA 1 · UNTESTED", text="Pair a limit with a *warm phrase*", subtext="Givi & Kirk didn't test what exact words you say.", bg_image="warm-boundary-cafe.jpg")),
    (5, CH5, "Still, a warm line keeps the tone friendly. Try, \"I'm good, thanks—you all go ahead.\" Or, \"I'm sitting this one out tonight.\"",
     dict(template="kinetic_text", eyebrow="WARM LINES TO TRY", text="*\"I'm good, thanks — you all go ahead.\"*", subtext="Or: \"I'm sitting this one out tonight.\"", bg_image="wm-two-hands-coffee.jpg")),
    (5, CH5, "Second, state your limit, not their flaw. Say, \"I'm taking a break from posting,\" not \"I don't waste time online.\"",
     dict(template="mistake_vs_correct", eyebrow="IDEA 2 · UNTESTED", title="State your *limit*, not their flaw", wrong_label="Their flaw", wrong_text="\"I don't waste time online.\"", right_label="Your limit", right_text="\"I'm taking a break from posting.\"")),
    (5, CH5, "Keep vanilla as vanilla—unless a real moral principle is at stake.",
     vp("ice-cream-parlor.jpg", "Keep vanilla as *vanilla*", "zoom-in", "warm-essay")),
    (5, CH5, "Also remember stakes and culture. Saying \"no\" to a boss differs from friends, and directness varies across cultures.",
     dict(template="image_text", eyebrow="CONTEXT MATTERS", title="Stakes and *culture*", text="A boss is not your friends · directness varies across cultures", image="world-map-dark.jpg")),
    (5, CH5, "Third, let the quiet seconds pass without rushing to fill them.",
     vp("tea-ritual.jpg", "Let the quiet seconds *pass*", "drift-up", "warm-essay")),
    (5, CH5, "Through Goffman's lens, that brief pause just means the script shifted. Keep your voice calm and steady, and let the room reset.",
     dict(template="kinetic_text", eyebrow="IDEA 3 · UNTESTED", text="The pause just means *the script shifted*", subtext="Calm, steady voice — let the room reset.", bg_image="wm-red-theatre-curtain.jpg")),
    (5, CH5, "You don't have to make everyone agree with your choice. You just make your limit clear without disrespecting theirs.",
     dict(template="quote_card", eyebrow="THE GOAL", quote="Make your limit *clear* — without disrespecting theirs.", author="English Convey", role="You don't have to make everyone agree", image="wm-teacup.jpg", tone="accent")),
    (5, CH5, "Picture that café table one last time. You smile and say, \"I'm good, thanks—no coffee after noon.\"",
     dict(template="kinetic_text", eyebrow="BACK AT THE TABLE", text="*\"I'm good, thanks — no coffee after noon.\"*", bg_image="coffee-counter-pour.jpg")),
    (5, CH5, "Five quiet seconds pass. Someone laughs, the talk moves on, and maybe one friend orders tea too.",
     vp("wm-tea-pot-table.jpg", "…and maybe one friend orders *tea* too.", "zoom-out", "warm-essay")),
    (5, CH5, "Human groups pressure us through agreement. Next time, we test a different pressure: AI confidence.",
     vp("ai-glass-reflection.jpg", "Next: *AI confidence*", "push-drift", "noir-doc", "cinema-impact", "center")),
    (5, CH5, "AI doesn't feel social awkwardness. Yet its smooth confidence can still make us agree too easily.",
     vp("wm-phone-bokeh.jpg", "Smooth confidence → we *agree too easily*", "zoom-in", "noir-doc")),
    (5, CH5, "So how do you stay independent when the voice isn't human?",
     dict(template="title_card", eyebrow="NEXT ON ENGLISH CONVEY", title="AI Confidence vs. *Independent Thinking*", subtitle="How do you stay independent when the voice isn't human?", image="ai-glass-reflection.jpg")),
    (5, CH5, "Tell me in the comments below. When did you last say \"yes\" just to avoid five awkward seconds?",
     dict(template="podcast_question", badge="COMMENT BELOW", author="English Convey", title="When did you last say *\"yes\"* just to avoid five awkward seconds?", image="cafe-friends.jpg")),
]

# ------------------------------------------------------------------ v3: cinematic edit (2026-12-07)
# The deck is played as ONE continuous edit (edit_style: cinematic — khordegir stage/cine.js): camera on every
# beat, cross-transitions through the outgoing frame, words landing on the narration. These overrides apply the
# creative-director critique (ChatGPT, 7.1/10 → plan for 9.0) WITHOUT touching a word of the narration:
#  * beats 1–5 are one continuous scene inside one photo (pull back from the table → the phone → track across
#    the three → whip to the fourth friend → slow push on her face); 93–94 return to the same table;
#  * 13–15 one animated comparison (7.2 collapses into 2.3 → ≈3×); 21 the 51-person pilot caveat pinned as large
#    as the 77%; 62–63 original-vs-replication as two documents; 67–74 the Asch test as a demonstration;
#  * 25/40–42/86 real messaging interfaces; 22/45/47/48 new environments (workplace, social event, family) in
#    place of repeated dinner/theatre photos; 77 a callback to the four friends.
CAFE = "cafe-friends.jpg"


def shot(x0, y0, z0, x1, y1, z1, **kw):
    return dict(shot=dict({"from": {"x": x0, "y": y0, "z": z0}, "to": {"x": x1, "y": y1, "z": z1}}, **kw))


FLYNN2 = FLYNN + " · Study 2"
ASCH_SRC = "Asch (1955), Scientific American 193(5), 31–35"
BARS = [{"label": "1 opponent", "value": 3.6, "opponents": 1, "word": "3.6"},
        {"label": "2 opponents", "value": 13.6, "opponents": 2, "word": "13.6"},
        {"label": "3 opponents", "value": 31.8, "opponents": 3, "word": "31.8", "highlight": True}]
CHAT40 = ["Alex: did you see Dan's slides today 😂", "Jordan: 💀💀 the font", "Sam: someone screenshot it",
          {"from": "me", "text": "I'm going to sit this one out.", "at": "refuses"}]

CINE = {
    1: dict(vp(CAFE, "Four friends. *One* table.", "static", "warm-essay", pos="upper-side"), **shot(47, 82, 2.1, 50, 50, 1.0)),
    2: dict(vp(CAFE, "Phone up. *Recording.*", "static", "pure-cinema"), continues=True,
            **shot(27, 50, 1.55, 28, 47, 1.85, badge={"screen": True, "text": "REC ● 00:03"})),
    3: dict(vp(CAFE, "Three lean *in*…", "static", "pure-cinema"), continues=True, **shot(22, 45, 1.5, 47, 42, 1.5)),
    4: dict(vp(CAFE, "\"I'm good, *thanks.*\"", "static", "warm-essay"), cine_transition="match",
            **shot(47, 42, 1.5, 80, 40, 1.7, ease="whip")),
    5: dict(vp(CAFE, "No explanation. No apology. *No anger.*", "static", "noir-doc"), cine_transition="cut",
            **shot(80, 40, 1.7, 80, 37, 1.95)),
    6: dict(cine_camera="lock"),
    13: dict(template="number_morph", phase="guess", from_value="7.2", to_value="2.3", from_label="THEIR GUESS", to_label="REALITY",
             caption="people they expected to ask for *one* yes", to_caption="people they actually needed, on average", source=FLYNN2),
    14: dict(template="number_morph", phase="reality", from_value="7.2", to_value="2.3", from_label="THEIR GUESS", to_label="REALITY",
             caption="people they expected to ask for *one* yes", to_caption="people they actually needed, on average", source=FLYNN2, continues=True),
    15: dict(template="number_morph", phase="compare", from_value="7.2", to_value="2.3", from_label="THEIR GUESS", to_label="REALITY",
             caption="people they expected to ask for *one* yes", to_caption="people they actually needed, on average",
             ratio="≈3×", ratio_label="roughly *three times* as many asks as needed", compare_word="three", source=FLYNN2, continues=True),
    21: dict(template="evidence_doc", paper_label="Journal of Personality and Social Psychology · 2024", paper_title="Saying no",
             paper_authors="Givi & Kirk (2024) · pilot survey", sentence="Said *yes* to an invitation they didn't want",
             eyebrow="PILOT SURVEY", stat="77%", stat_word="77", label="had accepted an unwanted invitation",
             caveat_value="51", caveat_word="51", caveat="people in a small *pilot* — not \"77% of everyone\"", source=GIVI + " (pilot)"),
    22: vp("office-meeting-no.jpg", "Afraid of what a *no* would cause", "zoom-in", "noir-doc"),
    25: dict(template="group_chat", title="Priya", members="online", tag="ILLUSTRATION", side="left",
             messages=["Priya: Dinner at ours Friday? 🍝", {"from": "me", "text": "Ah, I can't this time — thank you though!", "at": "saying"},
                       {"from": "Priya", "text": "No worries at all! Next time 😊", "at": "inviting", "react": "❤️"}],
             caption="We *overestimate* how upset they'll be", caption_at="overestimated"),
    40: dict(template="group_chat", title="Design Team", members="Alex, Jordan, Sam, Riley, you", tag="ILLUSTRATION",
             messages=CHAT40, caption="*One* refuses.", caption_at="refuses"),
    41: dict(template="group_chat", title="Design Team", members="Alex, Jordan, Sam, Riley, you", tag="ILLUSTRATION", prior=4, continues=True,
             messages=CHAT40 + [{"from": "Jordan", "text": "Come on, it's just a joke. 🙄", "at": "come", "typing": 0.6}],
             caption="\"It's *just a joke*.\"", caption_at="joke"),
    42: dict(template="group_chat", title="Design Team", members="Alex, Jordan, Sam, Riley, you", tag="ILLUSTRATION", prior=5, continues=True,
             messages=CHAT40 + ["Jordan: Come on, it's just a joke. 🙄", {"from": "Sam", "text": "…yeah ok. let's drop it", "at": "question", "typing": 1.4}],
             silence="· · ·   NO ONE TYPES   · · ·", silence_at=0.4,
             caption="No lecture. Others start to *question* what they're doing.", caption_at="without"),
    45: vp("networking-smile.jpg", "Front stage: we *manage* how we appear", "pan-left", "warm-essay"),
    46: dict(template="split_compare", eyebrow="GOFFMAN'S LENS (1959)", title="Front stage, *back stage*", a_title="Front stage",
             a_body="Before an audience\nWe manage how we appear", a_tone="accent", a_image="conference-glass-table.jpg",
             b_title="Back stage", b_body="Away from the audience\nWe relax parts of the act", b_tone="muted", b_image="backstage-dressing-room.jpg",
             verdict="Our interpretation — not a lab finding", source=GOFF),
    47: vp("restaurant-bill-table.jpg", "Everyone cooperates *on the surface*", "zoom-out", "warm-essay"),
    48: dict(template="pull_quote", eyebrow="GOFFMAN'S TERM", quote="“The definition of the *situation*”", speaker="Erving Goffman (1959)",
             role="the shared script a gathering protects", background=bg("family-dinner-pause.jpg", 0.74)),
    62: dict(template="evidence_split", phase="verdict", title="Did the value-writing result *replicate*?",
             left_kicker="ORIGINAL · 2008", left_headline="Study 4 · lab experiment", left_authors="Monin, Sawyer & Marquez",
             left_finding="Writing about a personal value first *removed the gap* in liking", left_stamp="EFFECT FOUND", left_stamp_word="last",
             right_kicker="REPLICATION · 2015", right_headline="Online replication", right_authors="Holubar (2015)",
             right_finding="Did *not* repeat the result", right_stamp="NOT REPEATED", right_word="later", right_stamp_word="not",
             caution="…and that replication was itself *disputed* (Monin, 2015)", caution_word="disputed",
             source="Holubar (2015) OSF a4fmg · Monin (2015) OSF 3s2zd"),
    63: dict(template="evidence_split", phase="why", title="Why it's *disputed*", continues=True,
             left_kicker="ORIGINAL · 2008", left_headline="Study 4 · lab experiment", left_authors="Monin, Sawyer & Marquez",
             left_finding="Writing about a personal value first *removed the gap* in liking", left_stamp="EFFECT FOUND",
             right_kicker="REPLICATION · 2015", right_headline="Online survey", right_authors="Holubar (2015)",
             right_finding="Did *not* repeat the result", right_stamp="NOT REPEATED",
             differences=["The writing task changed|task", "The setting changed: lab → online|setting"],
             caution="So treat that finding with *caution*", caution_word="caution",
             source="Holubar (2015) · Monin (2015) · Bressan (2019), Front. Psychol. 10:1884"),
    67: dict(template="asch_lines", mode="test", eyebrow="TRY IT YOURSELF", question="Which line matches *X*?", question_word="matched", reveal_at=2.6, source=ASCH_SRC),
    68: dict(template="asch_lines", mode="baseline", eyebrow="ORDINARY CONDITIONS", value=1, prefix="<", suffix="%", value_word="1",
             label="wrong answers when judging alone — the task was *obvious*", source=ASCH_SRC, continues=True),
    69: dict(template="asch_lines", mode="group", eyebrow="THE SETUP", title="Everyone else gives the *same wrong* answer", people=7, real_index=5,
             answer="A", answers_word="everyone", step=0.28, caption="Gold = the one real participant · the others are actors working for Asch", source=ASCH_SRC),
    70: dict(template="asch_lines", mode="answers", eyebrow="UNDER GROUP PRESSURE", value=36.8, value_word="36.8",
             label="of those test *answers* turned wrong", source=ASCH_SRC),
    71: dict(template="asch_lines", mode="answers", eyebrow="READ THE NUMBER RIGHT", value=36.8, filled=True, continues=True,
             label="of the test *answers* were wrong", not_label="— not 36.8% of *people*", not_word="people", source=ASCH_SRC),
    72: dict(template="asch_lines", mode="people", eyebrow="ASCH (1955) · PEOPLE", title="How many people *ever* went along?", figures=8,
             groups=[{"share": 0.25, "value": "≈ 1/4", "label": "never went along", "color": "accent", "word": "quarter"},
                     {"share": 0.75, "value": "≈ 3/4", "label": "went along at least sometimes", "color": "danger", "word": "three"}],
             source="Asch (1955) · approximate shares of participants"),
    73: dict(template="asch_lines", mode="bars", eyebrow="ASCH (1955) · THE GROUP GROWS", title="Errors by size of the wrong *majority*", bars=BARS, limit=1, source=ASCH_SRC),
    74: dict(template="asch_lines", mode="bars", eyebrow="ASCH (1955) · THE GROUP GROWS", title="Errors by size of the wrong *majority*", bars=BARS, show=1,
             source=ASCH_SRC, continues=True),
    75: dict(cine_letterbox=True),
    86: dict(template="group_chat", title="Friday crew 🍻", members="Maya, Leo, Sam, you", tag="TRY IT",
             messages=["Maya: drinks after work? 🍻", "Leo: obviously", {"from": "me", "text": "I'm good, thanks — you all go ahead!", "at": "try"},
                       {"from": "Maya", "text": "have a great night! ❤️", "at": "or"}],
             caption="Or: \"I'm sitting this one out *tonight*.\"", caption_at="sitting"),
    31: dict(template="kinetic_text", eyebrow="TAKEAWAY · FORCE 1", text="With everyday invitations, we often *overestimate* how negatively the other person will react.",
             subtext="Our summary of Givi & Kirk (2024)", bg_image="wm-two-coffees-choice.jpg"),
    38: dict(template="kinetic_text", eyebrow="THE CORE IDEA", text="A principled refusal can make people question what *they're* doing.",
             subtext="A personal boundary only says what you won't do.", bg_image="office-desk-boundary.jpg"),
    77: dict(image=CAFE, cine_transition="match"),
    79: dict(template="kinetic_text", eyebrow="IN OUR VIEW", text="Even one person breaking a unanimous majority can make it *easier to disagree*.",
             subtext="Our interpretation of Asch (1955)", bg_image="truthful-ally.jpg"),
    87: dict(template="group_chat", title="Sam", members="online", tag="IDEA 2 · UNTESTED", side="left",
             messages=["Sam: you haven't posted in weeks 👀",
                       {"from": "me", "text": "I don't waste time online.", "at": "waste", "strike": True, "verdict": "✗ THEIR FLAW"},
                       {"from": "me", "text": "I'm taking a break from posting.", "at": "taking", "verdict": "✓ YOUR LIMIT"}],
             caption="State your *limit*, not their flaw", caption_at="state"),
    92: dict(template="kinetic_text", eyebrow="THE GOAL", text="Make your limit *clear* — without disrespecting theirs.",
             subtext="You don't have to make everyone agree with your choice.", bg_image="warm-boundary-cafe.jpg", cine_letterbox=True),
    96: dict(template="kinetic_text", eyebrow="NEXT TIME", text="Smooth confidence → we *agree too easily*",
             subtext="AI doesn't feel social awkwardness.", bg_image="wm-phone-bokeh.jpg"),
    98: dict(template="kinetic_text", eyebrow="COMMENT BELOW", text="When did you last say *\"yes\"* just to avoid five awkward seconds?",
             subtext="Tell me in the comments.", bg_image=CAFE),
    88: vp("ice-cream-parlor.jpg", "Keep *vanilla* as vanilla — a taste, not a verdict", "zoom-in", "warm-essay"),
    93: dict(vp(CAFE, "\"I'm good, thanks — *no coffee after noon.*\"", "static", "warm-essay"), cine_transition="leak",
             **shot(80, 40, 1.7, 79, 39, 1.85)),
    94: dict(vp(CAFE, "…and maybe one friend orders *tea* too.", "static", "warm-essay"), continues=True,
             **shot(79, 39, 1.85, 50, 52, 1.0)),
    95: dict(cine_transition="dim"),
}


# ------------------------------------------------------------------ v4 (2026-12-08): retention edit
# * montage: every card / split / bullet layout becomes a full-bleed sequence cut on the narration word
# * cine_slam: pattern interrupt every ~20–40 s — a SPOKEN word slams full-frame (zoom punch + hit)
# * cine_tease: the narration's own question / twist pinned as a YouTube-style tag
# * chapter scrubber on chapter cards, Asch "pause & guess" countdown, left-aligned kinetic type
def mt(panels, eyebrow=None, source=None, **kw):
    d = dict(template="montage", panels=[dict(zip(("photo", "text", "at", "kicker"), p)) if isinstance(p, tuple) else p for p in panels], **kw)
    for k in list(d["panels"]):
        for kk in [x for x, v in k.items() if v is None]:
            k.pop(kk)
    if eyebrow:
        d["eyebrow"] = eyebrow
    if source:
        d["source"] = source
    return d


V4 = {
    5: dict(text="Just that calm *refusal.*", cine_slam=[dict(word="explanation", text="No explanation.", size=150, color="white", hold=0.55),
                                                        dict(word="apology", text="No apology.", size=150, color="white", hold=0.55),
                                                        dict(word="anger", text="No anger.", size=190, hold=0.75)]),
    3: dict(cine_slam=[dict(word="three", text="Three", size=200, hold=0.6)]),
    9: dict(cine_slam=[dict(word="tighten", text="tighten", hold=0.8)]),
    10: mt([("rainy-window-cafe.jpg", "Fear in your *head*", None, "Force 1"),
            ("theater-stage.jpg", "Silent *judgment*", "silent", "Force 2"),
            ("wm-street-crowd.jpg", "Group *pressure*", "group", "Force 3")], eyebrow="Three forces"),
    16: dict(cine_tease="Why were their guesses so far off?"),
    17: dict(align="start", cine_slam=[dict(word="refuse", text="refuse", hold=0.8)]),
    19: mt([("gym-campus-stranger.jpg", "The asker *underestimates* how hard refusing feels", None, "The asker's side"),
            ("couple-dinner-invitation.jpg", "Now flip the camera: *you* turn down an invitation", "flip", "Flip the camera")],
           source="Flynn & Lake (2008) · Givi & Kirk (2024)"),
    24: mt([("couple-dinner-invitation.jpg", "One partner wrote a *real* invitation", "partner", "Real couples"),
            ("couple-dinner.jpg", "The other was told to *decline* it", "other", "Real couples"),
            ("journal-writing-desk.jpg", "Both reported their *reactions*", "both", "Real couples")],
           source="Givi & Kirk (2024), JPSP 126(6), 1103–1115"),
    26: dict(cine_slam=[dict(word="overestimated", text="Overestimated", size=170, hold=0.8)]),
    27: dict(cine_tease="Why did they misread the reaction?"),
    # 28–31: one continuous visual model instead of four explanatory cards
    28: mt([dict(photo="phone-group-chat.jpg", kind="echo", kicker="What you imagine", text="You expect them to dwell on the bare *\"no\"*",
                 echoes=["\"wow, ok then\"", "\"they don't like us\"", "\"never inviting again\"", "\"so rude\""],
                 reply="\"No worries — next time!\"", collapse_at="thoughts"),
            ], source="Givi & Kirk (2024), JPSP 126(6), 1103–1115", cine_transition="zoom"),
    29: mt([("wm-book-stack.jpg", "Mostly everyday, *low-stakes* invitations", "everyday", "Keep the scope in mind"),
            ("wm-notebook-writing.jpg", "Many *scenario* studies…", "scenario", "Keep the scope in mind"),
            ("couple-dinner.jpg", "…plus one study with *real couples*", "couples", "Keep the scope in mind")],
           source="Givi & Kirk (2024), JPSP 126(6), 1103–1115", continues=True, cine_transition="whip"),
    30: mt([("wm-library-reading-room.jpg", "No long-term *relationship* tracking", None, "What it didn't test"),
            ("world-map-dark.jpg", "Big life events or other *cultures* may differ", "big", "What it didn't test")], cine_transition="whip"),
    31: dict(align="start"),
    36: mt([("ice-cream-parlor.jpg", "*Vanilla* — your personal taste", None, "A simple puzzle"),
            ("chocolate-vanilla.jpg", "No verdict on *theirs*", "taste", "A simple puzzle")]),
    37: dict(align="start"),
    38: dict(align="start", cine_slam=[dict(word="question", text="question", hold=0.75)]),
    92: dict(align="start"),
    54: mt([("suspect-lineup-dossier.jpg", "Pick the likely burglar — out of *three*", None, "Study 2"),
            ("archive-newspaper.jpg", "A racially *biased* suspect-choice task", "racially", "Study 2")],
           source="Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93"),
    60: mt([("wm-notebook-writing.jpg", "Writing about a personal value first *removed the gap*", None, "Study 4")],
           source="Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93"),
    89: mt([("coworker-office-pause.jpg", "A *boss* is not your friends", "boss", "Context matters"),
            ("world-map-dark.jpg", "Directness varies across *cultures*", "directness", "Context matters")], eyebrow="Context matters"),
    44: dict(cine_slam=[dict(word="theater", text="theater", hold=0.8)]),
    46: mt([("conference-glass-table.jpg", "Front stage: we *manage* how we appear", None, "Goffman's lens (1959)"),
            ("backstage-dressing-room.jpg", "Back stage: we *relax* parts of the act", "relax", "Our interpretation — not a lab finding")],
           source="Goffman (1959), The Presentation of Self in Everyday Life"),
    49: dict(cine_slam=[dict(word="off-script", text="off-script", size=200, hold=0.8)]),
    53: mt([("university-lecture-seats.jpg", "Went along: *disliked* the peer who refused", None, "Study 1 · the speech"),
            ("moral-rebel-speech.jpg", "Outside observers: *preferred* that refuser", "outside", "Groups not randomly assigned")],
           source="Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93"),
    57: mt([("university-lecture-seats.jpg", "Went along: liked him less — a *smaller* gap", None, "Study 2 · results"),
            ("moral-rebel-speech.jpg", "Observers: *more moral*, yet not significantly preferred", "moral", "Study 2 · results")],
           source="Monin, Sawyer & Marquez (2008), JPSP 95(1), 76–93"),
    58: dict(cine_tease="Why did going along spark dislike?"),
    59: dict(align="start"),
    61: mt([("suspect-lineup-dossier.jpg", "Morally charged tasks — *not* dinner plans", "morally", "Two limits")]),
    62: dict(cine_tease="However, it was disputed."),
    67: dict(guess_hold=3, guess_prompt="Pause & guess — *A, B or C?*", guess_cta="Comment your answer below", reel_duration=6.6),
    75: dict(align="start"),
    78: dict(cine_tease="Yet Asch found one hopeful twist."),
    79: dict(align="start"),
    80: dict(cine_slam=[dict(word="strength", text="strength", hold=0.8)]),
    81: mt([("solo-voice-crowd.jpg", "Silence from *fear* — bending to three loud voices", None, "Check yourself"),
            ("coworker-office-pause.jpg", "A *sharp* refusal — trying to make people feel small", "sharp", "Check yourself")]),
    82: mt([("wm-lone-bench-fog.jpg", "*Fear* — hiding, going along", "fear", "Tell them apart"),
            ("wm-teacup.jpg", "A *limit* — a clear personal boundary", "limit", "Tell them apart"),
            ("wm-opera-auditorium.jpg", "A *principle* — acting on values", "principle", "Tell them apart")]),
    84: mt([("warm-boundary-cafe.jpg", "Pair a limit with a *warm* phrase", "three", "Idea 1 · untested"),
            ("office-desk-boundary.jpg", "State your *limit*, not their flaw", "inspired", "Idea 2 · untested"),
            ("wm-tea-pot-table.jpg", "Let the pause settle *calmly*", "tested", "Idea 3 · untested")], eyebrow="Not tested in the studies"),
    85: dict(align="start"),
    88: dict(cine_slam=[dict(word="vanilla", text="vanilla", hold=0.8)]),
    91: dict(align="start"),
    96: dict(align="start"),
    98: dict(align="start"),
}
for _k in (11, 33, 64, 83):
    V4[_k] = dict(chapter_total=5)
for _k, _v in V4.items():
    if "template" in _v:
        CINE[_k] = _v
    elif _k in CINE:
        CINE[_k] = dict(CINE[_k], **_v)
    else:
        CINE[_k] = _v


# Sound design on the narration clock (listed in sound_cues.txt; the engine adds the transition cues itself).
SFX = {
    1: [{"type": "ambience-cafe", "t": 0, "label": "café murmur bed — one continuous room under beats 1–5"},
        {"type": "glass-clink", "word": "table", "label": "glass clink as the table is revealed"}],
    2: [{"type": "phone-tap", "word": "lifts", "label": "phone camera tap + record beep"}],
    4: [{"type": "ambience-duck", "word": "good", "label": "café bed ducks as she speaks"}],
    5: [{"type": "low-tone", "word": "no", "label": "low tonal shift under the refusal"},
        {"type": "near-silence", "word": "anger", "label": "near silence on 'No anger'"}],
    6: [{"type": "ambience-return", "t": 0.6, "label": "café bed creeps back, thinner"}],
    93: [{"type": "ambience-cafe", "t": 0, "label": "the opening café bed returns (callback)"}],
    94: [{"type": "laugh-soft", "word": "laughs", "label": "a soft laugh at the table"}],
    95: [{"type": "ambience-fade", "t": 0, "label": "café bed fades with the light"}],
    98: [{"type": "ambience-cafe", "t": 0, "label": "low café bed under the CTA"}],
}


def apply_cine(i, fields):
    o = CINE.get(i)
    if i in SFX:
        o = dict(o or {}, sfx=SFX[i]) if not (o and "template" in o) else dict(o, sfx=SFX[i])
    if not o:
        return fields
    if "template" in o:
        return dict(o)
    d = dict(fields)
    d.update(o)
    return d


# ------------------------------------------------------------------ script alignment


def script_flow(path):
    """The spoken script as one normalised string (cues removed, [PAUSE] -> (pause))."""
    txt = path.read_text(encoding="utf-8").split("## Sources")[0]
    parts = []
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith(("[B-ROLL", "<!--", ">", "# ", "## ", "[SLIDE")):
            continue
        parts.append("(pause)" if s.startswith("[PAUSE") else s)
    return norm(" ".join(parts))


def norm(s):
    return re.sub(r"\s+", " ", s.replace("*", "")).strip()


def check_alignment(beats, path):
    flow = script_flow(path)
    joined = norm(" ".join(b[2] for b in beats))
    if joined != flow:
        i = next((k for k, (a, b) in enumerate(zip(joined, flow)) if a != b), min(len(joined), len(flow)))
        raise SystemExit(f"ALIGNMENT ERROR at char {i}:\n  beats : …{joined[max(0, i - 80):i + 80]}\n  script: …{flow[max(0, i - 80):i + 80]}")
    return len(flow.split())


def duration_for(say):
    """Clip length from narration at ~140 wpm (+ a breath), clamped to the 4–12 s beat window."""
    words = len(say.replace("(pause)", "").split())
    extra = 2.0 if "(pause)" in say else 0.0
    return round(min(12.0, max(4.0, words / 2.35 + 1.2 + extra)), 1)


def build():
    n_words = check_alignment(BEATS, SCRIPT)
    slides = []
    for i, (act, chapter, say, fields) in enumerate(BEATS, start=1):
        d = apply_cine(i, fields)
        d["say"] = norm(say)
        d["act"] = act
        d["chapter_title"] = chapter
        d.setdefault("duration", duration_for(say))
        slides.append(d)
    doc = {
        "title": 'Why Quietly Saying "No" Makes Everyone Uncomfortable',
        "theme": "english-convey",
        "presenter": "hidden",
        "format": "16:9",
        "edit_style": "cinematic",
        "transition": "soft-fade",
        "film_grain": True,
        "chapter_bar": False,
        "hide_captions": True,
        "podcast": {"show": "English Convey", "host": "Dariush Khosrowan"},
        "copy": ["mp4", "png", "prompter"],
        "sources": [
            "Asch, S. E. (1955). Opinions and social pressure. Scientific American, 193(5), 31–35. https://doi.org/10.1038/scientificamerican1155-31",
            "Bressan, P. (2019). Confounds in \"failed\" replications. Frontiers in Psychology, 10, 1884. https://doi.org/10.3389/fpsyg.2019.01884",
            "Flynn, F. J., & Lake, V. K. B. (2008). If you need help, just ask. JPSP, 95(1), 128–143. https://doi.org/10.1037/0022-3514.95.1.128",
            "Givi, J., & Kirk, C. P. (2024). Saying no. JPSP, 126(6), 1103–1115. https://doi.org/10.1037/pspi0000443",
            "Goffman, E. (1959). The Presentation of Self in Everyday Life. Doubleday Anchor Books.",
            "Holubar, T. (2015). Replication of Monin, Sawyer & Marquez (2008) Study 4. OSF. https://osf.io/a4fmg",
            "Monin, B. (2015). Concerns about the 2012 replication attempt. OSF. https://osf.io/3s2zd",
            "Monin, B., Sawyer, P. J., & Marquez, M. J. (2008). The rejection of moral rebels. JPSP, 95(1), 76–93. https://doi.org/10.1037/0022-3514.95.1.76",
        ],
        "slides": slides,
    }
    hdr = ("# English Convey · Video #1 — GENERATED by make_yaml.py from ../script-final.md (edit make_yaml.py, then re-run).\n"
           f"# {len(slides)} beats · {n_words} spoken words · presenter: hidden (no camera box; voice still recorded).\n"
           "# Review: python3 -m khordegir lint . && python3 -m khordegir stills .   Build: python3 -m khordegir build .\n"
           "# Edit style: cinematic (continuous edit). Preview the edit: python3 -m khordegir reel . --from 1 --to 11\n")
    (HERE / "video.yaml").write_text(hdr + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=130), encoding="utf-8")
    total = sum(s["duration"] for s in slides)
    photos = sorted({v for s in slides for k, v in _image_fields(s)})
    print(f"{len(slides)} slides · {n_words} words · ~{total / 60:.1f} min of clips · {total / len(slides):.1f} s/beat avg · {len(photos)} distinct images")
    return slides


def _image_fields(s):
    for k, v in s.items():
        if k in ("photo", "image", "bg_image", "a_image", "b_image") and isinstance(v, str):
            yield k, v
        elif k == "background" and isinstance(v, dict) and v.get("image"):
            yield k, v["image"]
        elif k == "cards":
            for c in v:
                if c.get("image"):
                    yield "card", c["image"]


if __name__ == "__main__":
    build()
