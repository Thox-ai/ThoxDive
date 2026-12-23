#!/usr/bin/env python3
"""Cut the sessions recorded by record_scenes.sh into one video.

THOX tooling for the live harness. Each scene is a real, separate
session recording. Inside a scene the idle wait between the request and the
model's step is removed and marked with a short dissolve; scenes are joined
with a fade through black. No text is drawn on the picture.

Usage: cut_scenes.py <raw dir> <out.mp4> <fps> [scene ...]
Prints the start time of every kept segment in the output, for the captions
file, as: scene segment out_start out_end
"""
from __future__ import annotations

import subprocess
import sys

# scene -> list of (start, end) seconds kept from that scene's recording
SEGMENTS: dict[str, list[tuple[float, float]]] = {
    "page": [(0.5, 4.0), (18.9, 23.3), (60.3, 63.3)],
    "tab": [(0.5, 4.0), (13.6, 22.0)],
    "reload": [(0.5, 4.0), (14.7, 19.2), (61.3, 64.3)],
    "confirm": [(0.5, 4.0), (11.9, 26.0)],
    "close": [(0.5, 4.0), (14.9, 28.5)],
}
DISSOLVE = 0.4  # between kept segments of one scene
FADE = 0.35  # fade out and fade in around a scene change


def build(raw: str, out: str, fps: int, scenes: list[str], size: str | None) -> list[str]:
    inputs: list[str] = []
    parts: list[str] = []
    scene_labels: list[str] = []
    report: list[str] = []
    clock = 0.0
    for si, scene in enumerate(scenes):
        segs = SEGMENTS[scene]
        inputs += ["-i", f"{raw}/{scene}.mkv"]
        labels = []
        for gi, (a, b) in enumerate(segs):
            lab = f"s{si}g{gi}"
            scale = f",{size}" if size else ""
            parts.append(
                f"[{si}:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,"
                f"fps={fps}{scale},format=yuv420p,settb=AVTB[{lab}]"
            )
            labels.append((lab, b - a))
        cur, dur = labels[0]
        report.append(f"{scene} 0 {clock:.2f} {clock + labels[0][1] - DISSOLVE / 2:.2f}")
        for gi, (lab, d) in enumerate(labels[1:], start=1):
            nxt = f"s{si}x{gi}"
            off = dur - DISSOLVE
            parts.append(
                f"[{cur}][{lab}]xfade=transition=fade:duration={DISSOLVE}:offset={off:.3f}[{nxt}]"
            )
            report.append(f"{scene} {gi} {clock + off + DISSOLVE / 2:.2f} {clock + off + d:.2f}")
            cur, dur = nxt, dur + d - DISSOLVE
        fin = f"s{si}f"
        fades = []
        if si > 0:
            fades.append(f"fade=t=in:st=0:d={FADE}")
        if si < len(scenes) - 1:
            fades.append(f"fade=t=out:st={dur - FADE:.3f}:d={FADE}")
        parts.append(f"[{cur}]{','.join(fades) if fades else 'null'}[{fin}]")
        scene_labels.append(fin)
        clock += dur
    parts.append("".join(f"[{l}]" for l in scene_labels) + f"concat=n={len(scene_labels)}:v=1:a=0[v]")
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y", *inputs,
        "-filter_complex", ";".join(parts), "-map", "[v]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-an", out,
    ]
    subprocess.run(cmd, check=True)
    report.append(f"total {clock:.2f}")
    return report


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    raw, out, fps = sys.argv[1], sys.argv[2], int(sys.argv[3])
    rest = sys.argv[4:]
    size = None
    if rest and rest[0].startswith("size="):
        size = rest[0][5:]
        rest = rest[1:]
    scenes = rest or ["page", "tab", "reload", "confirm", "close"]
    for line in build(raw, out, fps, scenes, size):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
