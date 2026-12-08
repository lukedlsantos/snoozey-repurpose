# snoozey-repurpose

**Pull a week of standalone posts out of one long video, call, podcast or article, and cut the best moments into captioned vertical clips.**

A skill for [Claude Code](https://claude.com/claude-code), by [snoozey](https://snoozeyai.com).

## Who it is for

Anyone who records calls, podcasts or long videos and posts one summary of each.

## What it does

- Reads the whole asset, then lists what is in it: problems, claims, numbers, stories, mechanisms and quotable lines.
- Turns each pull into a Reel, a carousel or a story frame, each with its own hook, so the week does not read like a content mill.
- `clips.py find` listens to a recording, scores every 15 to 60 second window out of 100 and lists the best eight, with flags for price talk and people who need to OK a clip.
- `clips.py cut` makes 9:16 clips with one-word captions and a hook card, plus a clean copy and an `.srt` for your editor.
- `reveal.py` builds a client-reaction Reel from one JSON file.

## What you get

- `snoozey-repurpose`: the skill, `clips.py`, `reveal.py` and `hookscore.py` (a copy, used to score each clip's first line).
- `snoozey-brand-setup`: the setup skill.
- Tests in `tests/`.

`snoozey-brand-setup` is bundled so this skill works on its own. It is the same copy in every snoozey Instagram repo, so installing several is safe.

## Install

```bash
git clone https://github.com/lukedlsantos/snoozey-repurpose.git
cp -R snoozey-repurpose/skills/* ~/.claude/skills/
```

Or copy the folders inside `skills/` into `~/.claude/skills/` by hand. Start a new Claude Code session, then say "set up my brand". `snoozey-brand-setup` asks three short batches of questions and writes a brand folder under `~/.claude/snoozey-brands/`. Every snoozey Instagram skill reads that same folder, so you set it up once.

## Requirements

- Python 3.
- `ffmpeg` for cutting.
- A local transcriber (`mlx_whisper` on Apple Silicon, or `whisper`), or pass your own whisper JSON with `--transcript`.
- Optional: `numpy` (loudness and speaker tracks), `opencv-python-headless<5` (follow the face), `fonttools` (caption fonts), `yt-dlp` (download a link).
- `reveal.py` is macOS only. It fetches Real-ESRGAN once (about 45 MB, checked against a checksum) to sharpen the client's tile.

## Optional keys

None. No key is needed and nothing here calls a paid service.

## Works well with

This skill names these skills as optional next steps. Each is a separate install, and this one works without them:

- [snoozey-captions](https://github.com/lukedlsantos/snoozey-captions)
- [snoozey-carousel](https://github.com/lukedlsantos/snoozey-carousel)
- [snoozey-de-slop](https://github.com/lukedlsantos/snoozey-de-slop)
- [snoozey-reels](https://github.com/lukedlsantos/snoozey-reels)

## What it will not do

It never posts, schedules, follows, likes or messages anyone. Every skill ends in text or files you use yourself. A number that is not in your brand folder does not get used.

## More snoozey skills

**Websites**: [snoozey-design](https://github.com/lukedlsantos/snoozey-design), [snoozey-website-samples](https://github.com/lukedlsantos/snoozey-website-samples), [snoozey-quiet-minimal](https://github.com/lukedlsantos/snoozey-quiet-minimal), [snoozey-showcase-video](https://github.com/lukedlsantos/snoozey-showcase-video), [snoozey-seo](https://github.com/lukedlsantos/snoozey-seo), [snoozey-docs](https://github.com/lukedlsantos/snoozey-docs)

**Instagram content**: [snoozey-reels](https://github.com/lukedlsantos/snoozey-reels), [snoozey-carousel](https://github.com/lukedlsantos/snoozey-carousel), [snoozey-captions](https://github.com/lukedlsantos/snoozey-captions), [snoozey-stories](https://github.com/lukedlsantos/snoozey-stories), [snoozey-engage](https://github.com/lukedlsantos/snoozey-engage), [snoozey-content-plan](https://github.com/lukedlsantos/snoozey-content-plan), [snoozey-profile-audit](https://github.com/lukedlsantos/snoozey-profile-audit), [snoozey-scout](https://github.com/lukedlsantos/snoozey-scout), [snoozey-proof](https://github.com/lukedlsantos/snoozey-proof), [snoozey-review](https://github.com/lukedlsantos/snoozey-review), [snoozey-de-slop](https://github.com/lukedlsantos/snoozey-de-slop)

**Sales and video**: [snoozey-gtm](https://github.com/lukedlsantos/snoozey-gtm), [snoozey-capcut-editor](https://github.com/lukedlsantos/snoozey-capcut-editor)

**Also**: [snoozey-reel-copy](https://github.com/lukedlsantos/snoozey-reel-copy), [reanimate-snoozey](https://github.com/lukedlsantos/reanimate-snoozey), [snoozey-humanizer](https://github.com/lukedlsantos/snoozey-humanizer)

## Credits and licence

Built on Jake Schincariol's MIT-licensed `instagram-agent-skill`. See `NOTICE.md`.

MIT. See `LICENSE`.
