#!/usr/bin/env python3
"""Extract sample PNG frames from a rendered MP4 for visual QA inspection."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

import srt


def _resolve_ffmpeg() -> str:
    venv_override = os.environ.get("PAPER_ANIMATOR_VENV")
    if venv_override:
        override_ffmpeg = Path(venv_override) / "bin" / "ffmpeg"
        if override_ffmpeg.exists():
            return str(override_ffmpeg)
    root_ffmpeg = Path(__file__).resolve().parent.parent / ".venv" / "bin" / "ffmpeg"
    if root_ffmpeg.exists():
        return str(root_ffmpeg)
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise RuntimeError("ffmpeg binary not found in .venv/bin/ffmpeg or PATH.")


def _beat_midpoints(srt_path: Path) -> list[tuple[str, float]]:
    subs = list(srt.parse(srt_path.read_text(encoding="utf-8")))
    return [
        (f"beat_{s.index:02d}", 0.5 * (s.start.total_seconds() + s.end.total_seconds()))
        for s in subs
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract PNG frames from rendered MP4.")
    parser.add_argument("mp4", help="Path to rendered MP4 video")
    parser.add_argument("--out", required=True, help="Output directory for PNGs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--srt", help="Extract midpoint frame for each SRT subtitle beat")
    group.add_argument("--interval", type=float, help="Extract one frame every N seconds")
    group.add_argument("--times", type=float, nargs="+", help="Explicit timestamps in seconds")
    args = parser.parse_args()

    ffmpeg = _resolve_ffmpeg()
    mp4_path = Path(args.mp4).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.srt:
        targets = _beat_midpoints(Path(args.srt).resolve())
        for label, ts in targets:
            out_png = out_dir / f"{label}_{ts:06.2f}s.png"
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(mp4_path), "-frames:v", "1", str(out_png)],
                check=True,
            )
            print(f"Saved {out_png}")
    elif args.interval:
        pattern = str(out_dir / "frame_%04d.png")
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp4_path), "-vf", f"fps=1/{args.interval}", pattern],
            check=True,
        )
        print(f"Saved interval frames in {out_dir}")
    else:
        for idx, ts in enumerate(args.times, start=1):
            out_png = out_dir / f"time_{idx:02d}_{ts:06.2f}s.png"
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(mp4_path), "-frames:v", "1", str(out_png)],
                check=True,
            )
            print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
