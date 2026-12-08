#!/usr/bin/env python3
"""
Checks for snoozey-repurpose/clips.py (the clip finder) and reveal.py.

    python3 tests/test_clips.py

No brand, no network, no transcriber needed: sources and transcripts are
built in memory.
"""

import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "..", "skills")


def load(folder, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SKILLS, folder, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


clips = load("snoozey-repurpose", "clips")
failures = []


def check(name, ok):
    print(("ok    " if ok else "FAIL  ") + name)
    if not ok:
        failures.append(name)


# ---------- clips.py ----------


def fake_words(script):
    """[(start, text)] lines into whisper-like words at 3 words a second."""
    words = []
    for start, line in script:
        t = start
        for tok in line.split():
            words.append({"w": tok, "raw": " " + tok, "s": t, "e": t + 0.3})
            t += 0.33
    return words


filler = "We talked about the timeline for the project and the next steps for the team."
script = []
t = 0.0
for _ in range(12):
    script.append((t, filler))
    t += 6
script += [
    (t, "Before this we were doing every follow up by hand and losing leads every week."),
    (t + 6, "Wait, what? You built that in a weekend? That's insane."),
    (t + 11, "Honestly this saved us twenty hours a week, it's a game changer."),
    (t + 17, "I didn't think that was possible."),
]
t += 22
for _ in range(12):
    script.append((t, filler))
    t += 6
words = fake_words(script)
best, n = clips.find_moments(words, [], top=3)
check("windows were scored", n > 10)
top = best[0]
check("the reaction moment ranks first", "Wait, what?" in top["text"] or "saved us" in top["text"])
check("reaction is named in why", any("reaction" in w for w in top["why"]))
check("praise is named in why", any("praise" in w for w in top["why"]))
check("clip length is in range", clips.MIN_S <= top["seconds"] <= clips.MAX_S)
check("picks don't overlap", all(
    min(a["end"], b["end"]) - max(a["start"], b["start"]) <= 0.2 * min(a["seconds"], b["seconds"])
    for i, a in enumerate(best) for b in best[i + 1:]))

dangling = clips.sentences(fake_words([(0, "And then he said it worked."), (3, "We closed the deal.")]))
plain = clips.sentences(fake_words([(0, "My client said it worked."), (3, "We closed the deal.")]))
a = clips.score_window(dangling, 0, 1, [], {})
b = clips.score_window(plain, 0, 1, [], {})
check("starting on 'And' scores lower for standing alone", a["parts"]["alone"] < b["parts"]["alone"])

clips.add_flags(best, {}, None, ["Acme Dental"])
check("without speaker tracks, ask who's on screen", any("who's on screen" in f for f in best[0]["flags"]))
c = {"start": 0, "end": 5, "text": "Acme Dental loved it", "numbers": []}
clips.add_flags([c], {}, None, ["Acme Dental"])
check("never-name client is flagged", any("never-name" in f for f in c["flags"]))

try:
    import numpy as np
    tracks = {"Sam": np.r_[np.full(40, -20.0), np.full(40, -60.0)],
              "Maria": np.r_[np.full(40, -60.0), np.full(40, -20.0)]}
    who = clips.who_speaks(tracks, 0, 20)
    check("speaker tracks say who talks", set(who) == {"Sam", "Maria"})
    c = {"start": 0, "end": 20, "text": "x", "numbers": []}
    clips.add_flags([c], tracks, "Sam", [])
    check("anyone but me needs an OK", any("needs OK from Maria" in f for f in c["flags"]))
except ImportError:
    print("skip  speaker tracks (numpy not installed)")

with tempfile.TemporaryDirectory() as d:
    import json
    path = os.path.join(d, "t.json")
    json.dump({"segments": [{"start": 0, "end": 2, "text": " I closed $12,000.", "words": [
        {"word": " I", "start": 0.0, "end": 0.2}, {"word": " closed", "start": 0.2, "end": 0.6},
        {"word": " $12", "start": 0.6, "end": 1.0}, {"word": ",000.", "start": 1.0, "end": 1.4}]}]},
        open(path, "w"))
    ws = clips.load_words(path)
    check("whisper's split number is one word", [w["w"] for w in ws] == ["I", "closed", "$12,000."])
    base = os.path.join(d, "clip")
    clips.caption_files(ws, 0, 2, "Hook", "Inter Tight", base)
    ass = open(base + ".ass").read()
    srt = open(base + ".srt").read()
    check("one caption per word", ass.count("Style: Word") == 1 and ass.count(",Word,,") == 3)
    check("captions drop end punctuation", ",Word,,0,0,0,,$12,000\n" in ass)
    check("hook card is written", ",Hook,,0,0,0,,Hook" in ass)
    check("srt for CapCut is written", srt.startswith("1\n00:00:00,000 --> "))

# lessons from real calls
polite = clips.sentences(fake_words([(0, "Okay thank you so much, perfect, perfect."), (4, "We can talk on Monday then.")]))
real = clips.sentences(fake_words([(0, "Bro, is that even a question?"), (3, "This is mental, this looks sick, it's ready to go.")]))
check("polite filler is not praise", clips.score_window(polite, 0, 1, [], {})["parts"]["praise"] == 0)
r = clips.score_window(real, 0, 1, [], {})
check("slang reactions count", r["parts"]["reaction"] > 0 and r["parts"]["praise"] > 0)
pricey = clips.sentences(fake_words([(0, "So the plan is 930 USD per month."), (4, "Or $500 if you pay the deposit now.")]))
pc = clips.score_window(pricey, 0, 1, [], {})
check("price talk loses points", pc["parts"]["price_talk"] < 0 and pc["parts"]["proof"] == 0)
clips.add_flags([pc], {}, None, [])
check("price talk is flagged private", any("price talk" in f for f in pc["flags"]))
flat = [{"w": w, "raw": " " + w, "s": i * 0.3 + (1.0 if i >= 5 else 0), "e": i * 0.3 + 0.25 + (1.0 if i >= 5 else 0)}
        for i, w in enumerate("so we built it then we shipped the whole thing".split())]
check("a long pause ends a sentence without punctuation", len(clips.sentences(flat)) == 2)
with tempfile.TemporaryDirectory() as d:
    t = os.path.join(d, "s.txt")
    open(t, "w").write("0:00 Sam: Hi there.\n0:20 Maria: This is amazing.\n1:02:03 Sam: Bye.\n")
    turns = clips.fathom_turns(t)
    check("Fathom turns read, hours too", [x[0] for x in turns] == [0, 20, 3723])
    who = clips.who_from_turns(turns, 10, 40)
    check("Fathom names who talks in a window", set(who) == {"Sam", "Maria"})
    c = {"start": 10, "end": 40, "text": "x", "numbers": []}
    clips.add_flags([c], {}, "Sam", [], turns)
    check("Fathom: anyone but me needs an OK", any("needs OK from Maria" in f for f in c["flags"]))
check("times read as m:ss and h:mm:ss", clips.secs("3:02.5") == 182.5 and clips.secs("1:00:00") == 3600)

# reveal.py: captions follow the play order of the cuts, not the call's order
reveal = load("snoozey-repurpose", "reveal")
with tempfile.TemporaryDirectory() as d:
    cfg = {"hook": "A first look", "cuts": [{"at": 100.0, "len": 1.0}, {"at": 50.0, "len": 2.0}]}
    words = [{"w": "Oh", "s": 50.2, "e": 50.4}, {"w": "nuts.", "s": 100.3, "e": 100.6},
             {"w": "never", "s": 70.0, "e": 70.2}]
    path = os.path.join(d, "r.ass")
    reveal.captions(cfg, words, path, 960)
    lines = [l for l in open(path).read().splitlines() if l.startswith("Dialogue: 0")]
    check("reveal: words land where their cut plays", [l.rsplit(",", 1)[1] for l in lines] == ["nuts", "Oh"]
          and lines[0].split(",")[1] == "0:00:00.30" and lines[1].split(",")[1] == "0:00:01.20")
    check("reveal: example config's top and cuts add up",
          abs(sum(c["len"] for c in reveal.EXAMPLE["cuts"]) - sum(t["len"] for t in reveal.EXAMPLE["top"])) < 0.02)

print()
if failures:
    print(f"{len(failures)} failed")
    sys.exit(1)
print("all passed")
