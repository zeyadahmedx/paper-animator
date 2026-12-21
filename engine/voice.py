"""Kokoro-82M neural TTS synthesis and caching for paper-animator."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from engine.pronunciation import build_speech_plan, validate_tts_text

if TYPE_CHECKING:
    import numpy as np
    from kokoro_onnx import Kokoro

TARGET_SR = 24000
MAX_SPEED = 3.0
_SAFE_BEAT_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")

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
        beat_speed: float | None = None
        if isinstance(item, dict):
            beat_id = str(item["id"])
            caption = str(item.get("caption", ""))
            tts = str(item.get("tts", caption))
            silent_dur = float(item.get("silent_duration", 3.0))
            raw_speed = item.get("speed")
            if raw_speed is not None:
                beat_speed = float(raw_speed)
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
                "speed": beat_speed,
            }
        )
    return normalized


def list_voice_presets() -> dict[str, tuple[str, float]]:
    """Return a copy of available voice presets mapping name -> (voice_spec, default_speed)."""
    return dict(VOICE_PRESETS)


def validate_beats(raw_beats: list[Any]) -> list[str]:
    """Validate raw BEATS entries and return a list of human-readable issues."""
    issues: list[str] = []
    if not isinstance(raw_beats, (list, tuple)) or len(raw_beats) == 0:
        return ["BEATS must be a non-empty list."]

    seen_ids: set[str] = set()
    for idx, item in enumerate(raw_beats, start=1):
        try:
            beat = normalize_beats([item])[0]
        except (KeyError, TypeError, ValueError) as exc:
            issues.append(f"Beat #{idx}: invalid entry ({exc}).")
            continue

        beat_id = beat["id"].strip()
        label = beat_id if beat_id else f"#{idx}"
        if not beat_id or beat_id in {".", ".."} or not _SAFE_BEAT_ID_RE.match(beat_id):
            issues.append(
                f"Beat #{idx} ({beat['id']!r}): id must be non-empty and contain only [A-Za-z0-9._-]."
            )
        elif beat_id in seen_ids:
            issues.append(f"Beat #{idx} ({beat_id!r}): duplicate beat id.")
        else:
            seen_ids.add(beat_id)

        silent_dur = beat["silent_duration"]
        if not math.isfinite(silent_dur) or silent_dur <= 0.0:
            issues.append(f"Beat {label}: silent_duration must be a finite number > 0 (got {silent_dur}).")

        beat_speed = beat.get("speed")
        if beat_speed is not None and (
            not math.isfinite(beat_speed) or beat_speed <= 0.0 or beat_speed > MAX_SPEED
        ):
            issues.append(
                f"Beat {label}: speed must be finite and in (0, {MAX_SPEED:.1f}] (got {beat_speed})."
            )

        for warning in validate_tts_text(beat["tts"]):
            issues.append(f"Beat {label}: {warning}")

    return issues


def parse_voice_spec(spec: str) -> list[tuple[str, float]]:
    """Parse 'voice_a:0.65,voice_b:0.35' into normalized (name, weight) pairs."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError("Voice spec must be a non-empty string.")
    parts: list[tuple[str, float]] = []
    for chunk in spec.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" in chunk:
            name, raw_w = chunk.split(":", 1)
            name = name.strip()
            raw_w = raw_w.strip()
            if not name:
                raise ValueError(f"Empty voice name in voice spec: {spec!r}")
            try:
                weight = float(raw_w)
            except ValueError as exc:
                raise ValueError(f"Invalid weight {raw_w!r} for voice {name!r} in {spec!r}") from exc
            if not math.isfinite(weight) or weight < 0.0:
                raise ValueError(f"Voice weight must be finite and >= 0 for {name!r} in {spec!r}")
            parts.append((name, weight))
        else:
            parts.append((chunk, 1.0))
    if not parts:
        raise ValueError(f"Voice spec contains no voices: {spec!r}")
    total = sum(w for _, w in parts)
    if total <= 0.0:
        raise ValueError(f"Voice weights must sum to > 0: {spec!r}")
    return [(name, w / total) for name, w in parts]


