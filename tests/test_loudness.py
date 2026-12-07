"""Regression tests for the vertical loudness chain (P0-3, A08).

Covers plan §G P0-3 and audit AC 6: `part_audio()` is a true two-pass loudnorm
(linear, measured values applied) instead of measure-only + static gain +
alimiter; `fix_true_peak()` re-measures LUFS after peak correction and enforces
the V3 limits; `review.py` fails finals outside LUFS -14 ±1 / TP <= -1.5 dBTP.

Fixtures are synthetic WAVs built in pure Python in a temp dir; the real
episode mix is used only by the manual before/after measurement (see
p0-progress/p0-3.md), never by these tests. Run:
`python3 -m unittest tests.test_loudness -v`
"""
import math
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import pipeline.review as review
from pipeline.common import PipelineError
from pipeline.vertical import TP_MAX_FILE, fix_true_peak, part_audio

REPO = Path(__file__).resolve().parent.parent
SR = 48000


def _synth_wav(path: Path, dur: float = 12.0, bed: float = 0.08, peak: float = 0.95) -> None:
    """12 s stereo: quiet 440 Hz bed with a 50 ms loud transient every 4 s.
    Representative of real episode audio: integrated loudness ~-19 LUFS while
    true peak sits near 0 dBFS, so the chain must raise the bed without
    letting peaks through. (A near-full-scale bed needs no gain and makes
    loudnorm over-compress peaks; that fixture shape is not representative.)"""
    n = int(dur * SR)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        frames = bytearray()
        for i in range(n):
            t = i / SR
            tr = 1.0 if (t % 4.0) < 0.05 else 0.0
            v = bed * math.sin(2 * math.pi * 440 * t) + tr * peak * math.sin(2 * math.pi * 880 * t)
            v = max(-0.99, min(0.99, v))
            s = int(v * 32767)
            frames += struct.pack("<hh", s, s)
        w.writeframes(bytes(frames))


def _silent_wav(path: Path, dur: float = 5.0) -> None:
    n = int(dur * SR)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"\x00\x00\x00\x00" * n)


class LoudnessTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        if shutil.which("ffmpeg") is None:
            self.skipTest("ffmpeg tidak ada")

    def test_part_audio_holds_tp_and_loudness(self):
        """Two-pass loudnorm: TP lands on the -2.5 dB target, loudness in band."""
        src = self.dir / "mix.wav"
        _synth_wav(src)
        out = self.dir / "part.wav"
        rep = part_audio(src, 0.0, 12.0, out)
        self.assertRegex(rep, r"-?\d+\.\d → -14 LUFS")
        L = review.loudness(out)
        self.assertAlmostEqual(L["TP"], -2.5, delta=0.4)
        self.assertLessEqual(abs(L["I"] - (-14.0)), 1.0)

    def test_part_audio_silent_slice_does_not_crash(self):
        """A (near-)silent slice is written as-is instead of blowing up loudnorm."""
        src = self.dir / "silent.wav"
        _silent_wav(src)
        out = self.dir / "part.wav"
        rep = part_audio(src, 0.0, 5.0, out)
        self.assertIn("hening", rep)
        self.assertTrue(out.exists())
        L = review.loudness(out)
        self.assertLess(L["I"], -60.0)

    def test_fix_true_peak_corrects_hot_mux(self):
        """A muxed file whose AAC true peak is above the V3 limit is corrected
        (limiter + re-mux, video copied) and the returned measurement is a fresh
        re-measurement of the corrected file, not a stale value."""
        src = self.dir / "mix.wav"
        _synth_wav(src, dur=6.0)
        normed = self.dir / "normed.wav"
        part_audio(src, 0.0, 6.0, normed)
        # push peaks over the V3 limit without changing the mix balance
        audio = self.dir / "hot.wav"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(normed), "-af",
                        "volume=+1.5dB", "-c:a", "pcm_s16le", str(audio)], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=True)
        video = self.dir / "video.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-f", "lavfi",
                        "-i", "color=c=black:s=320x180:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(video)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        out = self.dir / "part.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(video), "-i", str(audio),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-t", "6", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=True)
        before = review.loudness(out)
        self.assertGreater(before["TP"], -1.5, "fixture harus panas (TP di atas batas V3)")
        final = fix_true_peak(out, video, audio, 6.0)
        self.assertLessEqual(final["TP"], -1.5)
        remeasured = review.loudness(out)
        self.assertAlmostEqual(final["I"], remeasured["I"], delta=0.1)
        self.assertAlmostEqual(final["TP"], remeasured["TP"], delta=0.1)

    def test_fix_true_peak_accepts_clean_file_untouched(self):
        """A file already inside the V3 band is returned as-is (no re-mux)."""
        src = self.dir / "mix.wav"
        _synth_wav(src)
        audio = self.dir / "part.wav"
        part_audio(src, 0.0, 12.0, audio)
        video = self.dir / "video.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-f", "lavfi",
                        "-i", "color=c=black:s=320x180:d=12", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(video)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        out = self.dir / "part.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(video), "-i", str(audio),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-t", "12", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=True)
        before = out.stat().st_mtime_ns
        final = fix_true_peak(out, video, audio, 12.0)
        self.assertEqual(out.stat().st_mtime_ns, before)
        self.assertLessEqual(final["TP"], TP_MAX_FILE)

    def test_review_thresholds_are_v3(self):
        """A08: the review gate is LUFS -14 ±1 and TP <= -1.5 dBTP on the final file."""
        self.assertEqual(review.LUFS_TARGET, -14.0)
        self.assertEqual(review.LUFS_TOL, 1.0)
        self.assertEqual(review.TP_MAX, -1.5)
        self.assertEqual(TP_MAX_FILE, -1.5)

    def test_loudness_unmeasurable_file_fails_loudly(self):
        """A file with no audio track raises instead of passing silently."""
        video = self.dir / "silent.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostats", "-f", "lavfi",
                        "-i", "color=c=black:s=320x180:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-an", str(video)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=True)
        with self.assertRaises(PipelineError):
            review.loudness(video)


if __name__ == "__main__":
    unittest.main()
