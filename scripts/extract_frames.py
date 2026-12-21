#!/usr/bin/env python3
"""Extract sample PNG frames from a rendered MP4 for visual QA inspection."""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path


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
    """Parse an SRT file and return (label, midpoint_seconds) pairs for each cue."""
    try:
        import srt
    except ImportError as exc:
        raise RuntimeError(
            "The 'srt' package is required for --srt mode. Install it or run inside .venv."
        ) from exc

    content = srt_path.read_text(encoding="utf-8")
    subs = list(srt.parse(content))
    return [
        (f"beat_{s.index:02d}", 0.5 * (s.start.total_seconds() + s.end.total_seconds()))
        for s in subs
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract PNG frames from rendered MP4.")
    parser.add_argument("mp4", help="Path to rendered MP4 video")
    parser.add_argument("--out", required=True, help="Output directory for PNGs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--srt", help="Extract midpoint frame for each SRT subtitle beat")
    group.add_argument("--interval", type=float, help="Extract one frame every N seconds")
    group.add_argument("--times", type=float, nargs="+", help="Explicit timestamps in seconds")
    args = parser.parse_args(argv)

    mp4_path = Path(args.mp4).resolve()
    if not mp4_path.is_file():
        print(f"Error: Video file not found: {mp4_path}", file=sys.stderr)
        return 1

    if args.interval is not None:
        if not math.isfinite(args.interval) or args.interval <= 0:
            print(f"Error: --interval must be a positive number (got {args.interval}).", file=sys.stderr)
            return 1

    if args.times is not None:
        for ts in args.times:
            if not math.isfinite(ts) or ts < 0:
                print(f"Error: --times values must be non-negative numbers (got {ts}).", file=sys.stderr)
                return 1

    targets: list[tuple[str, float]] = []
    if args.srt:
        srt_path = Path(args.srt).resolve()
        if not srt_path.is_file():
            print(f"Error: SRT file not found: {srt_path}", file=sys.stderr)
            return 1
        try:
            targets = _beat_midpoints(srt_path)
        except Exception as exc:
            print(f"Error: Failed to parse SRT '{srt_path}': {exc}", file=sys.stderr)
            return 1
        if not targets:
            print(f"Error: SRT file contains no subtitle entries: {srt_path}", file=sys.stderr)
            return 1

    try:
        ffmpeg = _resolve_ffmpeg()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.srt:
        for label, ts in targets:
            out_png = out_dir / f"{label}_{ts:06.2f}s.png"
            subprocess.run(
                [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}", "-i", str(mp4_path), "-frames:v", "1", str(out_png)],
                check=True,
            )
            print(f"Saved {out_png}")
    elif args.interval is not None:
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