def resolve_voice_style(kokoro: Kokoro, spec: str) -> np.ndarray:
    """Resolve a single or blended Kokoro voice style tensor."""
    import numpy as np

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
    import numpy as np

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
    if voice_spec:
        parse_voice_spec(voice_spec)
        resolved_spec = voice_spec
    else:
        resolved_spec = default_spec
    if speed is not None:
        resolved_speed = float(speed)
        if not math.isfinite(resolved_speed) or resolved_speed <= 0.0 or resolved_speed > MAX_SPEED:
            raise ValueError(f"Speed must be finite and in (0, {MAX_SPEED:.1f}] (got {speed}).")
    else:
        resolved_speed = default_speed
    lang = "en-gb" if preset_key.startswith("british-") else "en-us"
    return resolved_spec, resolved_speed, lang


def synthesize_plan(
    kokoro: Kokoro,
    plan: list[tuple[str, str | float]],
    voice_style: np.ndarray,
    speed: float,
    lang: str,
) -> tuple[np.ndarray, int]:
    """Synthesize a speech plan of ('ipa', str) and ('pause', float) segments."""
    import numpy as np

    chunks: list[np.ndarray] = []
    sr = TARGET_SR
    for kind, val in plan:
        if kind == "pause":
            n_samples = int(round(float(val) * sr))
            if n_samples > 0:
                chunks.append(np.zeros(n_samples, dtype=np.float32))
        else:
            samples, sr = kokoro.create(
                str(val),
                voice=voice_style,
                speed=speed,
                lang=lang,
                is_phonemes=True,
            )
            chunks.append(np.asarray(samples, dtype=np.float32).flatten())
    if not chunks:
        return np.zeros(0, dtype=np.float32), sr
    return np.concatenate(chunks), sr


def _format_plan(plan: list[tuple[str, str | float]]) -> str:
    return " ".join(
        f"[pause:{float(val):.2f}s]" if kind == "pause" else str(val)
        for kind, val in plan
    )


def synthesize_beats(
    raw_beats: list[Any],
    out_dir: Path,
    models_dir: Path,
    preset: str | None = None,
    voice_spec: str | None = None,
    speed: float | None = None,
    force: bool = False,
    pronunciations: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Synthesize cached 24 kHz WAV clips and write manifest.json."""
    import soundfile as sf
    from kokoro_onnx import Kokoro
    from kokoro_onnx.tokenizer import Tokenizer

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

    tok = Tokenizer()
    kokoro: Kokoro | None = None
    voice_style: np.ndarray | None = None
    entries: list[dict[str, Any]] = []

    for idx, beat in enumerate(beats, start=1):
        beat_id = beat["id"]
        wav_path = out_dir / f"{beat_id}.wav"
        beat_speed = float(beat["speed"]) if beat.get("speed") is not None else resolved_speed
        plan = build_speech_plan(
            beat["tts"],
            tokenizer=tok,
            lang=lang,
            pronunciations=pronunciations,
        )
        plan_json = json.dumps(plan, ensure_ascii=False)
        digest = hashlib.sha256(
            f"{plan_json}|{resolved_spec}|{beat_speed:.3f}|{lang}".encode("utf-8")
        ).hexdigest()

        prev = old_entries.get(beat_id)
        if not force and prev and prev.get("sha256") == digest and wav_path.exists():
            dur = float(prev["duration"])
            status = "cached"
        else:
            if kokoro is None:
                kokoro = Kokoro(str(onnx_path), str(voices_path))
                voice_style = resolve_voice_style(kokoro, resolved_spec)
            samples, sr = synthesize_plan(
                kokoro,
                plan=plan,
                voice_style=voice_style,
                speed=beat_speed,
                lang=lang,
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
                "phonemes": _format_plan(plan),
                "speed": beat_speed,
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


def say_text(
    text: str,
    models_dir: Path,
    preset: str | None = None,
    voice_spec: str | None = None,
    speed: float | None = None,
    phonemes_only: bool = False,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Phonemize and optionally synthesize a single utterance for quick auditioning."""
    import soundfile as sf
    from kokoro_onnx import Kokoro
    from kokoro_onnx.tokenizer import Tokenizer

    resolved_spec, resolved_speed, lang = resolve_voice_settings(preset, voice_spec, speed)
    tok = Tokenizer()
    plan = build_speech_plan(text, tokenizer=tok, lang=lang)
    phonemes_str = _format_plan(plan)
    print(f"Phonemes ({lang}): {phonemes_str}")

    if phonemes_only:
        return {"phonemes": phonemes_str, "plan": plan}

    onnx_path = models_dir / "kokoro-v1.0.onnx"
    voices_path = models_dir / "voices-v1.0.bin"
    if not onnx_path.exists() or not voices_path.exists():
        raise FileNotFoundError(
            f"Kokoro model files not found in {models_dir}. Run ./animator init first."
        )

    target = (out_path or Path("/tmp/paper_animator_say.wav")).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(onnx_path), str(voices_path))
    voice_style = resolve_voice_style(kokoro, resolved_spec)
    samples, sr = synthesize_plan(
        kokoro,
        plan=plan,
        voice_style=voice_style,
        speed=resolved_speed,
        lang=lang,
    )
    cleaned = condition_audio(samples, sr)
    sf.write(str(target), cleaned, sr, subtype="PCM_16")
    dur = float(len(cleaned) / sr)
    print(f"Saved: {target} ({dur:.2f}s)")
    return {"phonemes": phonemes_str, "plan": plan, "wav": str(target), "duration": dur}


