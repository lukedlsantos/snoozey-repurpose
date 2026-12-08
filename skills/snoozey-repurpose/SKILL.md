---
name: snoozey-repurpose
description: >-
  Turn one long asset (a YouTube video, podcast, livestream, newsletter, blog
  post, case study page or client call) into a week of Reels, carousels and
  story frames that each stand alone. Use when the user says "repurpose this",
  "turn this into reels", "I have a video / podcast / transcript", "cut this
  up", or pastes something long and wants it on Instagram. Also finds the
  moments in a long recording (a Zoom call, a livestream) that could go
  viral, like client reactions, praise, laughs, numbers and short stories,
  and cuts the picked ones into captioned vertical clips ("find clips",
  "clip this call", "find the wow moments", "make shorts from this").
---

# Repurpose

> Works on its own with `snoozey-brand-setup`, which is bundled in this repo. It also names `snoozey-captions`, `snoozey-carousel`, `snoozey-de-slop`, `snoozey-reels` as optional next steps. Each is a separate install; if one is missing, skip that step and say so in the hand-back.

One good long piece holds four to six posts. Most people pull one summary out
of it and throw the rest away, and a summary is the one thing nobody wants.

## Input

A transcript, article, newsletter, script, call notes or a page. If the user
gives a URL and this session can read it, read it; otherwise ask them to
paste. Read all of it before pulling anything. If it is their own video, ask
for the file too: their real footage beats a re-record.

**Research first.** If the brand folder has a `research/` folder, read the newest entries of `research/trends.md` (what people asked and argued about in the last 30 days on Reddit, YouTube and Hacker News) and `research/learnings.md` (which posts got replies this week), plus `facts.md` for what may be said about the person. Use them for angles, hooks and questions, never as facts about the brand, and never quote the people in them.

Load the brand (`python3 ~/.claude/skills/snoozey-brand-setup/brand.py path`; read `brand.md`,
`proof.md`, `log.md`). A number pulled from the asset that is not in
`proof.md` gets checked with the user, then added there, before it is posted.

## Clips from a recording

When the person has the video itself (a Zoom call, livestream, podcast
video), find the moments first, then plan around them. Their own footage
beats a re-record.

```bash
python3 ~/.claude/skills/snoozey-repurpose/clips.py find call.mp4
python3 ~/.claude/skills/snoozey-repurpose/clips.py find call.mp4 --speaker Sam=sam.m4a --speaker Maria=maria.m4a --me Sam
python3 ~/.claude/skills/snoozey-repurpose/clips.py find call.mp4 --fathom https://fathom.video/share/... --me Sam
python3 ~/.claude/skills/snoozey-repurpose/clips.py cut call-clips/clips.json --pick 1,3 --hook "He built it in a weekend"
python3 ~/.claude/skills/snoozey-repurpose/clips.py cut call-clips/clips.json --at 3:17-4:21 --hook "His first look at his site"
```

A Fathom share link works as the source too (yt-dlp reads it). Pass it again
as `--fathom` so the list names who talks in each clip; Fathom's labels
sometimes swap two people, so listen before trusting a name.

Transcribing runs on the Mac: an M1 takes about as long as the call. For a
batch of calls, start it in the background and read the transcripts
(Fathom's `speakers.txt`) while it runs. A 30 minute transcript is short
enough for one Sonnet subagent per call or two to read for moments, which
catches what the word lists can't: a story, a client saying why they hired
you. Cut those with `--at`.

`find` transcribes locally (mlx_whisper, word timings), measures the
loudness, scores every 15 to 60 second window and lists the best eight that
don't overlap. Each moment is scored out of 100:

| part | points | what it hears |
| --- | --- | --- |
| first line | 25 | the opening sentence scored as a hook (`hookscore.py`) |
| stands alone | 15 | doesn't start on "and", "so", "that" or mid-list; doesn't end on an open question |
| reaction | 20 | "wait, what", "no way", "that's insane", laughs, loud bursts with no words (laughs, gasps) |
| praise | 15 | "this saved us", "game changer", "didn't think that was possible", "finally" |
| proof | 10 | numbers, "went from", "used to", "saved", "doubled" |
| story | 10 | a problem in the first half, a turn or result in the second |
| length | 5 | 20 to 45 seconds is best |
| price talk | -15 | rates, quotes, "per month", currency amounts: flagged private |

"Thank you so much" and "perfect" don't count as praise: they're on every
call. Sales and discovery calls are mostly price talk and rarely hold a
clip; a call where the client first sees the work is where the reactions are.

It reads words and sound only. It can't see a face or know what will
travel, so say that, and have the person watch the top few before cutting.

Show the list as it prints: time, length, score, first line, why, and every
flag. Then the person picks.

`cut` makes, per pick:

- `clip-NN.mp4`: 9:16, 1080x1920, framed on the face (OpenCV 4 if
  installed, else centre; `--x 0.3` moves it), one-word bold captions at
  chest height, and a hook card on a dark box for the first 4.5 seconds
  (small captions and a hook card you can read over a busy screen).
  Captions use a static copy of the brand font made once with fonttools
  (`~/.cache/snoozey-social/fonts`): libass can't read a weight from a
  variable font and silently fell back to Helvetica. Faces are found
  with OpenCV's YuNet model (230 KB, fetched once to `~/.cache/snoozey-social`;
  the old Haar method missed darker skin and headsets).
