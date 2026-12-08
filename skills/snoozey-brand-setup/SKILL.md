---
name: snoozey-brand-setup
description: >-
  Set up or switch the brand every snoozey social skill writes for: who it
  talks to, the problems it fixes, the voice, the real results it can use, the
  names it never prints, and the look its carousels render in. Use when the
  user says "set up a brand", "new client", "onboard this account", "fill in my
  brand", "switch to <brand>", "which brand am I on", or when another
  snoozey social skill finds no active brand or a gap it cannot write around.
---

# Brand setup

Generic posts come from a generic brief. Every other snoozey social skill is
only as good as the brand folder it reads, so this one builds that folder,
once, properly, and keeps it current.

Run commands from this skill's folder.

```bash
python3 ~/.claude/skills/snoozey-brand-setup/brand.py list                 # every brand, * is active
python3 ~/.claude/skills/snoozey-brand-setup/brand.py use <slug>           # switch
python3 ~/.claude/skills/snoozey-brand-setup/brand.py new <slug>           # new brand from template/
python3 ~/.claude/skills/snoozey-brand-setup/brand.py show                 # what is filled in, how many {{gaps}} left
python3 ~/.claude/skills/snoozey-brand-setup/brand.py check draft.txt      # never-name words, open gaps, dashes
```

## What a brand is

A folder under `~/.claude/snoozey-brands/brands/<slug>/`:

| file | holds | who reads it |
| --- | --- | --- |
| `brand.md` | the viewer, their problems in their words, offers, voice, beliefs, off-limits, the ask | every skill |
| `voice.md` | the person's own words, dated and sourced; wording approved and rejected; stories they've OK'd | every skill that writes in the voice, brand.py check |
| `proof.md` | each real result, and exactly how it may be worded | snoozey-proof, snoozey-content-plan, snoozey-reels, snoozey-carousel |
| `brand.json` | handle, outputs folder, platforms, carousel look (fonts, colours, theme), `fact_sources` (extra files every fact may trace to, such as a CV or bio file) | snoozey-carousel, snoozey-content-plan, snoozey-de-slop `facts.py`, brand.py |
| `never-name.txt` | private: names never printed, with what to say instead | brand.py check |
| `plan.md`, `log.md`, `swipe.md` | written as the other skills run | snoozey-content-plan, snoozey-review, snoozey-scout |
| `facts.md`, `research/` | optional: what posts may claim, and research notes you drop in (`trends.md` for what people ask and argue about, `learnings.md` for what got replies) | every skill that writes, for angles only |

`never-name.txt` stays private. Real client names go there and nowhere else, so
`brand.md` and `proof.md` can be shared or committed.

## Running it

**1. Pick or make the brand.** `python3 ~/.claude/skills/snoozey-brand-setup/brand.py list`. New brand: `python3 ~/.claude/skills/snoozey-brand-setup/brand.py new
<slug>`, short and lowercase. Existing one with gaps: `python3 ~/.claude/skills/snoozey-brand-setup/brand.py show` and work
only on the gaps.

**2. Read before asking.** If the brand has a website, read it first: the
homepage, about page, services and case studies are most of `brand.md` and
`proof.md` already. Quote the site's own words where they fit. Ask only for
what the site cannot tell you.

**3. Ask in three batches, no more.** One message each, numbered so the user
can answer fast:

- *Who and what:* the account, who it is for, where they are, and the three to
  five problems customers describe before they buy, in the customer's words.
  Which apps it posts to (Instagram, TikTok, YouTube Shorts, X, Threads) and
  the handle on each, plus what the brand wants from each app if it differs
  from the guides in `snoozey-brand-setup/apps/`; and the scheduler, if any, with its queue limit.
- *Voice:* three real captions or reel transcripts. These beat any adjective.
  If the person has posted before, read their own captions and watch their
  videos first, and log what they said in `voice.md` with the link and date.
  If there are none yet, use the site's copy and say the voice is provisional.
  On camera or voiceover, emoji habit, words they would never say.
- *Proof and limits:* every result they can put their name on, with the
  number and how it may be worded; which clients may be named; anything legal,
  regulated or under NDA.

**4. Write the files.** `voice.md` first: their own words, exactly, each with
its source. Then `brand.md` "How it sounds" is written from what `voice.md`
shows, never from a guess. Problems go in as quotes, one per pillar. Every proof
entry gets a "How to say it" line ("more than", "estimate", "in progress").
Anything unknown stays a `{{gap}}`. Never fill a gap with a guess. Set
`"platforms"` in `brand.json` from `instagram`, `tiktok`, `youtube`, `x` and
`threads` (`["instagram"]` when it's Instagram only), and add each other
handle as `"tiktok_handle"`, `"youtube_handle"`, `"x_handle"` or
`"threads_handle"` when there is one.

**5. Set the look.** In `brand.json`: fonts (woff2 files copied into the brand
folder, with their licence), colours, wordmark, and optionally a `theme.css`
and an `ornament.html` for brand art. Take them from the brand's site or
guide; do not invent a palette. If `snoozey-carousel` is installed, render a two-slide test and look at both PNGs before calling the look done:

```bash
python3 ~/.claude/skills/snoozey-carousel/render.py ~/.claude/skills/snoozey-carousel/example.json --reveal
```

**6. Check it.** `python3 ~/.claude/skills/snoozey-brand-setup/brand.py show`. Hand back the gap count and the three gaps
that matter most for the first week of posts.

## Setting it up for a client

When this is a build for someone else, the deliverable is a working brand,
not a form:

- brand folder complete, with gaps named and owned by the client
- the look rendered and approved on a real carousel
- the first week planned with `/snoozey-content-plan`
- a short handover: which commands to run, in what order, and that nothing
  ever posts itself

## Rules

- Never store a password, token or login for any account.
- Never put a never-name term in `brand.md` or `proof.md`.
- A number that is not in `proof.md` does not exist yet.
- When another skill learns something durable (a new result, a word the
  person hates), write it back into the brand file it belongs in, and say so.
  Wording the person approves or turns down goes in `voice.md`, with the date.
- Nothing drafted by a skill is ever logged as the person's own words.
