"""CLI smoke and error-handling tests for ./animator."""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANIMATOR = ROOT / "animator"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PAPER_ANIMATOR_NO_UPDATE_CHECK"] = "1"
    return subprocess.run(
        [str(ANIMATOR), *args],
        cwd=str(ROOT),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class AnimatorCliTests(unittest.TestCase):
    def test_help_and_no_args(self) -> None:
        for args in [(), ("help",), ("--help",), ("-h",)]:
            with self.subTest(args=args):
                res = _run_cli(*args)
                self.assertEqual(res.returncode, 0, msg=res.stderr)
                self.assertIn("paper-animator CLI", res.stdout)
                self.assertIn("build <project>", res.stdout)
                self.assertIn("voices", res.stdout)

    def test_version(self) -> None:
        expected_ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip().lstrip("v")
        for flag in ("version", "--version", "-v"):
            with self.subTest(flag=flag):
                res = _run_cli(flag)
                self.assertEqual(res.returncode, 0, msg=res.stderr)
                self.assertIn(f"paper-animator v{expected_ver}", res.stdout)

    def test_voices(self) -> None:
        res = _run_cli("voices")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        for preset in ("male", "male-energetic", "male-deep", "female", "british-male", "british-female"):
            self.assertIn(preset, res.stdout)

    def test_list_includes_bundled_demos(self) -> None:
        res = _run_cli("list")
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self.assertIn("PROJECT", res.stdout)
        self.assertIn("example-demo", res.stdout)
        self.assertIn("attention-demo", res.stdout)

    def test_new_rejects_invalid_names_and_missing_arg(self) -> None:
        res_empty = _run_cli("new")
        self.assertEqual(res_empty.returncode, 1)
        self.assertIn("Usage:", res_empty.stderr)

        for bad in ("../escape", "-leading-dash", "has space", "a/b"):
            with self.subTest(bad=bad):
                res = _run_cli("new", bad)
                self.assertEqual(res.returncode, 1)
                self.assertIn("Invalid project name", res.stderr)

        res_help = _run_cli("new", "--help")
        self.assertEqual(res_help.returncode, 0)
        self.assertIn("context/<project>/", res_help.stdout)

    def test_unknown_command_exits_1(self) -> None:
        res = _run_cli("definitely-not-a-command")
        self.assertEqual(res.returncode, 1)
        self.assertIn("Unknown command", res.stderr)

    def test_build_error_cases_and_help(self) -> None:
        res_help = _run_cli("build", "--help")
        self.assertEqual(res_help.returncode, 0)
        self.assertIn("--draft", res_help.stdout)

        res_no_args = _run_cli("build")
        self.assertEqual(res_no_args.returncode, 1)

        res_flag_first = _run_cli("build", "--draft")
        self.assertEqual(res_flag_first.returncode, 1)
        self.assertIn("Expected <project>", res_flag_first.stderr)

        res_missing = _run_cli("build", "no-such-project-xyz")
        self.assertNotEqual(res_missing.returncode, 0)

    def test_say_and_frames_and_update_help_and_errors(self) -> None:
        res_say_empty = _run_cli("say")
        self.assertEqual(res_say_empty.returncode, 1)
        self.assertIn("./animator say", res_say_empty.stderr)

        res_say_help = _run_cli("say", "--help")
        self.assertEqual(res_say_help.returncode, 0)
        self.assertIn("--phonemes-only", res_say_help.stdout)

        res_frames_empty = _run_cli("frames")
        self.assertEqual(res_frames_empty.returncode, 1)

        res_frames_help = _run_cli("frames", "--help")
        self.assertEqual(res_frames_help.returncode, 0)
        self.assertIn("--interval", res_frames_help.stdout)

        res_update_help = _run_cli("update", "--help")
        self.assertEqual(res_update_help.returncode, 0)
        self.assertIn("--check", res_update_help.stdout)

    def test_validate_and_check(self) -> None:
        res_help = _run_cli("validate", "--help")
        self.assertEqual(res_help.returncode, 0, msg=res_help.stderr)
        self.assertIn("validate", res_help.stdout)

        res_example = _run_cli("validate", "example-demo")
        self.assertEqual(res_example.returncode, 0, msg=res_example.stderr)

        res_attention = _run_cli("check", "attention-demo")
        self.assertEqual(res_attention.returncode, 0, msg=res_attention.stderr)

        for bad in ("no-such-project-xyz", "../escape"):
            with self.subTest(bad=bad):
                res_bad = _run_cli("validate", bad)
                self.assertEqual(res_bad.returncode, 1, msg=res_bad.stdout + res_bad.stderr)


if __name__ == "__main__":
    unittest.main()
