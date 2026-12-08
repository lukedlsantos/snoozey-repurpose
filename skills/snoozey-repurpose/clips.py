#!/usr/bin/env python3
"""
clips.py - find the moments in a long recording that could travel on their
own, score them, and cut the ones the person picks into vertical clips.

A Zoom call, a livestream or a long video holds a few moments worth posting:
a client reacting ("wait, you built that in a weekend?"), praise ("this saved
us"), a laugh, a number, a short story with a turn. This listens for them in
the words and in the sound, scores each moment out of 100 and shows why.

    find   transcribe (or reuse a transcript), score every 15-60s window,
           print the ranked list and save clips.json
    cut    cut the picked clips to 9:16 with one-word captions and a hook
           card, plus a clean copy and an .srt for CapCut

The score is a reading of the transcript and the audio, not a view
prediction. It finds moments worth a look; the person decides what's good.

Usage
  python3 clips.py find call.mp4
  python3 clips.py find call.mp4 --speaker Sam=sam.m4a --speaker Maria=maria.m4a --me Sam
  python3 clips.py find https://www.youtube.com/watch?v=XXXX --top 10
  python3 clips.py find call.mp4 --transcript call.json        # a whisper json with word timings
  python3 clips.py cut clips/clips.json --pick 1,3
  python3 clips.py cut clips/clips.json --pick 2 --x 0.3 --hook "He built it in a weekend"

Zoom: turn on "Record a separate audio file for each participant" to get one
track per person; pass them with --speaker so the list can say who is
talking in each clip, and so whoever isn't you gets marked as needing an OK.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_S, MAX_S, CAP_S = 15.0, 60.0, 90.0
FRAME = 0.25        # seconds per loudness frame
PAUSE_S = 0.7       # a gap this long ends a sentence, for transcripts with no punctuation

REACTIONS = [
    r"\bwait,? what\b", r"\bno way\b", r"\bwhat\?!?", r"\bwow+\b", r"\bholy\b", r"\boh my god\b",
    r"\bomg\b", r"\bthat'?s (?:insane|crazy|wild|amazing|incredible|nuts|sick|huge|awesome)\b",
    r"\bare you serious\b", r"\bseriously\?", r"\byou'?re kidding\b", r"\bshut up\b",
    r"\bget out\b", r"\bi can'?t believe\b", r"\bmind ?blown\b", r"\bgoosebumps\b",
    r"\bthis is (?:insane|crazy|wild|amazing|incredible|so good)\b", r"\bdamn\b", r"\bwhoa\b",
    r"\boh my days\b", r"\b(?:this|that|it) (?:is|looks|'s) (?:so )?(?:mental|sick|nuts|stunning|unreal|fire|mad)\b",
    r"\bis that even a question\b", r"\babsolutely (?:stunning|beautiful|amazing|incredible)\b",
    r"\bpare\b", r"\bgrabe\b", r"\bang galing\b",
]
LAUGHS = [r"\(laugh\w*\)", r"\[laugh\w*\]", r"\bha(?:ha)+\b", r"\bhehe+\b", r"\blol\b", r"\blmao\b"]
PRAISE = [
    r"\bsaved (?:us|me|my)\b", r"\bgame ?changer\b", r"\bchanged (?:everything|my|our)\b",
    r"\bbest (?:thing|decision|money|investment)\b", r"\bworth (?:every|it)\b", r"\bi love (?:it|this|that)\b",
    r"\bwe love\b", r"\bso (?:happy|glad|grateful)\b", r"\blove what you(?:'ve)? done\b",
    r"\bdidn'?t (?:know|think) (?:that was|it was|this was) possible\b", r"\bexactly what (?:we|i) needed\b",
    r"\bblown away\b", r"\bexceeded\b", r"\bbetter than (?:i|we) (?:expected|imagined|thought)\b",
    r"\b(?:it|this) (?:just )?works\b", r"\bbeautiful\b", r"\bstunning\b",
    r"\bhighly recommend\b", r"\bshould have done this\b", r"\bready to go\b",
    r"\bi'?m (?:on board|really excited|so excited)\b", r"\bi like your work\b",
    r"\b(?:this|it) looks (?:so )?(?:good|great|amazing|clean|sick|nuts|insane)\b",
    r"\ball i needed to hear\b",
]
# Polite words ("thank you so much", "perfect") are on every call; they are not praise.

# Prices, rates and budgets: private, and a sales call is full of them.
MONEY = [r"\$\s?\d", r"\b\d[\d,.]*\s?(?:k\s)?(?:usd|dollars|bucks|pesos|php|aud|euros?)\b",
         r"\bper (?:month|hour|hr|week|project|page)\b", r"\ban hour\b", r"\ba month\b",
         r"\b(?:price|pricing|rates?|budget|retainer|invoice|quote|discount|deposit|fee|charge[sd]?|"
         r"down ?payment|installments?)\b"]
PROOF = [
    r"\bwent from\b", r"\bused to\b", r"\bbefore\b.*\bnow\b", r"\bsaved\b", r"\bdoubled\b",
    r"\btripled\b", r"\b\d+x\b", r"\btimes (?:more|faster)\b", r"\bin (?:a|one) (?:day|week|weekend)\b",
    r"\bfrom \d", r"\bincrease\w*\b", r"\bgrew\b", r"\bbooked\b", r"\bsigned\b", r"\bclosed\b",
]
PROBLEM = [r"\bproblem\b", r"\bstruggl\w+\b", r"\bstuck\b", r"\bmanual\w*\b", r"\bwast\w+\b",
           r"\blost\b", r"\bfrustrat\w+\b", r"\bhate\w*\b", r"\bcouldn'?t\b", r"\bdidn'?t work\b",
           r"\bbroke\w*\b", r"\bnightmare\b", r"\bmess\b", r"\bpain\b", r"\bhours\b"]
TURN = [r"\bso (?:we|i)\b", r"\bthen\b", r"\bnow\b", r"\bfinally\b", r"\bturns out\b", r"\bended up\b",
        r"\bthe result\b", r"\bbuilt\b", r"\bfixed\b", r"\bautomat\w+\b", r"\binstead\b"]
DANGLING = {"and", "but", "so", "because", "which", "that", "it", "this", "he", "she", "they",
            "yeah", "right", "exactly", "also", "then", "or", "like", "um", "uh", "okay", "those",
            "these", "him", "her", "there", "two", "three", "four", "five", "second", "third",
            "next", "another", "number", "again", "anyway", "plus"}


def compile_all(pats):
    return [re.compile(p, re.I) for p in pats]


R_REACT, R_LAUGH, R_PRAISE, R_PROOF = map(compile_all, (REACTIONS, LAUGHS, PRAISE, PROOF))
R_PROBLEM, R_TURN, R_MONEY = compile_all(PROBLEM), compile_all(TURN), compile_all(MONEY)


def sibling(folder, name):
    """A helper module: a copy in this folder first, then the other skill's folder."""
    path = os.path.join(HERE, name + ".py")
    if not os.path.exists(path):
        path = os.path.join(HERE, "..", folder, name + ".py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except (Exception, SystemExit):
        return None
    return mod


hookscore = sibling("snoozey-reels", "hookscore")
facts = sibling("snoozey-de-slop", "facts")
brandtool = sibling("snoozey-brand-setup", "brand")


def never_names():
    if not brandtool:
        return []
    try:
        slug = brandtool.active_slug()
        return [t for t, _ in brandtool.never_names(os.path.join(brandtool.BRANDS, slug))] if slug else []
    except (Exception, SystemExit):
        return []


def clock(t):
    t = int(round(t))
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


# ---------- getting the words and the sound ----------

def download(url, workdir):
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp is not installed. Save the video and pass the file.")
    run(["yt-dlp", "-q", "--no-warnings", "-f", "bv*[height<=1080]+ba/b", "-o",
         os.path.join(workdir, "source.%(ext)s"), url])
    for name in sorted(os.listdir(workdir)):
        if name.startswith("source."):
            return os.path.join(workdir, name)
    sys.exit("The download produced no video.")


def transcribe(media, workdir):
    out = os.path.join(workdir, "transcript.json")
    if os.path.exists(out):
        return out
    if shutil.which("mlx_whisper"):
        cmd = ["mlx_whisper", media, "--model", "mlx-community/whisper-large-v3-turbo",
               "--word-timestamps", "True", "--output-format", "json",
               "--output-dir", workdir, "--output-name", "transcript"]
    elif shutil.which("whisper"):
        cmd = ["whisper", media, "--model", "small", "--word_timestamps", "True",
               "--output_format", "json", "--output_dir", workdir]
    else:
        sys.exit("No local transcriber (mlx_whisper or whisper). Pass --transcript with a whisper json.")
    print("transcribing on this Mac (an M1 takes about as long as the call; newer chips are faster)...",
          file=sys.stderr)
    run(cmd)
    if not os.path.exists(out):     # openai-whisper names it after the input
        alt = os.path.join(workdir, os.path.splitext(os.path.basename(media))[0] + ".json")
        shutil.move(alt, out)
    return out


def load_words(path):
    data = json.load(open(path, encoding="utf-8"))
    words = []
    for seg in data.get("segments", []):
        ws = seg.get("words")
        if ws:
            for w in ws:
                words.append({"w": w["word"].strip(), "raw": w["word"], "s": float(w["start"]),
                              "e": float(w["end"])})
        else:   # no word timings: spread the segment's words evenly
            toks = seg.get("text", "").split()
            span = (seg["end"] - seg["start"]) / max(1, len(toks))
            for i, t in enumerate(toks):
                words.append({"w": t, "raw": " " + t, "s": seg["start"] + i * span,
                              "e": seg["start"] + (i + 1) * span})
    # whisper splits "$12,000" into "$26" + ",000" and "90%" into "90" + "%":
    # a piece with no leading space belongs to the word before it
    merged = []
    for w in words:
        if merged and w.get("raw") and not w["raw"][:1].isspace() and w["s"] - merged[-1]["e"] < 0.3:
            merged[-1]["w"] += w["w"]
            merged[-1]["raw"] += w["raw"]
            merged[-1]["e"] = w["e"]
        elif w["w"]:
            merged.append(w)
    return merged


def loudness(media):
    """dB per FRAME seconds, or None when numpy or ffmpeg is missing."""
    try:
        import numpy as np
    except ImportError:
        return None
    if not shutil.which("ffmpeg"):
        return None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", media, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    n = int(16000 * FRAME)
    if len(a) < n:
        return None
    a = a[: len(a) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((a ** 2).mean(axis=1)) + 1e-6)


def events(db, words):
    """Loud moments: bursts with no words (laughs, gasps, claps) and peaks in speech."""
    if db is None:
        return []
    import numpy as np
    speech = np.zeros(len(db), dtype=bool)
    for w in words:
        speech[int(w["s"] / FRAME): int(w["e"] / FRAME) + 1] = True
    voiced = db[db > np.percentile(db, 20)]
    base = float(np.median(voiced)) if len(voiced) else float(np.median(db))
    out, i = [], 0
    while i < len(db):
        if db[i] > base + 6:
            j = i
            while j < len(db) and db[j] > base + 3:
                j += 1
            dur = (j - i) * FRAME
            wordless = not speech[i:j].any() or speech[i:j].mean() < 0.3
            if dur >= 0.5:
                out.append({"t": i * FRAME, "dur": dur, "kind": "burst" if wordless else "peak",
                            "db": float(db[i:j].max() - base)})
            i = j
        else:
            i += 1
    return out


def speaker_tracks(specs):
    tracks = {}
    for spec in specs:
        name, _, path = spec.partition("=")
        db = loudness(path)
        if db is not None:
            tracks[name.strip()] = db
    return tracks


def who_speaks(tracks, start, end):
    """Share of the window each person is the loudest voice."""
    if not tracks:
        return {}
    import numpy as np
    a, b = int(start / FRAME), int(end / FRAME)
    names = list(tracks)
    seg = []
    for n in names:
        d = tracks[n][a:b]
        thr = float(np.median(tracks[n])) + 6     # a person's track is mostly silence
        seg.append(np.where(d > thr, d, -200.0))
    if not seg or not len(seg[0]):
        return {}
    m = min(len(s) for s in seg)
    stack = np.vstack([s[:m] for s in seg])
    top = stack.argmax(axis=0)
    active = stack.max(axis=0) > -200
    total = max(1, int(active.sum()))
    return {names[i]: round(float(((top == i) & active).sum()) / total, 2) for i in range(len(names))
            if ((top == i) & active).sum() / total >= 0.1}


def fathom_turns(src, outdir=None):
    """Who spoke when, from a Fathom share link or its transcript.

    Takes a fathom.video/share/... link, the JSON its "copy transcript" link
    returns, or a text file of "mm:ss Name: words" lines. Returns
    [(seconds, name, text)]. Saves speakers.txt in outdir.
    """
    import html as htmllib
    if re.match(r"https?://", src):
        import urllib.request
        token = src.rstrip("/").split("/")[-1].split("?")[0]
        get = lambda u: urllib.request.urlopen(urllib.request.Request(
            u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
        page = htmllib.unescape(get(src))
        m = re.search(r"/calls/(\d+)/copy_transcript", page)
        if not m:
            sys.exit("That Fathom page has no transcript link. Is the share link public?")
        raw = get(f"https://fathom.video/calls/{m.group(1)}/copy_transcript?token={token}")
    else:
        raw = open(src, encoding="utf-8").read()
    turns = []
    if raw.lstrip().startswith("{"):
        body = json.loads(raw).get("html", "")
        for ts, name, txt in re.findall(
                r"timestamp=([\d.]+)'[^>]*>@[\d:]+</a> - <b>([^<]*)</b></p><p[^>]*>(.*?)</p>", body, re.S):
            name = re.sub(r"\s*\(.*?\)", "", htmllib.unescape(name)).strip()
            turns.append((float(ts), name, htmllib.unescape(re.sub("<[^>]+>", "", txt)).strip()))
    else:
        for line in raw.splitlines():
            m = re.match(r"\s*((?:\d+:)?\d+:\d\d)\s+([^:]+):\s*(.*)", line)
            if m:
                parts = [int(x) for x in m.group(1).split(":")]
                secs = sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
                turns.append((float(secs), m.group(2).strip(), m.group(3).strip()))
    turns.sort()
    if outdir and turns:
        with open(os.path.join(outdir, "speakers.txt"), "w", encoding="utf-8") as fh:
            for t, n, x in turns:
                fh.write(f"{clock(t)} {n}: {x}\n")
    return turns


def who_from_turns(turns, start, end):
    """Share of the window each person holds the floor, from Fathom's turns."""
    share = {}
    for k, (t, name, _) in enumerate(turns):
        t2 = turns[k + 1][0] if k + 1 < len(turns) else t + 30
        o = min(end, t2) - max(start, t)
        if o > 0:
            share[name] = share.get(name, 0) + o
    total = sum(share.values()) or 1
    return {n: round(v / total, 2) for n, v in sorted(share.items(), key=lambda x: -x[1]) if v / total >= 0.1}


# ---------- sentences and windows ----------

def sentences(words):
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        pause = nxt is not None and nxt["s"] - w["e"] >= PAUSE_S
        if re.search(r"[.!?]['\")\]]*$", w["w"]) or pause or (len(cur) > 40):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"s": c[0]["s"], "e": c[-1]["e"], "text": "".join(x.get("raw", " " + x["w"]) for x in c).strip(),
             "words": c} for c in out]


def hits(regs, text):
    return sum(len(r.findall(text)) for r in regs)


def score_window(sents, i, j, evs, hook_cache):
    first = sents[i]["text"]
    text = " ".join(s["text"] for s in sents[i:j + 1])
    start, end = sents[i]["s"], sents[j]["e"]
    dur = end - start
    why = []

    # hook (25)
    if i not in hook_cache:
        line = " ".join(first.split()[:22])
        hook_cache[i] = hookscore.run(line)[1] if hookscore else 50
    hook = hook_cache[i] * 0.25
    if hook_cache[i] >= 65:
        why.append(f"strong first line ({hook_cache[i]:.0f})")

    # stands alone (15)
    alone = 15
    lead = re.sub(r"[^a-z']", "", first.split()[0].lower()) if first.split() else ""
    if lead in DANGLING:
        alone -= 8
    if len(first.split()) < 4:
        alone -= 4
    if sents[j]["text"].rstrip().endswith("?"):
        alone -= 4
    if alone >= 15:
        why.append("stands alone")

    # reaction and emotion (20)
    react = hits(R_REACT, text)
    laughs = hits(R_LAUGH, text)
    inside = [e for e in evs if start <= e["t"] <= end]
    bursts = [e for e in inside if e["kind"] == "burst"]
    peaks = [e for e in inside if e["kind"] == "peak"]
    reaction = min(20, react * 8 + laughs * 8 + len(bursts) * 6 + min(len(peaks), 3) * 2)
    if react:
        found = [m.group(0) for r in R_REACT for m in r.finditer(text)][:2]
        why.append("reaction: " + ", ".join(f'"{f}"' for f in found))
    if laughs or bursts:
        t = (bursts[0]["t"] if bursts else start)
        why.append(f"laugh or burst at {clock(t)}" if bursts else "laughter")

    # praise (15)
    praise_n = hits(R_PRAISE, text)
    praise = min(15, praise_n * 6)
    if praise_n:
        found = [m.group(0) for r in R_PRAISE for m in r.finditer(text)][:2]
        why.append("praise: " + ", ".join(f'"{f}"' for f in found))

    # proof (10)
    nums = []
    if facts:
        nums = [n for n in facts.numbers_in(text) if facts.worth_checking(text, *n[:2], n[3], n[4])]
    money = hits(R_MONEY, text) + hits(R_MONEY[:2], text)   # a currency amount counts twice
    proof = 0 if money >= 2 else min(10, len(nums) * 4 + hits(R_PROOF, text) * 3)
    if nums:
        why.append("numbers: " + ", ".join(n[2] for n in nums[:3]))

    # story shape (10)
    half = len(text) // 2
    story = (5 if hits(R_PROBLEM, text[:half]) else 0) + (5 if hits(R_TURN, text[half:]) else 0)
    if story == 10:
        why.append("problem then turn")

    # length (5)
    length = 5 if 20 <= dur <= 45 else (3 if MIN_S <= dur <= MAX_S else 0)

    # price talk (-15): rates and quotes stay off the feed
    penalty = 15 if money >= 2 else 0
    total = round(hook + alone + reaction + praise + proof + story + length - penalty)
    return {"start": round(start, 2), "end": round(end, 2), "seconds": round(dur, 1),
            "score": total, "first_line": first.strip(), "text": text.strip(), "why": why,
            "parts": {"hook": round(hook), "alone": alone, "reaction": reaction, "praise": praise,
                      "proof": proof, "story": story, "length": length, "price_talk": -penalty},
            "numbers": [n[2] for n in nums], "money": money}


def find_moments(words, evs, top=8, min_s=MIN_S, max_s=MAX_S):
    sents = sentences(words)
    cache, cands = {}, []
    for i in range(len(sents)):
        for j in range(i, len(sents)):
            dur = sents[j]["e"] - sents[i]["s"]
            if dur > max_s:
                break
            if dur >= min_s:
                cands.append(score_window(sents, i, j, evs, cache))
    cands.sort(key=lambda c: (-c["score"], c["seconds"]))
    picked = []
    for c in cands:
        overlap = any(min(c["end"], p["end"]) - max(c["start"], p["start"])
                      > 0.2 * min(c["seconds"], p["seconds"]) for p in picked)
        if not overlap:
            picked.append(c)
        if len(picked) >= top:
            break
    return picked, len(cands)


def is_me(name, me):
    return bool(me) and (name.lower() == me.lower() or name.lower().split()[0] == me.lower().split()[0])


def add_flags(clips, tracks, me, banned, turns=None):
    for c in clips:
        flags = []
        if turns:
            speakers = who_from_turns(turns, c["start"], c["end"])
        else:
            speakers = who_speaks(tracks, c["start"], c["end"]) if tracks else {}
        c["speakers"] = speakers
        others = [n for n in speakers if not is_me(n, me)]
        if others and (me or not turns):
            flags.append("needs OK from " + ", ".join(others))
        elif others:
            flags.append("needs OK from everyone here but you (pass --me to name yourself)")
        elif not tracks and not turns:
            flags.append("check who's on screen; anyone but you needs to OK it")
        for term in banned:
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", c["text"], re.I):
                flags.append(f'names "{term}" (never-name): cut the name and blur, or drop the clip')
        if c.get("money", 0) >= 2:
            flags.append("price talk: rates and quotes stay private; cut it out or drop the clip")
        elif c["numbers"]:
            flags.append("has numbers: run facts.py on the caption before posting")
        c["flags"] = flags
    return clips


def render(clips, media, total_s, n_cands, has_tracks, fathom=False):
    print(f"\nCLIPS  {os.path.basename(media)}  ·  {clock(total_s)}  ·  "
          f"{n_cands} windows scored, top {len(clips)}")
    print("=" * 78)
    for k, c in enumerate(clips, 1):
        print(f" {k:>2}  {clock(c['start'])}-{clock(c['end'])}  {c['seconds']:>4.0f}s  "
              f"score {c['score']:>3}   \"{c['first_line'][:70]}\"")
        if c["why"]:
            print(f"       why: {' · '.join(c['why'])}")
        if c["speakers"]:
            print("       talking: " + ", ".join(f"{n} {int(v * 100)}%" for n, v in c["speakers"].items()))
        for f in c["flags"]:
            print(f"       ! {f}")
    print("-" * 78)
    if fathom:
        print("  Who's talking comes from Fathom's labels, which sometimes swap two people.")
        print("  Listen before you trust a name.")
    elif not has_tracks:
        print("  No per-person audio, so who's talking isn't known. Pass the Fathom share")
        print("  link with --fathom, or Zoom's separate audio files with --speaker Name=file.")
    print("  The score reads words and sound; it can't see faces or know what will travel.")
    print("  Watch the top ones, then: clips.py cut <clips.json> --pick 1,3")
    print("  (or any stretch you found yourself: --at 3:02-4:22)\n")


# ---------- cutting ----------

def probe(media):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
               "stream=width,height", "-of", "json", media], text=True).stdout
    st = json.loads(out).get("streams") or [{}]
    return st[0].get("width"), st[0].get("height")


