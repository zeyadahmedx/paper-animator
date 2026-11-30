"""Manim base Scene subclass supporting dual silent and voiced rendering."""

from __future__ import annotations

import importlib.util
import json
import os
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Iterator

import srt
from manim import FadeOut, Group, Scene, config

from engine.primitives import BG_COLOR
from engine.voice import normalize_beats


def _load_beats_map(script_path: Path) -> dict[str, dict[str, object]]:
    """Load BEATS from a project narration_script.py file if present."""
    if not script_path.exists():
        return {}
    spec = importlib.util.spec_from_file_location("_project_narration_script", script_path)
    if spec is None or spec.loader is None:
        return {}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    raw = getattr(mod, "BEATS", [])
    return {item["id"]: item for item in normalize_beats(raw)}


class _SpeakContext:
    """Context yielded by PaperScene.speak with beat timing details."""

    def __init__(self, target_duration: float, voiced: bool, caption: str) -> None:
        self.duration = target_duration
        self.voiced = voiced
        self.caption = caption


class PaperScene(Scene):
    """Base Scene with synced Kokoro voiceover, SRT export, and silent fallback."""

    def setup(self) -> None:
        super().setup()
        self.camera.background_color = BG_COLOR
        self._srt_records: list[tuple[float, float, str]] = []
        self._manifest: dict[str, dict[str, object]] = {}

        manifest_env = os.environ.get("PAPER_ANIMATOR_MANIFEST", "").strip()
        if manifest_env:
            manifest_path = Path(manifest_env)
            if manifest_path.exists():
                payload = json.loads(manifest_path.read_text(encoding="utf-8"))
                self._manifest = {
                    entry["id"]: entry for entry in payload.get("beats", [])
                }

        script_env = os.environ.get("PAPER_ANIMATOR_SCRIPT", "").strip()
        if script_env:
            self._beats_meta = _load_beats_map(Path(script_env))
        else:
            # Allow raw `manim -ql animation.py MainScene` inside a project dir
            local_script = Path.cwd() / "narration_script.py"
            self._beats_meta = _load_beats_map(local_script)

    @property
    def is_voiced(self) -> bool:
        return bool(self._manifest)

    @contextmanager
    def speak(
        self,
        beat_id: str,
        fallback_duration: float | None = None,
        post_hold: float = 0.35,
    ) -> Iterator[_SpeakContext]:
        """Play audio for `beat_id` (if voiced) and pad animations to beat duration."""
        entry = self._manifest.get(beat_id)
        meta = self._beats_meta.get(beat_id, {})

        if entry is not None:
            clip_dur = float(entry["duration"])
            caption = str(entry.get("caption", meta.get("caption", "")))
            voiced = True
        else:
            clip_dur = float(
                fallback_duration
                if fallback_duration is not None
                else meta.get("silent_duration", 3.0)
            )
            caption = str(meta.get("caption", ""))
            voiced = False

        t0 = float(self.renderer.time)
        if voiced and entry is not None:
            # Call file_writer directly so cached preceding FadeOuts do not drop audio.
            self.renderer.file_writer.add_sound(str(entry["wav"]), time=t0)

        ctx = _SpeakContext(target_duration=clip_dur, voiced=voiced, caption=caption)
        yield ctx

        target_end = t0 + clip_dur + post_hold
        elapsed_end = float(self.renderer.time)
        remaining = target_end - elapsed_end
        min_step = 1.0 / float(config.frame_rate)
        if remaining >= min_step:
            self.wait(remaining)

        if caption:
            self._srt_records.append((t0, t0 + clip_dur, caption))

    def clear_all(self, run_time: float = 0.45) -> None:
        """Fade out all visible mobjects between scenes."""
        if self.mobjects:
            self.play(FadeOut(Group(*self.mobjects)), run_time=run_time)

    def tear_down(self) -> None:
        super().tear_down()
        if not self._srt_records:
            return
        srt_out = os.environ.get("PAPER_ANIMATOR_SRT_OUT", "").strip()
        if not srt_out:
            return
        out_path = Path(srt_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        subtitles = [
            srt.Subtitle(
                index=idx,
                start=timedelta(seconds=s),
                end=timedelta(seconds=e),
                content=txt,
            )
            for idx, (s, e, txt) in enumerate(self._srt_records, start=1)
        ]
        out_path.write_text(srt.compose(subtitles), encoding="utf-8")
