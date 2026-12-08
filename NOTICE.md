# Notice

snoozey-repurpose is a Claude skill from snoozey (https://snoozeyai.com), released under the MIT licence in `LICENSE`.

## Upstream

The snoozey Instagram skills build on `instagram-agent-skill` by Jake Schincariol, which is released under the MIT licence:

    Copyright (c) 2026 Jake Schincariol

That copyright notice and the MIT permission notice are kept in `LICENSE`.

## Downloaded on first use, not bundled

- Real-ESRGAN (BSD-3-Clause, by xinntao and contributors), used by `reveal.py` to sharpen a small video tile. Fetched once from its GitHub release and checked against a checksum.
- The YuNet face detector from the OpenCV Zoo, used by `clips.py` to frame a face. Fetched once from the OpenCV Zoo repository and checked against a checksum.
- Optional tools you install yourself: ffmpeg, whisper or mlx-whisper, yt-dlp, numpy, OpenCV, fonttools. Each has its own licence.
