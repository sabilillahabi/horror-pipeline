"""Tests for pipeline/whisper.py (P0-1 narration-integrity check).

Run:  python3 -m unittest discover -s tests -t . -v
Fixture regression tests (real WAVs + Whisper) only run with
HORROR_RUN_REGRESSION=1; they are slow (one Whisper batch call).
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.whisper import (  # noqa: E402
    _legitimate_repetition, _merge_confirmation, _needs_confirmation,
    _repeated_phrase, compare_transcript, mix_alignment, norm_word,
    word_times_for_beat)


def W(*texts):
    """Fake Whisper word list [(start, end, text)] from plain words."""
    return [(i * 0.5, (i + 1) * 0.5, t) for i, t in enumerate(texts)]


class TestNormWord(unittest.TestCase):
    def test_strips_punctuation_and_case(self):
        self.assertEqual(norm_word("Batu,"), "batu")
        self.assertEqual(norm_word("Nggak!"), "nggak")
        self.assertEqual(norm_word("..."), "")


class TestWordTimesForBeat(unittest.TestCase):
    def test_exact_anchors(self):
        sw = ["aku", "pergi", "ke", "pasar"]
        bw = [(0.0, 0.5, "aku"), (0.5, 1.0, "pergi"), (1.0, 1.5, "ke"), (1.5, 2.0, "pasar")]
        times = word_times_for_beat(sw, bw, 0.0, 2.0)
        self.assertEqual(times, [(0.0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0)])

    def test_positional_pairing_when_counts_match(self):
        # Whisper mis-transcribes words but keeps order and count.
        sw = ["satu", "dua", "tiga"]
        bw = [(0.0, 0.4, "satu"), (0.4, 0.8, "duax"), (0.8, 1.2, "tigax")]
        times = word_times_for_beat(sw, bw, 0.0, 1.2)
        self.assertEqual(times, [(0.0, 0.4), (0.4, 0.8), (0.8, 1.2)])

    def test_none_when_unalignable(self):
        sw = ["satu", "dua", "tiga", "empat", "lima"]
        bw = [(0.0, 0.4, "hello"), (0.4, 0.8, "world")]
        self.assertIsNone(word_times_for_beat(sw, bw, 0.0, 0.8))

    def test_interpolation_between_anchors(self):
        sw = ["a", "b", "c", "d"]
        bw = [(0.0, 0.5, "a"), (1.5, 2.0, "d")]
        times = word_times_for_beat(sw, bw, 0.0, 2.0)
        self.assertIsNotNone(times)
        self.assertEqual(times[0], (0.0, 0.5))
        self.assertEqual(times[3], (1.5, 2.0))
        self.assertLess(times[1][0], times[2][0])  # interpolated, in order


class TestCompareTranscript(unittest.TestCase):
    def test_clean_match_passes(self):
        r = compare_transcript("Aku pergi ke pasar membeli roti.",
                               W("aku", "pergi", "ke", "pasar", "membeli", "roti"))
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["ratio"], 1.0)

    def test_repeated_phrase_fails(self):
        # b026b pattern: opening fragment, then the line restarts.
        script = "Di sekelilingnya ada puluhan makam tua. Batu nisannya sudah miring."
        heard = W("di", "sekelilingnya", "ada", "puluhan", "makam", "tua", "batu",
                  "di", "sekelilingnya", "ada", "puluhan", "makam", "tua", "batu",
                  "nisannya", "sudah", "miring")
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any(f["kind"] == "repetition" for f in r["findings"]))

    def test_false_start_fails(self):
        script = "Aku pergi ke pasar membeli roti dan susu."
        heard = W("aku", "pergi", "ke", "pasar",
                  "aku", "pergi", "ke", "pasar", "membeli", "roti", "dan", "susu")
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any(f["kind"] in ("false_start", "repetition") for f in r["findings"]))

    def test_ratio_out_of_band_fails(self):
        script = "Satu dua tiga empat lima enam tujuh delapan sembilan sepuluh."
        heard = W("satu", "dua", "tiga", "empat", "lima")  # half the line: ratio 0.5
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any(f["kind"] == "ratio" for f in r["findings"]))

    def test_missing_sentence_fails(self):
        script = ("Di depan gerbang makam tua ada pohon beringin besar yang sudah "
                  "berumur ratusan tahun dan tidak pernah ditebang oleh warga desa.")
        heard = W("di", "depan", "gerbang", "makam", "tua", "ada", "pohon", "beringin",
                  "besar", "kucing", "hitam", "melompat", "pagar", "oleh",
                  "warga", "desa")
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any(f["kind"] == "missing" for f in r["findings"]))

    def test_word_splits_are_notes_not_blocks(self):
        # Whisper tiny splits compounds ("tujuh" -> "tu juh"); at high character
        # similarity that is transcription noise, not a bad take.
        script = "Tujuh pohon beringin di sekelilingnya diam."
        heard = W("tu", "juh", "pohon", "beri", "ngin", "diskelilingnya", "di", "em")
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "PASS")
        self.assertGreaterEqual(r["char_sim"], 0.8)

    def test_empty_transcript_needs_review(self):
        r = compare_transcript("Aku pergi ke pasar.", [])
        self.assertEqual(r["status"], "NEEDS_REVIEW")
        self.assertTrue(any(f["kind"] == "ambiguous" for f in r["findings"]))

    def test_garbage_transcript_needs_review(self):
        script = ("Di depan gerbang makam tua ada pohon beringin besar yang sudah "
                  "berumur ratusan tahun dan tidak pernah ditebang oleh warga desa.")
        heard = W("kucing", "anjing", "burung", "ikan", "meja", "kursi", "jendela",
                  "pintu", "atap", "lantai", "dinding", "lampu", "kipas", "televisi",
                  "radio", "komputer", "telepon", "kunci", "dompet", "buku")
        r = compare_transcript(script, heard)
        self.assertEqual(r["status"], "NEEDS_REVIEW")
        self.assertTrue(any(f["kind"] == "ambiguous" for f in r["findings"]))

    def test_same_phrase_in_two_beats_is_not_a_defect(self):
        # Assessment §3.4: "di sekelilingnya" legitimately occurs in b003 and
        # b026b. The check is per WAV, never cross-beat.
        b003 = "Tujuh pohon beringin di sekelilingnya diam."
        b026b = "Di sekelilingnya ada puluhan makam tua."
        r1 = compare_transcript(b003, W("tujuh", "pohon", "beringin", "di",
                                        "sekelilingnya", "diam"))
        r2 = compare_transcript(b026b, W("di", "sekelilingnya", "ada", "puluhan",
                                         "makam", "tua"))
        self.assertEqual(r1["status"], "PASS")
        self.assertEqual(r2["status"], "PASS")


    def test_repeated_phrase_in_script_is_not_a_defect(self):
        # b011 (small transcript): the script itself says "Mbah Kakung" twice,
        # so hearing it twice is legitimate, even misspelled as "bakal kong".
        script = "Mas... Mbah Kakung, Mas. Mbah Kakung udah nggak ada."
        heard = W("Mas,", "bakal", "kong", "mas,", "bakal", "kong", "udah",
                  "nggak", "ada")
        res = compare_transcript(script, heard)
        self.assertNotIn("repetition", [f["kind"] for f in res["findings"]])
        self.assertEqual(res["status"], "PASS")

    def test_repeated_phrase_beyond_script_is_a_defect(self):
        # b026b (tiny transcript): the script says the opening phrase once,
        # the take says it twice.
        script = ("Di sekelilingnya ada puluhan makam tua. Batu nisannya "
                  "sudah miring dan berlumut.")
        heard = W("diskli", "linknya", "ada", "puluhan", "makam", "tuah",
                  "batun", "diskli", "linknya", "ada", "puluhan", "makam",
                  "tuah", "batu", "nisannya", "sudah", "miring", "dan",
                  "berlumut")
        res = compare_transcript(script, heard)
        self.assertIn("repetition", [f["kind"] for f in res["findings"]])
        self.assertEqual(res["status"], "FAIL")

    def test_legitimate_repetition_assignment(self):
        # b011: "Mbah Kakung" twice in the script, heard twice (misspelled) -
        # each heard occurrence gets its own distinct script window.
        script = "Mas... Mbah Kakung, Mas. Mbah Kakung udah nggak ada.".split()
        self.assertTrue(_legitimate_repetition(["bakal", "kong", "mas"], 2, script))
        # b026b: the opening phrase once in the script, heard twice - the
        # second occurrence has no distinct window left.
        script2 = ("Di sekelilingnya ada puluhan makam tua. Batu nisannya "
                   "sudah miring dan berlumut.").split()
        self.assertFalse(_legitimate_repetition(
            ["diskli", "linknya", "ada", "puluhan", "makam", "tuah"], 2, script2))
        # False start: "aku pergi ke pasar" once in the script, heard twice.
        # Overlapping windows ("pergi ke pasar membeli") are the same span,
        # not a second occurrence.
        script3 = "Aku pergi ke pasar membeli roti dan susu.".split()
        self.assertFalse(_legitimate_repetition(
            ["aku", "pergi", "ke", "pasar"], 2, script3))

    def test_repeated_phrase_helper_respects_script(self):
        script = "Mas... Mbah Kakung, Mas. Mbah Kakung udah nggak ada.".split()
        heard = [norm_word(t) for t in
                 "mas bakal kong mas bakal kong udah nggak ada".split()]
        self.assertIsNone(_repeated_phrase(heard, script))
        heard2 = [norm_word(t) for t in
                  "di sekelilingnya ada puluhan makam tua di sekelilingnya ada puluhan makam tua".split()]
        script2 = ("Di sekelilingnya ada puluhan makam tua. Batu nisannya "
                   "sudah miring.").split()
        rep = _repeated_phrase(heard2, script2)
        self.assertIsNotNone(rep)
        self.assertEqual(rep["count"], 2)


class TestTwoStageConfirmation(unittest.TestCase):
    """Tiny screens, small arbitrates content (see whisper._needs_confirmation)."""

    def test_structural_defect_needs_no_confirmation(self):
        rep = {"status": "FAIL",
               "findings": [{"kind": "repetition", "detail": "x"}]}
        self.assertFalse(_needs_confirmation(rep))
        fs = {"status": "FAIL",
              "findings": [{"kind": "false_start", "detail": "x"}]}
        self.assertFalse(_needs_confirmation(fs))

    def test_content_flag_needs_confirmation(self):
        missing = {"status": "FAIL",
                   "findings": [{"kind": "missing", "detail": "x"}]}
        self.assertTrue(_needs_confirmation(missing))
        amb = {"status": "NEEDS_REVIEW",
               "findings": [{"kind": "ambiguous", "detail": "x"}]}
        self.assertTrue(_needs_confirmation(amb))

    def test_pass_needs_no_confirmation(self):
        self.assertFalse(_needs_confirmation({"status": "PASS", "findings": []}))

    def test_small_clearing_a_tiny_flag(self):
        tiny = {"status": "FAIL", "key": "b057",
                "findings": [{"kind": "missing", "detail": "8 kata tidak terdengar"}]}
        small = {"status": "PASS", "key": "b057", "findings": []}
        merged = _merge_confirmation(tiny, small)
        self.assertEqual(merged["status"], "PASS")
        self.assertEqual(merged["tiny_status"], "FAIL")
        self.assertEqual(merged["tiny_findings"], ["missing"])
        self.assertEqual(merged["findings"][0]["kind"], "tiny_flag_cleared")

    def test_small_confirming_a_tiny_flag(self):
        tiny = {"status": "FAIL", "key": "b037",
                "findings": [{"kind": "missing", "detail": "x"}]}
        small = {"status": "FAIL", "key": "b037",
                 "findings": [{"kind": "missing", "detail": "y"}]}
        merged = _merge_confirmation(tiny, small)
        self.assertEqual(merged["status"], "FAIL")
        self.assertEqual(merged["tiny_status"], "FAIL")


class TestMixAlignment(unittest.TestCase):
    def test_timed_vs_fallback_counts(self):
        class Beat:
            def __init__(self, text):
                self.text = text

        class Ep:
            def __init__(self, beats):
                self.beats = beats

            def resolve_ref(self, key):
                return self.beats.get(key)

        ep = Ep({"b001": Beat("aku pergi ke pasar"),
                 "b002": Beat("satu dua tiga empat lima")})
        segs = [{"kind": "beat", "key": "b001", "start": 0.0, "audio_dur": 2.0},
                {"kind": "beat", "key": "b002", "start": 3.0, "audio_dur": 2.0},
                {"kind": "card", "key": "card", "start": 6.0, "audio_dur": 0.0}]
        words = [(0.1, 0.5, "aku"), (0.6, 1.0, "pergi"), (1.1, 1.5, "ke"),
                 (1.6, 2.0, "pasar"),
                 (3.1, 3.5, "hello"), (3.6, 4.0, "world")]
        res = mix_alignment(ep, segs, words)
        self.assertEqual(res["total"], 2)
        self.assertEqual(res["timed"], 1)
        self.assertEqual(res["fallback"], ["b002"])
        self.assertEqual(res["pct"], 50.0)


@unittest.skipUnless(os.environ.get("HORROR_RUN_REGRESSION") == "1",
                     "fixture regression: set HORROR_RUN_REGRESSION=1")
class TestFixtureRegression(unittest.TestCase):
    """F4/F2: real b026b.wav (defective) must FAIL; clean WAVs must PASS.
    Needs the workspace Whisper venv."""

    @classmethod
    def setUpClass(cls):
        from pipeline.common import Episode
        cls.ep = Episode("juru-kunci", "ep01")
        from pipeline import whisper as W
        cls.W = W

    def test_b026b_flagged(self):
        from pipeline.common import Episode
        ep = self.ep
        beat = ep.resolve_ref("b026b")
        res = self.W.verify_wav(ep, "b026b", beat.text)
        self.assertEqual(res["status"], "FAIL", res)
        self.assertTrue(any(f["kind"] == "repetition" for f in res["findings"]), res)

    def test_clean_wavs_pass(self):
        ep = self.ep
        for key in ("b001", "b003", "b010"):
            beat = ep.resolve_ref(key)
            res = self.W.verify_wav(ep, key, beat.text)
            self.assertEqual(res["status"], "PASS", (key, res))


if __name__ == "__main__":
    unittest.main()
