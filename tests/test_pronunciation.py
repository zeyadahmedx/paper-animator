"""Unit tests for engine.pronunciation and voice beat normalization."""

from __future__ import annotations

import unittest

from kokoro_onnx.tokenizer import Tokenizer

from engine.pronunciation import build_speech_plan, normalize_math_and_abbrevs, text_to_phonemes
from engine.voice import normalize_beats


class PronunciationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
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

        # 'Let A be a 4x4 matrix.' -> first A is letter ˈeɪ, lowercase 'a' is article ɐ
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

    def test_math_and_abbreviation_expansions(self) -> None:
        self.assertIn("versus", normalize_math_and_abbrevs("A vs. B"))
        self.assertIn("for example,", normalize_math_and_abbrevs("e.g. transformers"))
        self.assertIn("4 by 4", normalize_math_and_abbrevs("4x4 grid"))
        self.assertIn("2 times faster", normalize_math_and_abbrevs("2x faster"))
        self.assertIn("175 billion", normalize_math_and_abbrevs("175B params"))
        self.assertIn("10 to the minus 4", normalize_math_and_abbrevs("lr = 10^-4"))
        self.assertIn("big O of n squared", normalize_math_and_abbrevs("O(n^2)"))

    def test_normalize_beats_preserves_optional_speed(self) -> None:
        beats = normalize_beats(
            [
                ("01", "Cap", "TTS", 3.5),
                {"id": "02", "caption": "Eq", "tts": "Eq", "silent_duration": 4.0, "speed": 0.88},
            ]
        )
        self.assertIsNone(beats[0]["speed"])
        self.assertAlmostEqual(beats[1]["speed"], 0.88)


if __name__ == "__main__":
    unittest.main()
