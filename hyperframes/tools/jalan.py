"""Driving montage (no text, music only): AI highway clips cut on the beat + cinematic music.

    python3 tools/jalan.py videos/jalan_x50.json

Config: {"src": "x50jalan", "clips": ["c01.mp4", ...], "beats_per_clip": 10, "speed": 0.92,
         "out": "renders/NAME.mp4"}
Every clip is slowed slightly (cinematic), cropped to 1080x1920 and cut to a whole number of
beats so each cut lands on the music. Audio is the synthesised cinema bed from tools/music.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HF = Path(__file__).resolve().parents[1]
ROOT = HF.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HF / "tools"))
import audio as A  # noqa: E402
import music as M  # noqa: E402

W, H, FPS = 1080, 1920, 30
BEAT = 60 / 118
SR = A.SR


def run(cmd):
    subprocess.run(cmd, check=True)


def main(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text())
    src = ROOT / "photos" / cfg["src"]
    clips = cfg["clips"]
    seg = cfg.get("beats_per_clip", 10) * BEAT
    speed = cfg.get("speed", 0.92)
    total = seg * len(clips)
    tmp = HF / ".jalan_tmp"
    tmp.mkdir(exist_ok=True)

    parts = []
    for i, c in enumerate(clips):
        out = tmp / f"p{i:02d}.mp4"
        vf = (f"setpts=PTS/{speed},fps={FPS},scale={round(W*1.06)}:{round(H*1.06)}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},eq=contrast=1.04:saturation=1.06,"
              f"tpad=stop_mode=clone:stop_duration=1")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src / c), "-an", "-vf", vf,
             "-t", f"{seg:.4f}", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
             "-pix_fmt", "yuv420p", str(out)])
        parts.append(out)

    # music: quiet intro, lift after two clips, final hit near the end
    scenes = [{"start": 0.0}, {"start": seg}, {"start": 2 * seg},
              {"start": total - 2 * seg, "words": [{"t1": total - 1.2}]}]
    mus = M.cinema(total, scenes, BEAT)
    n = int(total * SR)
    mix = mus[:, :n] * 0.8
    fx = np.zeros(mix.shape[1])
    for i in range(1, len(clips)):
        A.place(fx, A.whoosh(0.45, True), i * seg - 0.22, 0.22)
    mix = mix + np.stack([fx, fx])
    fi, fo = int(0.6 * SR), int(1.8 * SR)
    mix[:, :fi] *= np.linspace(0, 1, fi)
    mix[:, -fo:] *= np.linspace(1, 0, fo) ** 1.5
    mix /= np.abs(mix).max() + 1e-9
    raw = tmp / "mix.f32"
    mix.T.astype(np.float32).tofile(raw)
    wav = tmp / "mix.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", str(wav)])

    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = HF / cfg["out"]
    out.parent.mkdir(exist_ok=True)
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
         "-vf", f"fade=t=in:st=0:d=0.5,fade=t=out:st={total - 0.8:.3f}:d=0.8",
         "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    print(out, f"{total:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1])
