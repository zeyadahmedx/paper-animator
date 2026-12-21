"""Unit tests for scripts/extract_frames.py."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "extract_frames.py"
HAS_SRT = importlib.util.find_spec("srt") is not None


def _load_extract_frames_module():
    spec = importlib.util.spec_from_file_location("extract_frames_mod", SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_script(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(ROOT),
        text=True,
        capture_output=True,
        check=False,
    )


class ExtractFramesTests(unittest.TestCase):
    def test_cli_help_and_required_args(self) -> None:
        res_help = _run_script("--help")
        self.assertEqual(res_help.returncode, 0, msg=res_help.stderr)
        self.assertIn("--srt", res_help.stdout)
        self.assertIn("--interval", res_help.stdout)
        self.assertIn("--times", res_help.stdout)

        res_no_args = _run_script()
        self.assertNotEqual(res_no_args.returncode, 0)

        res_conflict = _run_script(
            "video.mp4", "--out", "/tmp/out", "--interval", "2.0", "--times", "1.0"
        )
        self.assertNotEqual(res_conflict.returncode, 0)

    def test_resolve_ffmpeg_prefers_venv_override(self) -> None:
        mod = _load_extract_frames_module()
        with tempfile.TemporaryDirectory() as tmp:
            fake_bin = Path(tmp) / "bin"
            fake_bin.mkdir(parents=True)
            fake_ffmpeg = fake_bin / "ffmpeg"
            fake_ffmpeg.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake_ffmpeg.chmod(0o755)
            with mock.patch.dict(os.environ, {"PAPER_ANIMATOR_VENV": tmp}):
                self.assertEqual(mod._resolve_ffmpeg(), str(fake_ffmpeg))

    @unittest.skipUnless(HAS_SRT, "srt module not installed")
    def test_beat_midpoints(self) -> None:
        mod = _load_extract_frames_module()
        sample_srt = (
            "1\n"
            "00:00:00,000 --> 00:00:04,000\n"
            "First beat.\n\n"
            "2\n"
            "00:00:04,500 --> 00:00:09,500\n"
            "Second beat.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            srt_path = Path(tmp) / "sample.srt"
            srt_path.write_text(sample_srt, encoding="utf-8")
            midpoints = mod._beat_midpoints(srt_path)
            self.assertEqual(midpoints, [("beat_01", 2.0), ("beat_02", 7.0)])


if __name__ == "__main__":
    unittest.main()