- A call grid (two people side by side, as Fathom and Meet record it) is
  stacked: the left person on top, the right below, captions on the seam,
  so the client's reaction is on screen. `--layout single` turns it off.
  A small corner inset (you, while the client talks) isn't a grid: it
  stays one crop.
  During a screen share the faces are tiny tiles: pass two regions as
  shares of the frame, top then bottom, e.g. the shared site and the
  client's tile: `--panel 0.29,0.31,0.42,0.69 --panel 0.275,0.09,0.22,0.22`.
  Grab one full frame first to read where they sit.
- `clip-NN-clean.mp4`: the same cut with no text, for `capcut-editing`
- `clip-NN.srt`: the captions, for CapCut

The hook card uses the first line only when it is 10 words or fewer.
Otherwise write one with `/snoozey-reels`'s hook formulas and pass `--hook`.
Clips never run past 90 seconds.

Rules for clips:

- **Anyone but the person, on camera or on the audio, needs to OK the clip
  before it's posted.** With Zoom's separate audio files (`--speaker`), the
  list names who talks in each clip and marks "needs OK from <name>".
  Without them it says to check who's on screen. Never hand over a clip of
  a client as ready to post without that OK.
- **Never-name clients** in the brand's list are flagged in the clip's
  words: cut the name and blur, or drop the clip.
- **Numbers in a clip** go through `facts.py` before the caption is written.
  A client number is only said the way `proof.md` words it.
- Clips feed the week below: each picked clip is a Reel pull, with its own
  caption from `/snoozey-captions`.

### Client reveal Reels (`reveal.py`)

The call where the client first sees their site is the best clip there is.
A 10 to 15 second Reel built from those reactions is a proven shape, and
`reveal.py` rebuilds it from one JSON file:

```bash
python3 ~/.claude/skills/snoozey-repurpose/reveal.py --example > reveal.json
python3 ~/.claude/skills/snoozey-repurpose/reveal.py reveal.json --frame 6
```

- **Sound:** only the client's reactions, 3 to 5 short cuts, strongest line
  first ("That is nuts"), not in call order. Each cut has its own volume.
- **Bottom half:** the client's call tile, whole, as a card on the call's own
  dark background (#111 for Meet), about 780 wide and 80 px above the middle.
  A 720p recording makes the tile about 290 px wide, so it's upscaled 4x with
  Real-ESRGAN first (fetched once; about 5 s a frame on an M1, cached in
  `<out>-work/`). Shown full width it goes soft: smaller and upscaled reads
  sharper.
- **Top half:** other parts of the site from the same screen share, one per
  cut or so, ending on the hero shown whole on a blurred fill (`"x": "fit"`).
  It doesn't have to match the moment the client saw it.
- **Text:** a big boxed hook for 0 to 4 s, three short lines ("His first
  look / at his new / website"), and one-word captions on the seam.
  `hook_y` sets the box's distance from the top (default 150; raise it to
  sit lower). A recut can open later in the call, on the client's first
  reaction. reveal.py renders at 60 fps, so trim it by time, not frames,
  when joining it to a CapCut edit.
- **Caption:** a showcase with no ask, and two hashtags at most.
- Fast motion in the source (hands on head) stays blurry; upscaling can't fix
  it. Leave it: it reads as a real reaction.
- The client OKs it before it's posted, like every clip.

Read the boxes (`screen`, `tile`, `top_crop`) off one full frame of the
share. `--example` prints a worked config to start from.

## Pull, do not summarise

| pull | what it is |
| --- | --- |
| Problems | every moment someone describes what was going wrong, in their words |
| Claims | every sentence that would start an argument |
| Numbers | every figure, cost, duration |
| Stories | every scene with a person and a cost |
| Mechanisms | every "the way this actually works is..." |
| Lines | every sentence quotable as it stands |

List what you found, with counts, before writing anything. Fewer than four
pulls means the asset is thin; say so rather than stretching it.

## Format per pull

- Problem, claim, story: a Reel. They need a voice and a face.
- Mechanism, steps: a carousel. They need re-reading.
- A quotable line: a story frame, not a post.

If `brand.json` lists more apps in `"platforms"`, each Reel pull gets a
version per app (`~/.claude/skills/snoozey-brand-setup/apps.md` and its `apps/` guides): its own
caption line or title, search phrases to try, sound and how it goes out. A
long source is also the best place to find text posts for X and Threads: a
quotable opinion or lesson becomes one, written for that app.

## The week

Every post stands completely alone; the viewer never saw the source. Never
"as I said in my last video". Each gets its own hook formula from
`~/.claude/skills/snoozey-reels/hooks.json`, all different, or the week reads like a content
mill.

Order: strongest problem first, the story midweek, the mechanism last.

## Hand back

```
source · "Why we stopped doing discovery calls" · 42 min podcast · 8,900 words
found  4 problems · 5 claims · 9 numbers · 3 stories · 4 mechanisms · 7 lines

tue  reel      #2 Negative Command   stop running discovery calls       the 14:20 clip, he laughs at the end
wed  carousel  job B caption         the 4-question form that replaced the call
fri  reel      #21 Mid-Sentence      "...and he asked for a refund nine days later"
sun  reel      #5 Time Collapse      six hours a week back, one deleted link

Say "write tuesday" and I will draft it.
```

Draft one at a time, through `/snoozey-reels` or `/snoozey-carousel` and
`/snoozey-de-slop`. Four finished scripts at once all sound the same, and none
get shot.
