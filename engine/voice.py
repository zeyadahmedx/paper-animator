"""Kokoro-82M neural TTS synthesis and caching for paper-animator."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

TARGET_SR = 24000

VOICE_PRESETS: dict[str, tuple[str, float]] = {
    "male": ("am_michael:0.70,am_echo:0.30", 0.95),
    "male-energetic": ("am_puck", 0.92),
    "male-deep": ("am_michael:0.65,am_fenrir:0.35", 0.95),
    "female": ("af_heart:0.65,af_bella:0.35", 0.95),
    "british-male": ("bm_george", 0.94),
    "british-female": ("bf_emma", 0.95),
}

DEFAULT_PRESET = "male"


def normalize_beats(raw_beats: list[Any]) -> list[dict[str, Any]]:
    """Normalize tuple or dict beat entries into a uniform list of dicts."""
    normalized: list[dict[str, Any]] = []
    for item in raw_beats:
        if isinstance(item, dict):
            beat_id = str(item["id"])
            caption = str(item.get("caption", ""))
            tts = str(item.get("tts", caption))
            silent_dur = float(item.get("silent_duration", 3.0))
        elif isinstance(item, (tuple, list)):
            if len(item) == 4:
                beat_id, caption, tts, silent_dur = item
            elif len(item) == 3:
                beat_id, caption, tts = item
                silent_dur = 3.0
            elif len(item) == 2:
                beat_id, caption = item
                tts = caption
                silent_dur = 3.0
            else:
                raise ValueError(f"Unsupported beat tuple length: {len(item)}")
        else:
            raise TypeError(f"Unsupported beat entry type: {type(item)}")
        normalized.append(
            {
                "id": str(beat_id),
                "caption": str(caption),
                "tts": str(tts),
                "silent_duration": float(silent_dur),
            }
        )
    return normalized


def parse_voice_spec(spec: str) -> list[tuple[str, float]]:
    """Parse 'voice_a:0.65,voice_b:0.35' into normalized (name, weight) pairs."""
    parts: list[tuple[str, float]] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" in chunk:
            name, raw_w = chunk.split(":", 1)
            parts.append((name.strip(), float(raw_w)))
        else:
            parts.append((chunk, 1.0))
    total = sum(w for _, w in parts)
    if total <= 0:
        raise ValueError(f"Voice weights must sum to > 0: {spec}")
    return [(name, w / total) for name, w in parts]


def resolve_voice_style(kokoro: Kokoro, spec: str) -> np.ndarray:
    """Resolve a single or blended Kokoro voice style tensor."""
    parts = parse_voice_spec(spec)
    styles = [(kokoro.get_voice_style(name), w) for name, w in parts]
    min_len = min(s.shape[0] for s, _ in styles)
    blend = np.zeros_like(styles[0][0][:min_len], dtype=np.float32)
    for style, weight in styles:
        blend += np.float32(weight) * style[:min_len]
    return blend


def condition_audio(
    audio: np.ndarray,
    sr: int,
    pad_head_s: float = 0.14,
    pad_tail_s: float = 0.18,
    peak: float = 0.92,
) -> np.ndarray:
    """Apply smooth onset ramp, peak normalization, and head/tail padding."""
    y = np.asarray(audio, dtype=np.float32).flatten()
    if y.size == 0:
        return y
    fade_samples = min(int(0.02 * sr), y.size)
    if fade_samples > 0:
        y[:fade_samples] *= np.linspace(0.0, 1.0, fade_samples, dtype=np.float32)
    max_amp = float(np.max(np.abs(y)))
    if max_amp > 1e-6:
        y = y * (peak / max_amp)
    head = np.zeros(int(round(pad_head_s * sr)), dtype=np.float32)
    tail = np.zeros(int(round(pad_tail_s * sr)), dtype=np.float32)
    return np.concatenate([head, y, tail])


def resolve_voice_settings(
    preset: str | None = None,
    voice_spec: str | None = None,
    speed: float | None = None,
) -> tuple[str, float, str]:
    """Return (resolved_spec, resolved_speed, lang) from preset or explicit overrides."""
    preset_key = (preset or DEFAULT_PRESET).strip().lower()
    if preset_key not in VOICE_PRESETS:
        valid = ", ".join(sorted(VOICE_PRESETS))
        raise ValueError(f"Unknown voice preset '{preset_key}'. Valid presets: {valid}")
    default_spec, default_speed = VOICE_PRESETS[preset_key]
    resolved_spec = voice_spec if voice_spec else default_spec
    resolved_speed = float(speed) if speed is not None else default_speed
    lang = "en-gb" if preset_key.startswith("british-") else "en-us"
    return resolved_spec, resolved_speed, lang


def synthesize_beats(
    raw_beats: list[Any],
    out_dir: Path,
    models_dir: Path,
    preset: str | None = None,
    voice_spec: str | None = None,
    speed: float | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Synthesize cached 24 kHz WAV clips and write manifest.json."""
    onnx_path = models_dir / "kokoro-v1.0.onnx"
    voices_path = models_dir / "voices-v1.0.bin"
    if not onnx_path.exists() or not voices_path.exists():
        raise FileNotFoundError(
            f"Kokoro model files not found in {models_dir}. Run ./animator init first."
        )

    beats = normalize_beats(raw_beats)
    resolved_spec, resolved_speed, lang = resolve_voice_settings(preset, voice_spec, speed)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "manifest.json"

    old_entries: dict[str, dict[str, Any]] = {}
    if manifest_path.exists() and not force:
        try:
            old_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            old_entries = {e["id"]: e for e in old_data.get("beats", [])}
        except (json.JSONDecodeError, KeyError):
            old_entries = {}

    kokoro: Kokoro | None = None
    voice_style: np.ndarray | None = None
    entries: list[dict[str, Any]] = []

    for idx, beat in enumerate(beats, start=1):
        beat_id = beat["id"]
        wav_path = out_dir / f"{beat_id}.wav"
        digest = hashlib.sha256(
            f"{beat['tts']}|{resolved_spec}|{resolved_speed:.3f}|{lang}".encode("utf-8")
        ).hexdigest()

        prev = old_entries.get(beat_id)
        if not force and prev and prev.get("sha256") == digest and wav_path.exists():
            dur = float(prev["duration"])
            status = "cached"
        else:
            if kokoro is None:
                kokoro = Kokoro(str(onnx_path), str(voices_path))
                voice_style = resolve_voice_style(kokoro, resolved_spec)
            samples, sr = kokoro.create(
                beat["tts"], voice=voice_style, speed=resolved_speed, lang=lang
            )
            cleaned = condition_audio(samples, sr)
            sf.write(str(wav_path), cleaned, sr, subtype="PCM_16")
            dur = float(len(cleaned) / sr)
            status = "rendered"

        print(f"[{idx:02d}/{len(beats):02d}] {beat_id:<24} {dur:5.2f}s ({status})")
        entries.append(
            {
                "id": beat_id,
                "caption": beat["caption"],
                "tts": beat["tts"],
                "wav": str(wav_path.resolve()),
                "duration": dur,
                "sha256": digest,
            }
        )

    manifest = {
        "preset": preset or DEFAULT_PRESET,
        "voice": resolved_spec,
        "speed": resolved_speed,
        "lang": lang,
        "beats": entries,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def _load_script_and_run() -> None:
    parser = argparse.ArgumentParser(description="Synthesize project narration with Kokoro-82M.")
    parser.add_argument("--script", required=True, help="Path to narration_script.py")
    parser.add_argument("--out-dir", required=True, help="Output directory for WAVs and manifest.json")
    parser.add_argument("--models-dir", required=True, help="Directory with kokoro-v1.0.onnx and voices-v1.0.bin")
    parser.add_argument("--voice", default=DEFAULT_PRESET, help=f"Voice preset ({', '.join(VOICE_PRESETS)})")
    parser.add_argument("--voice-spec", default=None, help="Override raw Kokoro voice spec")
    parser.add_argument("--speed", type=float, default=None, help="Override speech speed")
    parser.add_argument("--force", action="store_true", help="Re-synthesize all beats")
    args = parser.parse_args()

    script_path = Path(args.script).resolve()
    spec = importlib.util.spec_from_file_location("narration_script", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not import narration script: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    beats = getattr(mod, "BEATS", None)
    if not beats:
        raise ValueError(f"{script_path} must define a non-empty BEATS list.")

    manifest = synthesize_beats(
        raw_beats=beats,
        out_dir=Path(args.out_dir).resolve(),
        models_dir=Path(args.models_dir).resolve(),
        preset=args.voice,
        voice_spec=args.voice_spec,
        speed=args.speed,
        force=args.force,
    )
    total = sum(float(b["duration"]) for b in manifest["beats"])
    print(f"Total voiced audio across {len(manifest['beats'])} beats: {total:.1f}s")


if __name__ == "__main__":
    _load_script_and_run()