def has_cv2():
    try:
        import cv2
        return hasattr(cv2, "CascadeClassifier")
    except ImportError:
        return False


def face_x(media, start, end, w, h):
    """Centre of the biggest face, as a share of the width; None without OpenCV or a face."""
    boxes = face_boxes(media, start, end, w, h)
    return max(boxes, key=lambda b: b[2])[0] / w if boxes else None


YUNET_URL = ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
             "face_detection_yunet/face_detection_yunet_2023mar.onnx")
YUNET_SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
YUNET = os.path.expanduser("~/.cache/snoozey-social/yunet.onnx")


def yunet(cv2, w, h):
    """OpenCV's YuNet face model (230 KB, fetched once). It finds faces the old Haar
    method misses: darker skin, headsets, glasses, faces turned a little."""
    if not hasattr(cv2, "FaceDetectorYN"):
        return None
    if not os.path.exists(YUNET):
        try:
            import hashlib
            import urllib.request
            data = urllib.request.urlopen(YUNET_URL, timeout=30).read()
            if hashlib.sha256(data).hexdigest() != YUNET_SHA:
                return None
            os.makedirs(os.path.dirname(YUNET), exist_ok=True)
            open(YUNET, "wb").write(data)
        except Exception:
            return None
    try:
        return cv2.FaceDetectorYN.create(YUNET, "", (w, h), 0.8)
    except Exception:
        return None