def _load_script_and_run() -> None:
    parser = argparse.ArgumentParser(description="Synthesize project narration with Kokoro-82M.")
    parser.add_argument("--script", default=None, help="Path to narration_script.py")
    parser.add_argument("--out-dir", default=None, help="Output directory for WAVs and manifest.json")
    parser.add_argument("--models-dir", required=True, help="Directory with kokoro-v1.0.onnx and voices-v1.0.bin")
    parser.add_argument("--voice", default=DEFAULT_PRESET, help=f"Voice preset ({', '.join(VOICE_PRESETS)})")
    parser.add_argument("--voice-spec", default=None, help="Override raw Kokoro voice spec")
    parser.add_argument("--speed", type=float, default=None, help="Override speech speed")
    parser.add_argument("--force", action="store_true", help="Re-synthesize all beats")
    parser.add_argument("--say", default=None, help="Audition a single text string")
    parser.add_argument("--phonemes-only", action="store_true", help="Print resolved IPA phonemes without audio")
    parser.add_argument("--out", default=None, help="Output WAV path for --say mode")
    args = parser.parse_args()

    if args.say is not None:
        say_text(
            text=args.say,
            models_dir=Path(args.models_dir).resolve(),
            preset=args.voice,
            voice_spec=args.voice_spec,
            speed=args.speed,
            phonemes_only=args.phonemes_only,
            out_path=Path(args.out) if args.out else None,
        )
        return

    if not args.script or not args.out_dir:
        parser.error("--script and --out-dir are required unless --say is used.")

    script_path = Path(args.script).resolve()
    spec = importlib.util.spec_from_file_location("narration_script", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not import narration script: {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    beats = getattr(mod, "BEATS", None)
    if not beats:
        raise ValueError(f"{script_path} must define a non-empty BEATS list.")
    pronunciations = getattr(mod, "PRONUNCIATIONS", None)

    manifest = synthesize_beats(
        raw_beats=beats,
        out_dir=Path(args.out_dir).resolve(),
        models_dir=Path(args.models_dir).resolve(),
        preset=args.voice,
        voice_spec=args.voice_spec,
        speed=args.speed,
        force=args.force,
        pronunciations=pronunciations,
    )
    total = sum(float(b["duration"]) for b in manifest["beats"])
    print(f"Total voiced audio across {len(manifest['beats'])} beats: {total:.1f}s")


if __name__ == "__main__":
    _load_script_and_run()
