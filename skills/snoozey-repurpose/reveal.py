#!/usr/bin/env python3
"""Client reveal Reel: the client's first look at their new site, cut from the call.

The look:

  top half     other parts of the site, from the same screen share
  bottom half  the client's call tile as a card, upscaled, centred on the call's
               dark background, a little above the middle
  seam         one-word captions
  0-4 s        a big boxed hook, three short lines
  sound        only the client's reactions, in the order the cuts list them

Everything comes from one JSON file, so a reveal is a config, not a script:

  python3 reveal.py reveal.json            build it
  python3 reveal.py reveal.json --frame 6  also save a still at 6 s to check
  python3 reveal.py --example              print a config to start from

Times are seconds in the source recording (clips.py secs() reads 3:17 too).
Grab one full frame of the share first and read the boxes off it:
  ffmpeg -ss 200 -i call.mp4 -frames:v 1 frame.png
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clips  # noqa: E402  (load_words, font_dir, ass_time, secs)

ESRGAN_DIR = os.path.expanduser("~/.cache/snoozey-social/realesrgan")
ESRGAN_URL = ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
              "realesrgan-ncnn-vulkan-20220424-macos.zip")
ESRGAN_SHA = "e0ad05580abfeb25f8d8fb55aaf7bedf552c375b5b4d9bd3c8d59764d2cc333a"

EXAMPLE = {
    "source": "call.mp4",
    "transcript": "call-clips/transcript.json",
    "out": "first-look.mp4",
    "hook": "His first look\\Nat his new\\Nwebsite",
    "hook_secs": 4.0,
    "hook_y": 150,
    "_cuts": "the sound and the client's tile, in play order: source start, length, volume",
    "cuts": [
        {"at": 205.1833, "len": 1.25, "gain": 1.412},
        {"at": 196.95, "len": 2.0333, "gain": 1.413},
        {"at": 244.9333, "len": 0.95, "gain": 1.466},
        {"at": 251.7833, "len": 9.0667, "gain": 2.95},
    ],
    "_top": "site b-roll, any order; lengths must add up to the cuts. x = left edge of the crop, or fit",
    "top": [
        {"at": 196.95, "len": 2.0333, "x": 359},
        {"at": 92.0, "len": 1.25, "x": 359},
        {"at": 267.0, "len": 0.95, "x": 359},
        {"at": 296.0, "len": 3.0667, "x": 249},
        {"at": 406.0, "len": 3.0, "x": 359},
        {"at": 380.0, "len": 3.0, "x": "fit"},
    ],
    "_boxes": "pixels in the recording: [x, y, w, h]",
    "screen": [140, 240, 1000, 472],
    "top_crop": {"y": 223, "w": 560, "h": 496},
    "tile": [351, 60, 288, 166],
    "tile_width": 780,
    "tile_lift": 80,
    "background": "0x111111",
    "upscale": True,
    "font": "Inter Tight ExtraBold",
}


def esrgan():
    """Real-ESRGAN (ncnn, Metal through MoltenVK): fetched once, about 45 MB."""
    exe = os.path.join(ESRGAN_DIR, "realesrgan-ncnn-vulkan")
    if os.path.exists(exe):
        return exe
    os.makedirs(ESRGAN_DIR, exist_ok=True)
    z = os.path.join(ESRGAN_DIR, "r.zip")
    print("  fetching Real-ESRGAN once (about 45 MB)")
    subprocess.run(["curl", "-sL", "-o", z, ESRGAN_URL], check=True)
    import hashlib
    if hashlib.sha256(open(z, "rb").read()).hexdigest() != ESRGAN_SHA:
        os.remove(z)
        sys.exit("Real-ESRGAN download didn't match its checksum; not using it.")
    subprocess.run(["unzip", "-oq", z, "-d", ESRGAN_DIR], check=True)
    os.chmod(exe, 0o755)
    subprocess.run(["xattr", "-dr", "com.apple.quarantine", ESRGAN_DIR], stderr=subprocess.DEVNULL)
    return exe


def upscale(src, cut, tile, work, k):
    """The tile's frames, 4x with realesrgan-x4plus. About 5 s a frame on an M1, so
    it runs in batches of 60 (a long single run stalls when it isn't in front)."""
    x, y, w, h = tile
    raw, out = os.path.join(work, f"in{k}"), os.path.join(work, f"out{k}")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    key = os.path.join(work, f"key{k}.json")
    want = {"at": cut["at"], "len": cut["len"], "tile": tile}
    if os.path.exists(key) and json.load(open(key)) == want and os.listdir(out) and \
            len(os.listdir(out)) == len(os.listdir(raw)):
        return out
    for d in (raw, out):
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cut['at']:.3f}", "-t", f"{cut['len']:.4f}",
                    "-i", src, "-vf", f"crop={w}:{h}:{x}:{y}", "-start_number", "0",
                    os.path.join(raw, "%04d.png")], check=True)
    exe = esrgan()
    frames = sorted(os.listdir(raw))
    print(f"  cut {k + 1}: upscaling {len(frames)} frames (about {len(frames) * 5 // 60 + 1} min)")
    batch = os.path.join(work, "batch")
    for i in range(0, len(frames), 60):
        shutil.rmtree(batch, ignore_errors=True)
        os.makedirs(batch)
        for f in frames[i:i + 60]:
            shutil.copy(os.path.join(raw, f), batch)
        subprocess.run([exe, "-i", batch, "-o", out, "-n", "realesrgan-x4plus",
                        "-m", os.path.join(ESRGAN_DIR, "models"), "-j", "2:2:2"],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(batch, ignore_errors=True)
    if len(os.listdir(out)) != len(frames):
        sys.exit(f"Upscaling cut {k + 1} stopped early; run it again (finished frames are kept).")
    json.dump(want, open(key, "w"))
    return out


def captions(cfg, words, path, seam):
    """One word at a time, timed to where each cut lands in the Reel."""
    lines, t0 = [], 0.0
    for c in cfg["cuts"]:
        for w in words:
            if c["at"] - 0.05 <= w["s"] < c["at"] + c["len"] - 0.05:
                word = w["w"].strip(" ,.;:?!{}\\")
                if word:
                    lines.append((max(0.0, t0 + w["s"] - c["at"]), word))
        t0 += c["len"]
    lines.sort()
    total = t0
    font = cfg.get("font", "Inter Tight ExtraBold")
    out = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Word,{font},96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,{1920 - seam - 42},1",
        # big hook: three short lines filling the top
        f"Style: Hook,{font},200,&H00FFFFFF,&H00FFFFFF,&H00141414,&H00141414,-1,0,0,0,100,100,0,0,3,32,0,8,40,40,{cfg.get('hook_y', 150)},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if cfg.get("hook"):
        out.append(f"Dialogue: 1,{clips.ass_time(0)},{clips.ass_time(cfg.get('hook_secs', 4.0))},Hook,,0,0,0,,{cfg['hook']}")
    for k, (t, word) in enumerate(lines):
        nxt = lines[k + 1][0] if k + 1 < len(lines) else t + 0.5
        end = min(max(nxt, t + 0.12), total)
        out.append(f"Dialogue: 0,{clips.ass_time(t)},{clips.ass_time(end)},Word,,0,0,0,,{word}")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")


def build(cfg_path, frame_at=None):
    base = os.path.dirname(os.path.abspath(cfg_path))
    cfg = json.load(open(cfg_path))
    p = lambda v: v if os.path.isabs(v) else os.path.join(base, os.path.expanduser(v))  # noqa: E731
    src, out = p(cfg["source"]), p(cfg["out"])
    clean = out[:-4] + "-clean.mp4"
    cuts, top = cfg["cuts"], cfg["top"]
    for c in cuts + top:
        c["at"] = clips.secs(str(c["at"]))
    total = sum(c["len"] for c in cuts)
    if abs(total - sum(t["len"] for t in top)) > 0.02:
        sys.exit(f"The top clips add up to {sum(t['len'] for t in top):.2f}s but the cuts to {total:.2f}s.")
    top_h, bot_h = 960, 960
    tile = cfg["tile"]
    tw = cfg.get("tile_width", 780)
    th = round(tw * tile[3] / tile[2] / 2) * 2
    lift, bg = cfg.get("tile_lift", 80), cfg.get("background", "0x111111")
    work = out[:-4] + "-work"
    os.makedirs(work, exist_ok=True)

    inputs, f, n = [], [], 0
    bots = []
    for k, c in enumerate(cuts):
        d = c["len"]
        if cfg.get("upscale", True):
            frames = upscale(src, c, tile, work, k)
            inputs += ["-framerate", "30", "-i", os.path.join(frames, "%04d.png")]
            tile_f = ""
        else:
            inputs += ["-ss", f"{c['at']:.3f}", "-t", f"{d:.4f}", "-i", src]
            tile_f = f"crop={tile[2]}:{tile[3]}:{tile[0]}:{tile[1]},"
        inputs += ["-ss", f"{c['at']:.3f}", "-t", f"{d:.4f}", "-i", src]
        vi, ai = n, n + 1
        n += 2
        f.append(f"color=c={bg}:s=1080x{bot_h}:r=60:d={d:.4f}[bg{vi}]")
        f.append(f"[{vi}:v]{tile_f}scale={tw}:{th}:flags=lanczos,setsar=1,fps=60[t{vi}]")
        f.append(f"[bg{vi}][t{vi}]overlay=(W-w)/2:(H-h)/2-{lift}:shortest=1,setsar=1,"
                 f"trim=duration={d:.4f},setpts=PTS-STARTPTS[bv{vi}]")
        f.append(f"[{ai}:a]atrim=duration={d:.4f},asetpts=PTS-STARTPTS,volume={c.get('gain', 1.0)}[ba{vi}]")
        bots.append(vi)
    tc = cfg["top_crop"]
    sx, sy, sw, sh = cfg["screen"]
    tops = []
    for t in top:
        d = t["len"]
        inputs += ["-ss", f"{t['at']:.3f}", "-t", f"{d:.4f}", "-i", src]
        i = n
        n += 1
        tail = f"fps=60,trim=duration={d:.4f},setpts=PTS-STARTPTS"
        if t["x"] == "fit":   # the whole page across the width, on a dark blurred fill
            f.append(f"[{i}:v]crop={sw}:{sh}:{sx}:{sy},split[fa{i}][fb{i}]")
            f.append(f"[fa{i}]scale=1080:{top_h}:force_original_aspect_ratio=increase,crop=1080:{top_h},"
                     f"gblur=sigma=30,eq=brightness=-0.25[bg{i}]")
            f.append(f"[fb{i}]scale=1080:-2:flags=lanczos[fg{i}]")
            f.append(f"[bg{i}][fg{i}]overlay=0:(H-h)/2,setsar=1,{tail}[tv{i}]")
        else:
            f.append(f"[{i}:v]crop={tc['w']}:{tc['h']}:{t['x']}:{tc['y']},"
                     f"scale=1080:{top_h}:flags=lanczos,setsar=1,{tail}[tv{i}]")
        tops.append(i)
    # video and audio joined separately, so the sound keeps the exact cut times
    f.append("".join(f"[bv{i}]" for i in bots) + f"concat=n={len(bots)}:v=1:a=0[bot]")
    f.append("".join(f"[ba{i}]" for i in bots) + f"concat=n={len(bots)}:v=0:a=1,alimiter=limit=0.97:level=false[aud]")
    f.append("".join(f"[tv{i}]" for i in tops) + f"concat=n={len(tops)}:v=1:a=0[top]")
    f.append("[top][bot]vstack=inputs=2[stack]")
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(f),
                    "-map", "[stack]", "-map", "[aud]", *enc, "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-t", f"{total:.2f}", clean], check=True)

    ass = out[:-4] + ".ass"
    captions(cfg, clips.load_words(p(cfg["transcript"])), ass, top_h)
    vf = f"ass={ass}"
    fdir = clips.font_dir(cfg.get("font", "Inter Tight ExtraBold"))
    if fdir:
        vf += f":fontsdir={fdir}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", clean, "-vf", vf, *enc,
                    "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    print(out)
    print(clean, "(no text, for CapCut)")
    if frame_at is not None:
        still = out[:-4] + f"-{frame_at:g}s.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(frame_at), "-i", out,
                        "-frames:v", "1", still], check=True)
        print(still)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    if a[0] == "--example":
        print(json.dumps(EXAMPLE, indent=2))
        return
    frame = float(a[a.index("--frame") + 1]) if "--frame" in a else None
    build(a[0], frame)


if __name__ == "__main__":
    main()