def face_boxes(media, start, end, w, h, samples=7):
    """Faces that stay put across the clip, as [(centre x, centre y, face height)] in pixels,
    left to right. Two of them means a call grid: two people side by side."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    net = yunet(cv2, w, h)
    if not net and not hasattr(cv2, "CascadeClassifier"):   # OpenCV 5 dropped Haar; 4.x has it
        return []
    casc = None if net else cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    seen = []
    for k in range(samples):
        t = start + (end - start) * (k + 0.5) / samples
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", media, "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "bgr24" if net else "gray", "-"],
                             capture_output=True).stdout
        if len(raw) != w * h * (3 if net else 1):
            continue
        if net:
            _, faces = net.detect(np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3))
            faces = [] if faces is None else [f[:4] for f in faces if f[3] >= h / 14]
        else:
            img = np.frombuffer(raw, dtype=np.uint8).reshape(h, w)
            faces = casc.detectMultiScale(img, 1.1, 6, minSize=(h // 12, h // 12))
        seen.append([(fx + fw / 2, fy + fh / 2, fh) for fx, fy, fw, fh in faces])
    clusters = []                     # group the same face across frames
    for frame in seen:
        for cx, cy, fh in frame:
            for c in clusters:
                if abs(c["x"][0] - cx) < 0.12 * w and abs(c["y"][0] - cy) < 0.2 * h:
                    c["x"].append(cx); c["y"].append(cy); c["h"].append(fh)
                    break
            else:
                clusters.append({"x": [cx], "y": [cy], "h": [fh]})
    med = lambda v: sorted(v)[len(v) // 2]
    steady = [c for c in clusters if len(c["x"]) >= max(2, 0.4 * len(seen))]
    return sorted(((med(c["x"]), med(c["y"]), med(c["h"])) for c in steady), key=lambda b: b[0])


def panel_crop(box, w, h):
    """A 9:8 crop (half of a 9:16 frame) around one face: x, y, width, height."""
    cx, cy, fh = box
    ch = int(min(h, max(fh * 2.0, h * 0.25)))   # head and shoulders, inside one call tile
    cw = int(min(w, ch * 9 / 8))
    ch = int(cw * 8 / 9)
    x = int(min(max(cx - cw / 2, 0), w - cw))
    y = int(min(max(cy - ch * 0.45, 0), h - ch))
    return x, y, cw // 2 * 2, ch // 2 * 2


def stack_filter(panels):
    """Two crops stacked into one 1080x1920 frame, first on top."""
    parts = [f"[0:v]crop={cw}:{ch}:{x}:{y},scale=1080:960,setsar=1[p{k}]" for k, (x, y, cw, ch) in enumerate(panels)]
    return ";".join(parts) + ";[p0][p1]vstack=inputs=2[v]"


FONT_DIR = os.path.expanduser("~/.cache/snoozey-social/fonts")


def font_dir(font):
    """libass can't pick a weight out of a variable font and quietly falls back to
    Helvetica. Make a static copy of "<Family> <Weight>" once and point libass at it."""
    weights = {"Thin": 100, "ExtraLight": 200, "Light": 300, "Regular": 400, "Medium": 500,
               "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900}
    fam, _, wname = font.rpartition(" ")
    if wname not in weights or not fam:
        return None
    out = os.path.join(FONT_DIR, font.replace(" ", "") + ".ttf")
    if os.path.exists(out):
        return FONT_DIR
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib import instancer
    except ImportError:
        print("  pip3 install --user fonttools, or captions fall back to Helvetica", file=sys.stderr)
        return None
    import glob
    want = fam.replace(" ", "").lower()
    for path in glob.glob(os.path.expanduser("~/Library/Fonts/*.ttf")) + glob.glob("/Library/Fonts/*.ttf"):
        base = os.path.basename(path).lower()
        if base.startswith(want + "[") and "italic" not in base:
            f = instancer.instantiateVariableFont(TTFont(path), {"wght": weights[wname]})
            for rec in f["name"].names:
                if rec.nameID in (1, 4, 16):
                    rec.string = font
                elif rec.nameID in (2, 17):
                    rec.string = "Regular"
                elif rec.nameID == 6:
                    rec.string = fam.replace(" ", "") + "-" + wname
            f["OS/2"].usWeightClass = weights[wname]
            os.makedirs(FONT_DIR, exist_ok=True)
            f.save(out)
            return FONT_DIR
    return None


def secs(stamp):
    """'3:02', '1:02:03' or '182.5' to seconds."""
    parts = stamp.strip().split(":")
    try:
        return sum(float(v) * 60 ** i for i, v in enumerate(reversed(parts)))
    except ValueError:
        sys.exit(f"Can't read the time {stamp!r}. Use m:ss, like 3:02.")


def ass_time(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def srt_time(t):
    t = max(0.0, t)
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def caption_files(words, start, end, hook, font, base, word_v=620, hook_v=220):
    clip_words = [w for w in words if w["s"] >= start - 0.05 and w["e"] <= end + 0.05]
    ass = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        # words: 96 (150 read too big on a real clip)
        f"Style: Word,{font},96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,{word_v + 33},1",
        # hook: on a dark box (BorderStyle 3), so it reads over a busy screen
        f"Style: Hook,{font},84,&H00FFFFFF,&H00FFFFFF,&H00141414,&H00141414,-1,0,0,0,100,100,0,0,3,24,0,8,90,90,{hook_v - 70},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if hook:
        ass.append(f"Dialogue: 1,{ass_time(0)},{ass_time(min(4.5, end - start))},Hook,,0,0,0,,"
                   + hook.replace("\n", " ").replace("{", "(").replace("}", ")"))
    srt = []
    for k, w in enumerate(clip_words):
        s = w["s"] - start
        e = (clip_words[k + 1]["s"] - start) if k + 1 < len(clip_words) else (w["e"] - start)
        e = max(e, s + 0.12)
        word = re.sub(r"[{}\\]", "", w["w"]).strip(" ,.;:")
        if not word:
            continue
        ass.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Word,,0,0,0,,{word}")
        srt.append(f"{len(srt) + 1}\n{srt_time(s)} --> {srt_time(e)}\n{word}\n")
    open(base + ".ass", "w", encoding="utf-8").write("\n".join(ass) + "\n")
    open(base + ".srt", "w", encoding="utf-8").write("\n".join(srt))


def cut(args):
    data = json.load(open(args.clips, encoding="utf-8"))
    media = args.video or data["media"]
    words = load_words(data["transcript"])
    outdir = args.out or os.path.dirname(os.path.abspath(args.clips))
    os.makedirs(outdir, exist_ok=True)
    w, h = probe(media)
    jobs = [(int(x), data["clips"][int(x) - 1]) for x in (args.pick or "").split(",") if x.strip()]
    for n, span in enumerate(args.at, 1):
        a, _, b = span.partition("-")
        start_s, end_s = secs(a), secs(b)
        if end_s <= start_s:
            sys.exit(f"--at {span}: the end is before the start.")
        text = " ".join(w["w"] for w in words if start_s <= w["s"] < end_s)
        c = {"start": start_s, "end": end_s, "text": text, "numbers": [],
             "money": hits(R_MONEY, text) + hits(R_MONEY[:2], text),
             "first_line": next((x["text"] for x in sentences([w for w in words if start_s <= w["s"] < end_s])), "")}
        saved = os.path.join(os.path.dirname(os.path.abspath(args.clips)), "speakers.txt")
        turns = fathom_turns(saved) if os.path.exists(saved) else None
        add_flags([c], {}, data.get("me"), never_names(), turns)
        jobs.append((f"at{n}", c))
    if not jobs:
        sys.exit("Say which: --pick 1,3 or --at 3:02-4:22")
    font = args.font
    for k, c in jobs:
        start, end = max(0.0, c["start"] - 0.25), c["end"] + 0.35
        if end - start > CAP_S:
            end = start + CAP_S
        # Framing: two people side by side (a call grid) are stacked, one above
        # the other; one person is followed with a 9:16 crop.
        panels = None
        if args.panel:
            if len(args.panel) != 2:
                sys.exit("--panel takes two regions, top then bottom.")
            panels = []
            for spec in args.panel:
                fx, fy, fw, fh = (float(v) for v in spec.split(","))
                pw, ph = fw * w, fh * h          # widen or heighten to 9:8 around the centre
                if pw / ph > 9 / 8:
                    ph = pw * 8 / 9
                else:
                    pw = ph * 9 / 8
                pw, ph = min(pw, w), min(ph, h)
                cx, cy = (fx + fw / 2) * w, (fy + fh / 2) * h
                x0 = int(min(max(cx - pw / 2, 0), w - pw))
                y0 = int(min(max(cy - ph / 2, 0), h - ph))
                panels.append((x0, y0, int(pw) // 2 * 2, int(ph) // 2 * 2))
            how = "your two panels, stacked"
        elif args.layout != "single" and args.x is None and w / h > 9 / 16:
            boxes = face_boxes(media, start, end, w, h)
            big = sorted(boxes, key=lambda b: -b[2])[:2]
            # a grid has two faces of about the same size; a small one is a corner
            # inset (yourself, while the client talks), so it stays a single crop
            if len(big) == 2 and big[1][2] >= 0.6 * big[0][2]:
                two = sorted(big, key=lambda b: b[0])
                panels = [panel_crop(b, w, h) for b in two]
                how = "two faces, stacked (left on top; --layout single for one)"
            elif args.layout == "stack":
                print(f"  only {len(boxes)} face found; using one crop. Pass --panel twice to choose.")
        if panels:
            vf = None
        else:
            x = args.x
            how = "your --x"
            if x is None:
                x = face_x(media, start, end, w, h)
                how = "face found" if x is not None else (
                    "centre (no face found; set --x)" if has_cv2() else
                    "centre (pip3 install --user 'opencv-python-headless<5' to follow faces)")
                x = 0.5 if x is None else x
            if w / h > 9 / 16:
                cw = int(h * 9 / 16) // 2 * 2
                cx = int(min(max(x * w - cw / 2, 0), w - cw))
                vf = f"crop={cw}:{h}:{cx}:0,scale=1080:1920"
            else:
                vf = "scale=1080:-2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2"
        name = f"clip-{k:02d}" if isinstance(k, int) else f"clip-{k}-{clock(c['start']).replace(':', '')}"
        clean = os.path.join(outdir, name + "-clean.mp4")
        frame_args = (["-filter_complex", stack_filter(panels), "-map", "[v]", "-map", "0:a?"]
                      if panels else ["-vf", vf])
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.2f}", "-to", f"{end:.2f}", "-i", media,
             *frame_args, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", clean])
        base = os.path.join(outdir, name)
        # A hook card has to be short. Use the first line only when it is; otherwise
        # write one (a /snoozey-reels hook formula) and pass it with --hook.
        first = c["first_line"]
        hook = args.hook if args.hook is not None else (first if len(first.split()) <= 10 else "")
        if not hook and not args.no_hook:
            print(f"  {name}: first line is too long for a hook card; none added. Write one with --hook.")
        caption_files(words, start, end, hook if not args.no_hook else "", font, base,
                      *((885, 220) if panels else ()))     # stacked: captions on the seam
        final = base + ".mp4"
        if not args.no_captions:
            fdir = font_dir(font)
            run(["ffmpeg", "-y", "-v", "error", "-i", os.path.basename(clean), "-vf",
                 f"ass={os.path.basename(base)}.ass" + (f":fontsdir={fdir}" if fdir else ""), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                 "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
                 os.path.basename(final)], cwd=outdir)
        print(f"  {name}  {clock(c['start'])}-{clock(c['end'])}  {end - start:.0f}s  framing: {how}")
        print(f"        {final if not args.no_captions else clean}")
        print(f"        clean copy for CapCut: {clean}  ·  captions: {base}.srt")
        for f in c.get("flags", []):
            print(f"        ! {f}")


def find(args):
    src = args.source
    outdir = os.path.abspath(args.out or os.path.join(
        os.path.dirname(os.path.abspath(src)) if not re.match(r"https?://", src) else os.getcwd(),
        (os.path.splitext(os.path.basename(src))[0] if not re.match(r"https?://", src) else "post") + "-clips"))
    os.makedirs(outdir, exist_ok=True)
    media = download(src, outdir) if re.match(r"https?://", src) else os.path.abspath(src)
    tpath = os.path.abspath(args.transcript) if args.transcript else transcribe(media, outdir)
    words = load_words(tpath)
    if not words:
        sys.exit("The transcript has no words.")
    db = loudness(media)
    evs = events(db, words)
    tracks = speaker_tracks(args.speaker)
    turns = fathom_turns(args.fathom, outdir) if args.fathom else None
    clips, n = find_moments(words, evs, args.top, args.min, min(args.max, CAP_S))
    add_flags(clips, tracks, args.me, never_names(), turns)
    total = words[-1]["e"]
    out = {"media": media, "transcript": tpath, "seconds": round(total, 1),
           "speakers": list(tracks) or sorted({t[1] for t in turns or []}), "me": args.me,
           "fathom": args.fathom, "clips": clips}
    path = os.path.join(outdir, "clips.json")
    json.dump(out, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        render(clips, media, total, n, bool(tracks), bool(turns))
        print(f"  saved {path}\n")


def main():
    ap = argparse.ArgumentParser(description="Find and cut the strongest moments in a long recording.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="score the recording and list the best moments")
    f.add_argument("source", help="video or audio file, or a URL")
    f.add_argument("--transcript", help="whisper json with word timings, to skip transcribing")
    f.add_argument("--speaker", action="append", default=[], metavar="NAME=FILE",
                   help="one audio track per person (Zoom's separate audio files)")
    f.add_argument("--fathom", help="a Fathom share link (or its saved transcript): names who talks in each clip")
    f.add_argument("--me", help="your name among the speakers; everyone else needs to OK a clip")
    f.add_argument("--top", type=int, default=8)
    f.add_argument("--min", type=float, default=MIN_S)
    f.add_argument("--max", type=float, default=MAX_S)
    f.add_argument("--out", help="folder for the transcript, clips.json and clips")
    f.add_argument("--json", action="store_true")
    f.set_defaults(fn=find)
    c = sub.add_parser("cut", help="cut picked moments to 9:16 with captions")
    c.add_argument("clips", help="the clips.json from find")
    c.add_argument("--pick", help="numbers from the list, e.g. 1,3")
    c.add_argument("--at", action="append", default=[], metavar="START-END",
                   help="cut a stretch you chose yourself, e.g. 3:02-4:22 (repeatable)")
    c.add_argument("--video", help="the video, if it moved since find")
    c.add_argument("--x", type=float, help="where to centre the crop, 0 (left) to 1 (right)")
    c.add_argument("--layout", choices=["auto", "single", "stack"], default="auto",
                   help="auto stacks two people side by side (a call grid) one above the other")
    c.add_argument("--panel", action="append", metavar="X,Y,W,H",
                   help="choose the stacked regions yourself, as shares of the frame (twice: top, bottom)")
    c.add_argument("--hook", help="hook card text for the first 4.5s (default: the first line, if 10 words or fewer)")
    c.add_argument("--no-hook", action="store_true")
    c.add_argument("--no-captions", action="store_true")
    c.add_argument("--font", default="Inter Tight ExtraBold", help="caption font installed on this Mac")
    c.add_argument("--out", help="folder for the clips (default: next to clips.json)")
    c.set_defaults(fn=cut)
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args.fn(args)


if __name__ == "__main__":
    main()
