"""Unit tests for engine.pronunciation and pure-Python engine.voice helpers."""

from __future__ import annotations

import importlib.util
import re
import unittest

from engine.pronunciation import (
    CASE_INSENSITIVE_LEXICON,
    CASE_SENSITIVE_LEXICON,
    MAX_PAUSE_SECONDS,
    build_speech_plan,
    normalize_math_and_abbrevs,
    parse_pause_segments,
    text_to_phonemes,
    validate_tts_text,
)
from engine.voice import (
    VOICE_PRESETS,
    list_voice_presets,
    normalize_beats,
    parse_voice_spec,
    resolve_voice_settings,
    validate_beats,
)

HAS_KOKORO = importlib.util.find_spec("kokoro_onnx") is not None


class _StubTokenizer:
    """Minimal deterministic tokenizer stub so pure-Python IPA pipeline tests run without kokoro_onnx."""

    _WORD_MAP = {
        "a": "ɐ",
        "point": "pˈɔɪnt",
        "b": "bˈiː",
        "step": "stˈɛp",
        "let": "lˈɛt",
        "be": "bˈiː",
        "matrix": "mˈeɪtɹɪks",
        "value": "vˈæljuː",
        "neural": "nˈʊɹəl",
        "network": "nˈɛtwɜːk",
        "learns": "lˈɜːnz",
        "function": "fˈʌŋkʃən",
        "custom": "kˈʌstəm",
        "net": "nˈɛt",
        "we": "wˈiː",
        "the": "ðə",
        "paper": "pˈeɪpɚ",
        "then": "ðˈɛn",
        "model": "mˈɑːdəl",
        "uses": "jˈuːzɪz",
        "clip": "klˈɪp_verb",
        "gan": "ɡˈæn_word",
        "to": "tˈuː",
        "from": "fɹˈʌm",
    }

    def __init__(self) -> None:
        vocab_chars = set(
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
            ",.;:!?()[]{}\"'ˈˌːæɑɔɛəɚɜɪiʊuoʌbdfhjklmnpstvwzɡɹʃʒŋθðɾ_"
        )
        self.vocab = {ch: i for i, ch in enumerate(sorted(vocab_chars))}

    def phonemize(self, text: str, lang: str = "en-us") -> str:
        tokens = re.findall(r"[A-Za-z]+|[^\sA-Za-z]+", text)
        out: list[str] = []
        for tok in tokens:
            if tok.isalpha():
                out.append(self._WORD_MAP.get(tok.lower(), f"<{tok.lower()}>"))
            elif out and tok in ",.;:!?)]}":
                out[-1] = f"{out[-1]}{tok}"
            else:
                out.append(tok)
        return " ".join(out)


class PronunciationPureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tok = _StubTokenizer()

    def test_math_and_abbreviation_expansions_existing(self) -> None:
        self.assertIn("versus", normalize_math_and_abbrevs("A vs. B"))
        self.assertIn("for example,", normalize_math_and_abbrevs("e.g. transformers"))
        self.assertIn("that is,", normalize_math_and_abbrevs("i.e. linear"))
        self.assertIn("4 by 4", normalize_math_and_abbrevs("4x4 grid"))
        self.assertIn("2 times faster", normalize_math_and_abbrevs("2x faster"))
        self.assertIn("175 billion", normalize_math_and_abbrevs("175B params"))
        self.assertIn("12 million", normalize_math_and_abbrevs("12M tokens"))
        self.assertIn("1.5 trillion", normalize_math_and_abbrevs("1.5T ops"))
        self.assertIn("10 to the minus 4", normalize_math_and_abbrevs("lr = 10^-4"))
        self.assertIn("10 squared", normalize_math_and_abbrevs("10^2."))
        self.assertIn("2 cubed", normalize_math_and_abbrevs("2^3"))
        self.assertIn("2 to the 10", normalize_math_and_abbrevs("2^10"))
        self.assertIn("big O of n squared", normalize_math_and_abbrevs("O(n^2)"))
        self.assertIn("big O of n cubed", normalize_math_and_abbrevs("O(n^3)"))
        self.assertIn("big O of n log n", normalize_math_and_abbrevs("O(n log n)"))
        self.assertIn("big O of 1", normalize_math_and_abbrevs("O(1)"))
        self.assertEqual(normalize_math_and_abbrevs("A -> B"), "A to B")
        self.assertEqual(normalize_math_and_abbrevs("A → B"), "A to B")
        self.assertEqual(normalize_math_and_abbrevs("A => B"), "A to B")
        self.assertEqual(normalize_math_and_abbrevs("A ⇒ B"), "A to B")
        self.assertEqual(normalize_math_and_abbrevs("A/B test"), "A B test")

    def test_math_and_abbreviation_expansions_new_symbols(self) -> None:
        cases = [
            ("x ≈ y", "x approximately y"),
            ("x ≤ y", "x less than or equal to y"),
            ("x ≥ y", "x greater than or equal to y"),
            ("x ≠ 0", "x not equal to 0"),
            ("±0.05", "plus or minus 0.05"),
            ("y ∝ x", "y proportional to x"),
            ("x ∈ S", "x in S"),
            ("x ∉ S", "x not in S"),
            ("A ⊂ B", "A subset of B"),
            ("(∀x ∈ X).", "(for all x in X)."),
            ("∃y", "there exists y"),
            ("∑ over i", "sum over i"),
            ("goes to ∞.", "goes to infinity."),
            ("x → -∞", "x to negative infinity"),
            ("Vaswani et al. (2017)", "Vaswani and others (2017)"),
            ("Vaswani et al., 2017", "Vaswani and others, 2017"),
            ("grad w.r.t. x", "grad with respect to x"),
            ("drawn i.i.d. from P", "drawn independent and identically distributed from P"),
            ("min x s.t. y", "min x such that y"),
            ("see eq. 3 and eqs. 4", "see equation 3 and equations 4"),
            ("see fig. 2 and figs. 3", "see figure 2 and figures 3"),
            ("see eq.(1) and fig.(2)", "see equation (1) and figure (2)"),
            ("In Vaswani et al.'s Transformer", "In Vaswani and others' Transformer"),
            ("i.i.d.'s", "independent and identically distributed's"),
            ("A vs.s B", "A vs.s B"),
            ("w.r.t./y", "w.r.t./y"),
            ("s.t.x", "s.t.x"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_math_and_abbrevs(raw), expected)

    def test_decimal_and_scientific_notation(self) -> None:
        self.assertEqual(normalize_math_and_abbrevs("1e-4"), "1 times 10 to the minus 4")
        self.assertEqual(normalize_math_and_abbrevs("1.5e-5"), "1.5 times 10 to the minus 5")
        self.assertEqual(normalize_math_and_abbrevs("2.5E+10"), "2.5 times 10 to the 10")
        self.assertEqual(normalize_math_and_abbrevs("3e8"), "3 times 10 to the 8")
        self.assertEqual(normalize_math_and_abbrevs("10^{-4}"), "10 to the minus 4")
        self.assertEqual(normalize_math_and_abbrevs("10^-2.5"), "10 to the minus 2.5")
        self.assertEqual(normalize_math_and_abbrevs("10^2.5"), "10 to the 2.5")
        self.assertEqual(normalize_math_and_abbrevs("2^{10}"), "2 to the 10")
        self.assertEqual(normalize_math_and_abbrevs("1.5^2"), "1.5 squared")
        self.assertEqual(normalize_math_and_abbrevs("1.5x2.5"), "1.5 by 2.5")
        # Prose / identifier safety
        self.assertEqual(normalize_math_and_abbrevs("figure equation 3e v2e3"), "figure equation 3e v2e3")

    def test_parse_pause_segments_guards(self) -> None:
        self.assertEqual(parse_pause_segments(""), [])
        self.assertEqual(parse_pause_segments("   "), [])
        self.assertEqual(
            parse_pause_segments("First. [pause:0.5] Second."),
            [("speech", "First."), ("pause", 0.5), ("speech", "Second.")],
        )
        self.assertEqual(
            parse_pause_segments("[pause:0] hi [pause:0.0] bye"),
            [("speech", "hi"), ("speech", "bye")],
        )
        self.assertEqual(
            parse_pause_segments("hi [pause:99] bye"),
            [("speech", "hi"), ("pause", MAX_PAUSE_SECONDS), ("speech", "bye")],
        )
        for bad in ["-0.5", "abc", "", "nan", "inf", "-inf"]:
            with self.subTest(bad=bad):
                self.assertEqual(
                    parse_pause_segments(f"hi [pause:{bad}] bye"),
                    [("speech", "hi"), ("speech", "bye")],
                )

    def test_validate_tts_text(self) -> None:
        clean = "We [read](/ɹˈɛd/) the paper. [pause:0.5] Then we continue."
        self.assertEqual(validate_tts_text(clean), [])

        self.assertTrue(any("Unclosed pause" in w for w in validate_tts_text("Wait [pause:0.5 now")))
        self.assertTrue(any("Empty pause" in w for w in validate_tts_text("Wait [pause:] now")))
        self.assertTrue(any("Invalid pause" in w for w in validate_tts_text("Wait [pause:abc] now")))
        self.assertTrue(any("Non-finite pause" in w for w in validate_tts_text("Wait [pause:nan] now")))
        self.assertTrue(any("Non-finite pause" in w for w in validate_tts_text("Wait [pause:inf] now")))
        self.assertTrue(any("Negative pause" in w for w in validate_tts_text("Wait [pause:-0.5] now")))
        self.assertTrue(any("exceeds" in w for w in validate_tts_text("Wait [pause:9.0] now")))
        self.assertTrue(any("Empty IPA" in w for w in validate_tts_text("Say [word](//) now")))
        self.assertTrue(any("Empty IPA" in w for w in validate_tts_text("Say [word](/   /) now")))
        for bad_ipa in ["Say [word](/ˈeɪ now", "Say [word](/ˈeɪ/ now", "Say [word](/ˈeɪ) now"]:
            with self.subTest(bad_ipa=bad_ipa):
                self.assertTrue(any("Unclosed" in w for w in validate_tts_text(bad_ipa)))

    def test_stub_text_to_phonemes_letter_a_and_math_relations(self) -> None:
        for phrase in [
            "Point A to Point B.",
            "Step A, Step B.",
            "A -> B",
            "A ≈ B",
            "A ≤ B",
            "A ≥ B",
            "A ≠ B",
            "A ∝ B",
            "A ⊂ B",
            "A ∈ S",
            'Point "A" to Point "B".',
        ]:
            with self.subTest(phrase=phrase):
                ipa = text_to_phonemes(phrase, self.tok, lang="en-us")
                self.assertIn("ˈeɪ", ipa, msg=f"{phrase!r} -> {ipa!r}")

        ipa_poss = text_to_phonemes("Point A's value", self.tok, lang="en-us")
        self.assertIn("ˈeɪz", ipa_poss)

        ipa_article = text_to_phonemes("A neural network learns a function.", self.tok, lang="en-us")
        self.assertTrue(ipa_article.startswith("ɐ "), msg=ipa_article)

    def test_stub_lexicon_and_case_sensitivity(self) -> None:
        for term in ["BERT", "ResNet", "ViT", "CUDA", "LoRA", "RoBERTa", "SiLU", "CLIP", "GAN"]:
            self.assertIn(term, CASE_SENSITIVE_LEXICON)
            ipa = text_to_phonemes(f"We use {term}.", self.tok)
            self.assertIn(CASE_SENSITIVE_LEXICON[term], ipa, msg=f"{term} -> {ipa}")

        # Lowercase 'clip' / 'gan' must not match uppercase lexicon entries
        self.assertIn("klˈɪp_verb", text_to_phonemes("We clip the loss.", self.tok))
        self.assertIn("ɡˈæn_word", text_to_phonemes("A gan word.", self.tok))

        for term in [
            "bayesian",
            "jacobian",
            "hessian",
            "wasserstein",
            "hadamard",
            "kronecker",
            "cholesky",
            "hermitian",
            "toeplitz",
            "softmax",
        ]:
            self.assertIn(term, CASE_INSENSITIVE_LEXICON)
            ipa = text_to_phonemes(term.capitalize(), self.tok)
            self.assertIn(CASE_INSENSITIVE_LEXICON[term], ipa, msg=f"{term} -> {ipa}")

    def test_stub_build_speech_plan_and_custom_pronunciations(self) -> None:
        plan = build_speech_plan(
            "We [read](/ɹˈɛd/) the paper. [pause:0.5] Model Zork uses CustomNet.",
            self.tok,
            lang="en-us",
            pronunciations={"Zork": "/zˈɔːɹk/", "CustomNet": "Custom Net"},
        )
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0][0], "ipa")
        self.assertIn("ɹˈɛd", str(plan[0][1]))
        self.assertEqual(plan[1], ("pause", 0.5))
        self.assertEqual(plan[2][0], "ipa")
        self.assertIn("zˈɔːɹk", str(plan[2][1]))
        self.assertIn("kˈʌstəm", str(plan[2][1]))


