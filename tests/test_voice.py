"""Unit tests for pure helper functions in engine.voice."""

from __future__ import annotations

import importlib.util
import unittest

HAS_NUMPY = importlib.util.find_spec("numpy") is not None

_VOICE_IMPORT_ERROR: Exception | None = None
try:
    from engine import voice as voice_mod
except ModuleNotFoundError as exc:
    voice_mod = None  # type: ignore[assignment]
    _VOICE_IMPORT_ERROR = exc


def _skip_if_voice_unavailable() -> str | None:
    if _VOICE_IMPORT_ERROR is not None:
        return f"engine.voice cannot import in this environment: {_VOICE_IMPORT_ERROR}"
    return None


class NormalizeBeatsTests(unittest.TestCase):
    def setUp(self) -> None:
        reason = _skip_if_voice_unavailable()
        if reason:
            self.skipTest(reason)

    def test_tuple_lengths_2_3_4(self) -> None:
        raw = [
            ("b1", "First caption"),
            ("b2", "Second caption", "Second TTS"),
            ("b3", "Third caption", "Third TTS", 4.5),
        ]
        beats = voice_mod.normalize_beats(raw)
        self.assertEqual(len(beats), 3)

        self.assertEqual(beats[0]["id"], "b1")
        self.assertEqual(beats[0]["caption"], "First caption")
        self.assertEqual(beats[0]["tts"], "First caption")
        self.assertEqual(beats[0]["silent_duration"], 3.0)
        self.assertIsNone(beats[0]["speed"])

        self.assertEqual(beats[1]["tts"], "Second TTS")
        self.assertEqual(beats[1]["silent_duration"], 3.0)

        self.assertEqual(beats[2]["silent_duration"], 4.5)
        self.assertIsNone(beats[2]["speed"])

    def test_dict_format_and_optional_speed(self) -> None:
        raw = [
            {
                "id": "01_intro",
                "caption": "Caption text",
                "tts": "Spoken text [pause:0.35] more.",
                "silent_duration": 5.2,
                "speed": 0.91,
            },
            {"id": "02_default", "caption": "Only caption"},
        ]
        beats = voice_mod.normalize_beats(raw)
        self.assertEqual(beats[0]["id"], "01_intro")
        self.assertEqual(beats[0]["tts"], "Spoken text [pause:0.35] more.")
        self.assertAlmostEqual(beats[0]["silent_duration"], 5.2)
        self.assertAlmostEqual(beats[0]["speed"], 0.91)

        self.assertEqual(beats[1]["tts"], "Only caption")
        self.assertAlmostEqual(beats[1]["silent_duration"], 3.0)
        self.assertIsNone(beats[1]["speed"])

    def test_invalid_tuple_length_raises(self) -> None:
        with self.assertRaises(ValueError):
            voice_mod.normalize_beats([("only_one",)])
        with self.assertRaises(ValueError):
            voice_mod.normalize_beats([("a", "b", "c", 1.0, "extra")])

    def test_invalid_entry_type_raises(self) -> None:
        with self.assertRaises(TypeError):
            voice_mod.normalize_beats(["not-a-beat"])


class VoiceSpecAndSettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        reason = _skip_if_voice_unavailable()
        if reason:
            self.skipTest(reason)

    def test_parse_voice_spec_single(self) -> None:
        self.assertEqual(voice_mod.parse_voice_spec("am_puck"), [("am_puck", 1.0)])

    def test_parse_voice_spec_weighted_blend_normalizes(self) -> None:
        parsed = voice_mod.parse_voice_spec("am_michael:2.0, am_echo:1.0")
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0][0], "am_michael")
        self.assertEqual(parsed[1][0], "am_echo")
        self.assertAlmostEqual(parsed[0][1], 2.0 / 3.0)
        self.assertAlmostEqual(parsed[1][1], 1.0 / 3.0)

    def test_parse_voice_spec_zero_sum_raises(self) -> None:
        with self.assertRaises(ValueError):
            voice_mod.parse_voice_spec("am_michael:0,am_echo:0")

    def test_parse_voice_spec_empty_raises(self) -> None:
        with self.assertRaises(ValueError):
            voice_mod.parse_voice_spec("   ")

    def test_resolve_voice_settings_presets_and_overrides(self) -> None:
        spec, speed, lang = voice_mod.resolve_voice_settings()
        self.assertEqual(spec, voice_mod.VOICE_PRESETS[voice_mod.DEFAULT_PRESET][0])
        self.assertAlmostEqual(speed, voice_mod.VOICE_PRESETS[voice_mod.DEFAULT_PRESET][1])
        self.assertEqual(lang, "en-us")

        gb_spec, gb_speed, gb_lang = voice_mod.resolve_voice_settings("british-female")
        self.assertEqual(gb_spec, "bf_emma")
        self.assertAlmostEqual(gb_speed, 0.95)
        self.assertEqual(gb_lang, "en-gb")

        ov_spec, ov_speed, ov_lang = voice_mod.resolve_voice_settings(
            preset="male",
            voice_spec="af_bella",
            speed=1.05,
        )
        self.assertEqual(ov_spec, "af_bella")
        self.assertAlmostEqual(ov_speed, 1.05)
        self.assertEqual(ov_lang, "en-us")

    def test_resolve_voice_settings_unknown_preset_raises(self) -> None:
        with self.assertRaises(ValueError):
            voice_mod.resolve_voice_settings("unknown-voice")


@unittest.skipUnless(HAS_NUMPY, "numpy not installed")
class ConditionAudioTests(unittest.TestCase):
    def setUp(self) -> None:
        reason = _skip_if_voice_unavailable()
        if reason:
            self.skipTest(reason)

    def test_condition_audio_empty_array(self) -> None:
        import numpy as np

        empty = np.zeros(0, dtype=np.float32)
        out = voice_mod.condition_audio(empty, sr=24000)
        self.assertEqual(out.size, 0)

    def test_condition_audio_pads_fades_and_normalizes(self) -> None:
        import numpy as np

        sr = 1000
        raw = np.full(100, 0.5, dtype=np.float32)
        out = voice_mod.condition_audio(
            raw, sr=sr, pad_head_s=0.1, pad_tail_s=0.2, peak=0.8
        )
        self.assertEqual(len(out), 100 + 100 + 200)
        self.assertAlmostEqual(float(np.max(np.abs(out))), 0.8, places=5)
        # Head and tail padding remain silent
        self.assertTrue(np.allclose(out[:100], 0.0))
        self.assertTrue(np.allclose(out[-200:], 0.0))
        # Onset ramp starts at zero
        self.assertAlmostEqual(float(out[100]), 0.0, places=5)


if __name__ == "__main__":
    unittest.main()