class VoicePureTests(unittest.TestCase):
    def test_normalize_beats_preserves_optional_speed_and_formats(self) -> None:
        beats = normalize_beats(
            [
                ("01", "Cap"),
                ("02", "Cap", "TTS"),
                ("03", "Cap", "TTS", 3.5),
                {"id": "04", "caption": "Eq", "tts": "Eq", "silent_duration": 4.0, "speed": 0.88},
            ]
        )
        self.assertEqual([b["id"] for b in beats], ["01", "02", "03", "04"])
        self.assertIsNone(beats[0]["speed"])
        self.assertEqual(beats[0]["silent_duration"], 3.0)
        self.assertEqual(beats[2]["silent_duration"], 3.5)
        self.assertAlmostEqual(beats[3]["speed"], 0.88)

    def test_validate_beats(self) -> None:
        good = [
            ("01_intro", "Hello", "Hello [pause:0.3] world.", 3.0),
            {"id": "02-eq", "caption": "Eq", "tts": "We [read](/ɹˈɛd/) eq. 1.", "silent_duration": 4.0, "speed": 0.9},
        ]
        self.assertEqual(validate_beats(good), [])

        self.assertTrue(validate_beats([]))
        issues = validate_beats(
            [
                ("bad id!", "Cap", "Ok", 2.0),
                ("../escape", "Cap", "Ok", 2.0),
                ("dup", "Cap", "Ok", 0.0),
                ("dup", "Cap", "Ok [pause:abc]", -1.0),
                {"id": "spd", "caption": "Cap", "tts": "Say [x](//)", "silent_duration": 2.0, "speed": 3.5},
                {"id": "spd0", "caption": "Cap", "tts": "Ok", "silent_duration": 2.0, "speed": 0.0},
            ]
        )
        joined = "\n".join(issues)
        self.assertIn("bad id!", joined)
        self.assertIn("../escape", joined)
        self.assertIn("duplicate beat id", joined)
        self.assertIn("silent_duration", joined)
        self.assertIn("Invalid pause", joined)
        self.assertIn("speed must be finite", joined)
        self.assertIn("Empty IPA", joined)

    def test_parse_voice_spec_and_errors(self) -> None:
        parsed = parse_voice_spec("am_michael:0.70, am_echo:0.30")
        self.assertEqual(len(parsed), 2)
        self.assertAlmostEqual(sum(w for _, w in parsed), 1.0)
        self.assertEqual(parse_voice_spec("am_puck"), [("am_puck", 1.0)])
        self.assertAlmostEqual(parse_voice_spec("a:2,b:2")[0][1], 0.5)

        for bad in ["", "   ", " , ", ":0.5", "a:abc", "a:-1", "a:0,b:0", "a:nan", "a:inf"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_voice_spec(bad)

    def test_resolve_voice_settings_and_presets(self) -> None:
        presets = list_voice_presets()
        self.assertEqual(presets, VOICE_PRESETS)
        presets["mutated"] = ("x", 1.0)
        self.assertNotIn("mutated", VOICE_PRESETS)

        spec, speed, lang = resolve_voice_settings()
        self.assertEqual(lang, "en-us")
        self.assertGreater(speed, 0.0)
        self.assertTrue(spec)

        _, _, gb_lang = resolve_voice_settings(preset="british-male")
        self.assertEqual(gb_lang, "en-gb")

        spec2, speed2, _ = resolve_voice_settings(preset="female", voice_spec="af_heart", speed=1.1)
        self.assertEqual(spec2, "af_heart")
        self.assertAlmostEqual(speed2, 1.1)

        with self.assertRaises(ValueError):
            resolve_voice_settings(preset="does-not-exist")
        for bad_speed in [0.0, -0.5, 3.1, float("nan"), float("inf")]:
            with self.subTest(bad_speed=bad_speed):
                with self.assertRaises(ValueError):
                    resolve_voice_settings(speed=bad_speed)
        with self.assertRaises(ValueError):
            resolve_voice_settings(voice_spec="bad:weight")


@unittest.skipUnless(HAS_KOKORO, "kokoro_onnx is not installed")
class PronunciationKokoroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from kokoro_onnx.tokenizer import Tokenizer

        cls.tok = Tokenizer()

    def test_letter_a_labels_use_letter_phoneme(self) -> None:
        phrases = [
            "Point A to Point B.",
            "From A to B.",
            "Matrix A multiplied by vector x.",
            "Let A be a 4x4 matrix.",
            "A is a matrix.",
            'Point "A" to Point "B".',
            "A -> B",
            "Type A blood.",
            "Step A, Step B.",
        ]
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                ipa = text_to_phonemes(phrase, self.tok, lang="en-us")
                self.assertIn("ˈeɪ", ipa, msg=f"{phrase!r} -> {ipa!r}")

    def test_possessive_letter_a_and_article_distinction(self) -> None:
        ipa_poss = text_to_phonemes("Point A's value", self.tok, lang="en-us")
        self.assertIn("ˈeɪz", ipa_poss)

        ipa_mixed = text_to_phonemes("Let A be a 4x4 matrix.", self.tok, lang="en-us")
        self.assertIn("ˈeɪ", ipa_mixed)
        self.assertIn(" ɐ ", ipa_mixed)

    def test_sentence_initial_article_a_stays_schwa(self) -> None:
        for phrase in [
            "A neural network learns a function.",
            "A cat sits on a mat.",
            "A Tale of Two Cities.",
        ]:
            with self.subTest(phrase=phrase):
                ipa = text_to_phonemes(phrase, self.tok, lang="en-us")
                self.assertTrue(ipa.startswith("ɐ "), msg=f"{phrase!r} -> {ipa!r}")

    def test_punctuation_preservation(self) -> None:
        self.assertEqual(
            text_to_phonemes("Point A.", self.tok, lang="en-us"),
            "pˈɔɪnt ˈeɪ.",
        )
        self.assertEqual(
            text_to_phonemes("Step A, Step B.", self.tok, lang="en-us"),
            "stˈɛp ˈeɪ, stˈɛp bˈiː.",
        )

    def test_inline_ipa_and_pause_segments(self) -> None:
        plan = build_speech_plan(
            "We [read](/ɹˈɛd/) the paper. [pause:0.5] Then we tested Point A.",
            self.tok,
            lang="en-us",
        )
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0][0], "ipa")
        self.assertIn("ɹˈɛd", str(plan[0][1]))
        self.assertEqual(plan[1], ("pause", 0.5))
        self.assertEqual(plan[2][0], "ipa")
        self.assertIn("ˈeɪ", str(plan[2][1]))

    def test_default_lexicon_and_custom_pronunciations(self) -> None:
        text = "Eigenvalue, Frobenius, Cauchy, LaTeX, arXiv, LLaMA, Qwen, RoBERTa, ReLU, LoRA."
        ipa = text_to_phonemes(text, self.tok, lang="en-us")
        for expected in [
            "ˈaɪɡənvˌæljuː",
            "fɹoʊbˈiːniəs",
            "kˈoʊʃi",
            "lˈɑːtɛk",
            "ˈɑːɹkaɪv",
            "lˈɑːmə",
            "kwˈɛn",
            "ɹoʊbˈɜːɾə",
            "ɹˈeɪluː",
            "lˈɔːɹə",
        ]:
            self.assertIn(expected, ipa)

        custom = text_to_phonemes(
            "Model Zork uses CustomNet.",
            self.tok,
            lang="en-us",
            pronunciations={"Zork": "/zˈɔːɹk/", "CustomNet": "Custom Net"},
        )
        self.assertIn("zˈɔːɹk", custom)
        self.assertIn("kˈʌstəm", custom)

    def test_abbrev_possessive_and_no_stray_period(self) -> None:
        ipa_vaswani = text_to_phonemes(
            "In Vaswani et al.'s Transformer.",
            self.tok,
            lang="en-us",
            pronunciations={"Vaswani": "/vɑːswˈɑːni/"},
        )
        self.assertNotIn(".ˈɛs", ipa_vaswani, msg=ipa_vaswani)
        self.assertIn("ˈʌðɚz", ipa_vaswani, msg=ipa_vaswani)

        ipa_iid = text_to_phonemes("i.i.d.'s property", self.tok, lang="en-us")
        self.assertNotIn(".ˈɛs", ipa_iid, msg=ipa_iid)

        ipa_vs = text_to_phonemes("A vs.s B", self.tok, lang="en-us")
        self.assertNotIn("versus.s", normalize_math_and_abbrevs("A vs.s B"))
        self.assertNotIn("with respect to./y", normalize_math_and_abbrevs("w.r.t./y"))
        self.assertTrue(ipa_vs)


if __name__ == "__main__":
    unittest.main()
