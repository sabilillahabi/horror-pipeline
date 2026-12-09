"""Regression + integration tests for the blocking assembly (P0-8, C01).

Covers plan §G P0-8 and audit AC 4/5/7: no freeze by construction (split/cover,
never tpad), no identical replay (crop + tail window + plan check + rendered
frame-hash check), and real-ffmpeg integration evidence on the ep01 fixtures.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from copy import copy
from pathlib import Path

from pipeline import blocking as B
from pipeline.common import Episode, PipelineError
from pipeline.timeline import Segment, build_timeline
from pipeline.common import Beat

REPO = Path(__file__).resolve().parent.parent
WORK = Path("/home/hatch/workspace/juru-kunci-ep01-3d-blocking")


def _run_ffmpeg(args, label):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
                       capture_output=True, text=True)
    if p.returncode:
        raise AssertionError(f"{label} gagal:\n{p.stderr[-800:]}")


def _mean_abs_diff(a: Path, b: Path) -> float:
    """Mean per-channel absolute pixel difference between two images."""
    from PIL import Image, ImageChops, ImageStat
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB")
    if ia.size != ib.size:
        ib = ib.resize(ia.size)
    return sum(ImageStat.Stat(ImageChops.difference(ia, ib)).mean) / 3.0


class BlockingPlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ep = Episode("juru-kunci", 1)
        cls.manifest = B.load_manifest(cls.ep)
        cls.segs = build_timeline(cls.ep)
        # Fixture ep01 punya overflow beats yang memakai cover (perilaku lama);
        # Wave 2 fail-closed: cover harus diizinkan eksplisit + berjustifikasi.
        cls.plan = B.plan_shots(cls.ep, cls.segs, cls.manifest, allow_cover=True,
                                cover_justification="fixture ep01: overflow beats memakai cover")

    def test_manifest_covers_all_image_beats(self):
        self.assertEqual(len(self.manifest["clips"]), 58)
        self.assertEqual(len(self.plan), 98)

    def test_plan_covers_every_slot(self):
        crossfade = 0.5
        for s in self.segs:
            if s.kind != "beat":
                continue
            got = sum(sh.dur for sh in self.plan[s.beat.key])
            self.assertAlmostEqual(got, s.slot + crossfade, places=2, msg=s.beat.key)

    def test_no_tpad_filter_in_module(self):
        src = (REPO / "pipeline" / "blocking.py").read_text(encoding="utf-8")
        self.assertNotIn("tpad=", src)
        self.assertNotIn("stop_mode=clone", src)

    def test_no_hardcoded_subtitle_pct_in_verify_only(self):
        # Regression control (release-audit finding 1): --verify-only used
        # to pass {"pct": 100.0, ...} to verify_piece, so a piece with no
        # subtitle evidence at all still PASSED the subtitle check. The
        # pct must come from the real sidecar (see
        # VerifyOnlySidecarTest); no hardcoded 100.0 may remain.
        src = (REPO / "pipeline" / "blocking.py").read_text(encoding="utf-8")
        self.assertNotIn('"pct": 100.0', src)

    def test_overflow_beat_gets_clip_plus_cover(self):
        # b015: slot 14.2 -> target = slot + 0.5 = clip (probed 10.0x s) + cover
        from pipeline.common import probe_duration
        s = next(s for s in self.segs if s.beat.key == "b015")
        target = s.slot + 0.5
        clip_dur = probe_duration(self.manifest["clips_dir"] / "b015.mp4")
        shots = self.plan["b015"]
        self.assertEqual([sh.kind for sh in shots], ["clip", "cover"])
        self.assertAlmostEqual(shots[0].dur, clip_dur, places=2)
        self.assertAlmostEqual(shots[1].dur, target - clip_dur, places=2)
        # Regression (16:9 sample, 8 Des 2026): the cover used to be the
        # raw blocking still, so a grey Workbench scene leaked into the
        # video at every overflow tail. The cover must be the clip's last
        # painted frame: pixels match a fresh last-frame extraction, and
        # differ sharply from the still.
        cover = shots[1].src
        self.assertEqual(cover.name, "cover_b015.png")
        self.assertTrue(cover.exists())
        with tempfile.TemporaryDirectory() as td:
            last = Path(td) / "last.png"
            _run_ffmpeg(["-ss", f"{clip_dur - 0.1:.3f}", "-i",
                         str(self.manifest["clips_dir"] / "b015.mp4"),
                         "-frames:v", "1", str(last)], "last frame b015")
            self.assertLess(_mean_abs_diff(cover, last), 1.0)
            still = self.manifest["stills_dir"] / "b015.png"
            self.assertGreater(_mean_abs_diff(cover, still), 5.0)

    def test_long_overflow_cover_splits_at_8s(self):
        # b038b: slot 25.8 -> target 26.3 = 10.0 clip (tail of b037) + 8 + 8 + 0.3 cover
        shots = self.plan["b038b"]
        kinds = [sh.kind for sh in shots]
        self.assertEqual(kinds, ["clip", "cover", "cover", "cover"])
        self.assertTrue(all(sh.dur <= 8.0 + 1e-9 for sh in shots if sh.kind == "cover"))
        # b038b reuses b037's clip, so its cover is the last painted frame
        # of that clip, named after the beat (never the raw still).
        self.assertEqual(shots[1].src.name, "cover_b038b.png")
        self.assertEqual(shots[0].crop, "closeup_face")

    def test_reuse_beat_uses_tail_window_and_crop(self):
        # b017 reuses b016: tail window offset = clip_dur - target, closeup crop.
        # NOTE: resolve the clip through the manifest — FINALS maps b016 to
        # b016_v2.mp4, not b016.mp4 (the v1 file has a different duration).
        from pipeline.common import probe_duration
        by_key = {s.beat.key: s for s in self.segs if s.kind == "beat"}
        clip_dur = probe_duration(B.resolve_clip(self.manifest, "b016"))
        target = by_key["b017"].slot + 0.5
        sh = self.plan["b017"][0]
        self.assertEqual(sh.kind, "clip")
        self.assertAlmostEqual(sh.offset, clip_dur - target, places=2)
        self.assertEqual(sh.crop, "closeup_face")
        # b007 reuses b002 wide: tail window, NOT the source head window
        target7 = by_key["b007"].slot + 0.5
        clip_dur2 = probe_duration(B.resolve_clip(self.manifest, "b002"))
        sh7 = self.plan["b007"][0]
        self.assertAlmostEqual(sh7.offset, clip_dur2 - target7, places=2)
        self.assertNotEqual([s.spec() for s in self.plan["b007"]],
                            [s.spec() for s in self.plan["b002"]])

    def test_degenerate_reuse_tail_reframes_wide_as_closeup(self):
        # b068 (slot 13.1) and b035 (slot 18.1) reuse a 10 s clip: the tail
        # window would start at 0 — the same frame the source head starts
        # at — a verbatim replay (caught by the E2E replay gate in run 2).
        # A scripted wide crop is re-framed as a close-up of the same
        # moment instead.
        for key in ("b068", "b035"):
            sh = self.plan[key][0]
            self.assertEqual(sh.kind, "clip")
            self.assertAlmostEqual(sh.offset, 0.0, places=2)
            self.assertEqual(sh.crop, "closeup_face")
            self.assertIn("wide->closeup_face", sh.note)
        # Tail starting well after 0 keeps the scripted crop untouched.
        self.assertEqual(self.plan["b007"][0].crop, "wide")
        self.assertEqual(self.plan["b007"][0].note, "")
        self.assertEqual(self.plan["b017"][0].note, "")

    def test_plan_rejects_identical_shot_lists(self):
        def fake_beat(key, image_from, crop, slot):
            b = Beat(id=key, key=key, chapter=0, speaker="narrator", text="x",
                     scene="s", chars=[], image_from=image_from, crop=crop)
            return Segment("beat", slot, None, 0.0, beat=b, text="x", chapter=0)

        s1 = fake_beat("zx1", "b001", "wide", 5.0)
        s2 = fake_beat("zx2", "b001", "wide", 5.0)
        with self.assertRaises(PipelineError):
            B.plan_shots(self.ep, [s1, s2], self.manifest)

    def test_missing_clip_is_build_error(self):
        m = dict(self.manifest)
        m["clips"] = {k: v for k, v in self.manifest["clips"].items() if k != "b001"}
        with self.assertRaises(PipelineError) as cm:
            B.plan_shots(self.ep, self.segs, m)
        self.assertIn("b001", str(cm.exception))

    def test_cover_needs_no_still(self):
        # Covers used to come from the raw blocking still (a missing still
        # was a build error). Since 8 Des 2026 they come from the clip's
        # last painted frame, so planning succeeds with no stills at all.
        with tempfile.TemporaryDirectory() as td:
            m = dict(self.manifest)
            m["stills_dir"] = Path(td)  # empty: no still anywhere
            plan = B.plan_shots(self.ep, self.segs, m, allow_cover=True,
                                cover_justification="fixture: overflow beats memakai cover")
        self.assertEqual(plan["b002"][1].src.name, "cover_b002.png")

    def test_cover_fail_closed_without_allow_cover(self):
        # Wave 2 W2-04: tanpa --allow-cover, beat yang klipnya lebih pendek
        # dari slot harus gagal (bukan diam-diam diisi cover Ken Burns).
        with self.assertRaises(PipelineError) as cm:
            B.plan_shots(self.ep, self.segs, self.manifest)
        self.assertIn("cover", str(cm.exception).lower())

    def test_allow_cover_without_justification_fails_in_cmd(self):
        # --allow-cover tanpa --cover-justification ditolak cmd_blocking.
        from types import SimpleNamespace
        args = SimpleNamespace(part="1", plan_only=True, verify_only=False,
                               mix=None, work_dir=None, force=False,
                               allow_cover=True, cover_justification="")
        with self.assertRaises(PipelineError) as cm:
            B.cmd_blocking(self.ep, args)
        self.assertIn("justification", str(cm.exception).lower())

    def test_crop_filters(self):
        self.assertNotIn("crop=", B._clip_filter(B.Shot("clip", crop="wide")))
        self.assertIn("crop=675:1200", B._clip_filter(B.Shot("clip", crop="closeup_face")))
        self.assertIn("crop=540:960", B._clip_filter(B.Shot("clip", crop="detail")))

    def test_plan_summary_counts(self):
        s = B.plan_summary(self.plan)
        self.assertEqual(s["beats"], 98)
        self.assertGreater(s["overflow_beats"], 0)
        self.assertGreater(s["cover_seconds"], 0.0)


class FreezeReplayTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def _solid(self, name, dur=3.0, color="red"):
        p = self.dir / name
        _run_ffmpeg(["-f", "lavfi", "-i", f"color=c={color}:s=320x568:r=30:d={dur}",
                     "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                     str(p)], "solid")
        return p

    def _moving(self, name, dur=3.0):
        p = self.dir / name
        _run_ffmpeg(["-f", "lavfi", "-i", f"testsrc2=s=320x568:r=30:d={dur}",
                     "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                     str(p)], "moving")
        return p

    def test_detect_freeze_flags_frozen_video(self):
        p = self._solid("frozen.mp4")
        res = B.detect_freeze(p)
        self.assertFalse(res["ok"])
        self.assertGreaterEqual(res["max_run_s"], 2.0)

    def test_detect_freeze_passes_moving_video(self):
        p = self._moving("moving.mp4")
        res = B.detect_freeze(p)
        self.assertTrue(res["ok"])
        self.assertGreater(res["mean_diff"], 1.0)

    def test_freeze_check_skips_black_and_card_by_design(self):
        # Black beats and text cards are static BY DESIGN (a black screen
        # has no pixels to move; a card is a still with fades) — the gate
        # must not flag them. Found in the first E2E run: b004/b020/b027/
        # b070/b076 (black) and b009/b041/b042/b045/b061 (cards) were all
        # flagged before this rule existed.
        self.assertFalse(B.needs_freeze_check(
            [B.Shot("black", dur=3.4, beat_key="b020")]))
        self.assertFalse(B.needs_freeze_check(
            [B.Shot("card", dur=11.6, beat_key="b061", note="x")]))
        self.assertTrue(B.needs_freeze_check(
            [B.Shot("clip", dur=10.0, beat_key="b001")]))
        self.assertTrue(B.needs_freeze_check(
            [B.Shot("clip", dur=10.0, beat_key="b015"),
             B.Shot("cover", dur=4.7, beat_key="b015")]))

    def test_filter_intentional_stills_excuses_black_card_runs(self):
        fr = {"samples": 10, "mean_diff": 0.5, "max_run_s": 3.0,
              "runs": [(17.0, 2.5), (50.0, 3.0)], "ok": False}
        spans = [(16.5, 19.4, "black"), (48.0, 52.0, "image")]
        out = B.filter_intentional_stills(fr, spans)
        self.assertEqual(out["excused_runs"], [(17.0, 2.5)])
        self.assertEqual(out["runs"], [(50.0, 3.0)])
        self.assertFalse(out["ok"])
        out2 = B.filter_intentional_stills(
            {"samples": 10, "mean_diff": 0.5, "max_run_s": 2.5,
             "runs": [(17.0, 2.5)], "ok": False}, spans)
        self.assertTrue(out2["ok"])
        self.assertEqual(out2["max_run_s"], 0.0)

    def test_detect_freeze_flags_old_b026b_segment(self):
        # Regression control (audit correction 5): the OLD external segment
        # for b026b carries a ~12.6 s tpad freeze; the detector must catch it.
        old = WORK / "assembly" / "work" / "segments" / "seg_b026b.mp4"
        self.assertTrue(old.exists(), "old fixture segment missing")
        res = B.detect_freeze(old)
        self.assertFalse(res["ok"])
        self.assertGreaterEqual(res["max_run_s"], 10.0)

    def test_check_replay_flags_identical_pair(self):
        src = WORK / "clips" / "b001.mp4"
        f1 = self.dir / "a.mp4"
        f2 = self.dir / "b.mp4"
        shutil.copy(src, f1)
        shutil.copy(src, f2)
        plan = {"k1": [B.Shot("clip", src, 0.0, 3.0, beat_key="k1")],
                "k2": [B.Shot("clip", src, 0.0, 3.0, beat_key="k2")]}
        res = B.check_replay({"k1": f1, "k2": f2}, plan)
        self.assertFalse(res["ok"])
        self.assertTrue(res["pairs"][0]["identical"])

    def test_check_replay_passes_different_windows(self):
        src = WORK / "clips" / "b001.mp4"
        f1 = self.dir / "w1.mp4"
        f2 = self.dir / "w2.mp4"
        _run_ffmpeg(["-ss", "0", "-i", str(src), "-t", "3", "-c", "copy", str(f1)], "w1")
        _run_ffmpeg(["-ss", "6", "-i", str(src), "-t", "3", "-c", "copy", str(f2)], "w2")
        plan = {"k1": [B.Shot("clip", src, 0.0, 3.0, beat_key="k1")],
                "k2": [B.Shot("clip", src, 6.0, 3.0, beat_key="k2")]}
        res = B.check_replay({"k1": f1, "k2": f2}, plan)
        self.assertTrue(res["ok"])

    def test_check_replay_flags_old_b018_pair(self):
        # Regression control: the OLD build replayed b018's clip head window
        # for b018c — the two old segments start identically.
        old = WORK / "assembly" / "work" / "segments"
        f1, f2 = old / "seg_b018.mp4", old / "seg_b018c.mp4"
        self.assertTrue(f1.exists() and f2.exists(), "old fixture segments missing")
        src = WORK / "clips" / "b018.mp4"
        plan = {"b018": [B.Shot("clip", src, 0.0, 9.9, beat_key="b018")],
                "b018c": [B.Shot("clip", src, 0.0, 4.2, beat_key="b018c")]}
        res = B.check_replay({"b018": f1, "b018c": f2}, plan)
        self.assertFalse(res["ok"])

    def test_verify_piece_rejects_short_video_track(self):
        # Regression control (E2E run 3): the run-3 Part 1 file has a
        # 16.73 s video track (502 frames) inside a 193.33 s container.
        # verify_piece must fail it — duration is read from the VIDEO
        # stream, and the frame count must cover the expected duration.
        # (Preserved copy: run 4 overwrites the out/ file.)
        out = (WORK / "assembly" / "work" / "acceptance"
               / "defective_part1_run3.mp4")
        self.assertTrue(out.exists(), "run-3 defective fixture missing")
        ver = B.verify_piece(out, 193.333,
                             {"pct": 100.0, "fallback": [], "total": 22})
        self.assertFalse(ver["ok"])
        self.assertFalse(ver["checks"]["duration_matches"])
        self.assertFalse(ver["checks"]["video_frames_complete"])
        self.assertAlmostEqual(ver["duration"], 16.73, delta=0.1)
        self.assertEqual(ver["video_frames"], 502)

    def test_verify_piece_duration_policy(self):
        # Wave 2 W2-05: dengan policy, durasi aktual piece dicek terhadap
        # guideline/platform limit. Tanpa policy, cek dilewati (perilaku lama).
        from pipeline.common import duration_policy
        out = self.dir / "policy6.mp4"
        _run_ffmpeg(["-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=6",
                     "-f", "lavfi", "-i", "sine=frequency=440:d=6",
                     "-t", "6", "-c:v", "libx264", "-preset", "veryfast",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)],
                    "policy6")
        rep = {"pct": 100.0, "fallback": [], "total": 1}
        ver = B.verify_piece(out, 6.0, rep, policy=duration_policy())
        self.assertIn("duration_within_policy", ver["checks"])
        self.assertTrue(ver["checks"]["duration_within_policy"])
        ver2 = B.verify_piece(out, 6.0, rep)
        self.assertNotIn("duration_within_policy", ver2["checks"])
        # Piece 193 detik (fixture ep01 part 1) di atas platform limit 180:
        # cek policy gagal walau cek lain lolos.
        out193 = (WORK / "assembly" / "work" / "acceptance" / "out"
                  / "ep01_blocking_part1.mp4")
        ver3 = B.verify_piece(out193, 193.333, rep, policy=duration_policy())
        self.assertFalse(ver3["checks"]["duration_within_policy"])
        self.assertIn("platform limit", ver3.get("duration_policy", ""))

    def test_check_replay_flags_different_source_identical_content(self):
        # Release-audit finding 6, case (c): two beats from DIFFERENT
        # clip files with identical rendered content are still a replay.
        # The old check only paired beats sharing a source path, so this
        # pair was never compared at all.
        src = WORK / "clips" / "b001.mp4"
        fa = self.dir / "src_a.mp4"
        fb = self.dir / "src_b.mp4"
        shutil.copy(src, fa)
        shutil.copy(src, fb)
        plan = {"k1": [B.Shot("clip", fa, 0.0, 3.0, beat_key="k1")],
                "k2": [B.Shot("clip", fb, 0.0, 3.0, beat_key="k2")]}
        res = B.check_replay({"k1": fa, "k2": fb}, plan)
        self.assertFalse(res["ok"])
        self.assertTrue(res["pairs"][0]["identical"])
        self.assertEqual(res["pairs"][0]["beats"], ["k1", "k2"])

    def test_check_replay_passes_same_source_different_crop(self):
        # Release-audit finding 6, case (b): two beats sharing one source
        # clip but with DIFFERENT rendered content (wide vs close-up crop)
        # must PASS — the check is content-based, not path-based.
        src = WORK / "clips" / "b001.mp4"
        f1 = self.dir / "c1.mp4"
        f2 = self.dir / "c2.mp4"
        _run_ffmpeg(["-t", "3", "-i", str(src), "-c", "copy", str(f1)], "c1")
        _run_ffmpeg(["-t", "3", "-i", str(src),
                     "-vf", "crop=iw*0.5:ih*0.5:0:0,scale=320:568",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f2)], "c2")
        plan = {"k1": [B.Shot("clip", src, 0.0, 3.0, crop="wide", beat_key="k1")],
                "k2": [B.Shot("clip", src, 0.0, 3.0, crop="closeup_face",
                              beat_key="k2")]}
        res = B.check_replay({"k1": f1, "k2": f2}, plan)
        self.assertTrue(res["ok"])

    def test_check_replay_ignores_black_and_card_segments(self):
        # Black beats and text cards are static BY DESIGN: two black
        # screens (or two cards) would 'match' by content, so picture-less
        # segments are excluded from the replay check entirely.
        b1 = self._solid("black1.mp4", color="black")
        b2 = self._solid("black2.mp4", color="black")
        c1 = self._solid("card1.mp4", color="white")
        plan = {"k1": [B.Shot("black", dur=3.0, beat_key="k1")],
                "k2": [B.Shot("black", dur=3.0, beat_key="k2")],
                "k3": [B.Shot("card", dur=3.0, beat_key="k3", note="satu")]}
        res = B.check_replay({"k1": b1, "k2": b2, "k3": c1}, plan)
        self.assertTrue(res["ok"])
        self.assertEqual(res["pairs"], [])

    def test_check_replay_flags_long_identical_prefix_behind_different_tail(self):
        # Regression control (E2E run 2 hole): the run-2 b056/b058 segments
        # shared 10 s of verbatim clip (diff 0.0) then different Ken Burns
        # covers, so the old whole-span max rule (8.2) let them pass. A run
        # of >= 4 s of identical pictures in the same order is a replay
        # even when the tail differs.
        src = WORK / "clips" / "b001.mp4"
        other = WORK / "clips" / "b002.mp4"
        f1 = self.dir / "p1.mp4"
        f2 = self.dir / "p2.mp4"
        # Both files are 13 s, built with the same concat re-encode: the
        # first 10 s are the same b001 pictures (diff 0.0), the last 3 s
        # differ (b001 vs b002, diff ~23-29). The old whole-span rule
        # (mean ~6, max ~29) would pass this; only the run rule flags it.
        _run_ffmpeg(["-t", "10", "-i", str(src), "-t", "3", "-i", str(src),
                     "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f1)], "p1")
        _run_ffmpeg(["-t", "10", "-i", str(src), "-t", "3", "-i", str(other),
                     "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", str(f2)], "p2")
        plan = {"k1": [B.Shot("clip", src, 0.0, 13.0, beat_key="k1")],
                "k2": [B.Shot("clip", src, 0.0, 13.0, beat_key="k2")]}
        res = B.check_replay({"k1": f1, "k2": f2}, plan)
        self.assertFalse(res["ok"])
        self.assertTrue(res["pairs"][0]["identical"])
        self.assertGreaterEqual(res["pairs"][0]["max_run"], 4)


class VerifyOnlySidecarTest(unittest.TestCase):
    """Release-audit finding 1: --verify-only must validate the ACTUAL
    subtitle sidecar (<name>.subtitles.json); missing evidence must not
    PASS. The old path hardcoded pct=100.0."""

    OUT = WORK / "assembly" / "work" / "acceptance" / "out"
    MP4 = OUT / "ep01_blocking_part1.mp4"

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def _write(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_missing_sidecar_fails_closed(self):
        with self.assertRaises(PipelineError) as cm:
            B._read_subtitle_sidecar(self.dir, "nope")
        self.assertIn("tidak ada", str(cm.exception))

    def test_malformed_sidecar_fails_closed(self):
        self._write("bad.subtitles.json", "{bukan json")
        with self.assertRaises(PipelineError):
            B._read_subtitle_sidecar(self.dir, "bad")

    def test_sidecar_with_bad_fields_fails_closed(self):
        for bad in ('{"pct": "100", "fallback": [], "total": 21}',
                    '{"pct": 101.0, "fallback": [], "total": 21}',
                    '{"pct": 100.0, "fallback": "b001", "total": 21}',
                    '{"pct": 100.0, "fallback": [], "total": -1}',
                    '{"pct": 100.0, "fallback": [], "total": 21, "timed": "b001"}',
                    '{"fallback": [], "total": 21}',
                    '["pct", 100.0]'):
            self._write("x.subtitles.json", bad)
            with self.assertRaises(PipelineError, msg=bad):
                B._read_subtitle_sidecar(self.dir, "x")

    def test_real_sidecar_is_read_and_passes(self):
        # The real acceptance sidecar (pct 100.0, fallback [], total 21)
        # must be read as-is and pass the subtitle check on the real file.
        rep = B._read_subtitle_sidecar(self.OUT, "ep01_blocking_part1")
        self.assertEqual(rep["pct"], 100.0)
        self.assertEqual(rep["fallback"], [])
        self.assertEqual(rep["total"], 21)
        ver = B.verify_piece(self.MP4, 193.333, rep)
        self.assertTrue(ver["checks"]["subtitle_timed_ge_95pct"])
        self.assertTrue(ver["ok"])

    def test_doctored_sidecar_pct_50_fails_subtitle_check(self):
        # Same file, same evidence path — but a sidecar that says only
        # 50% timed must FAIL the subtitle check (the old hardcoded
        # pct=100 would have passed this).
        rep = dict(B._read_subtitle_sidecar(self.OUT, "ep01_blocking_part1"))
        rep["pct"] = 50.0
        rep["fallback"] = ["b001", "b002"]
        ver = B.verify_piece(self.MP4, 193.333, rep)
        self.assertFalse(ver["checks"]["subtitle_timed_ge_95pct"])
        self.assertFalse(ver["ok"])


class VerifyOnlyReportFileTest(unittest.TestCase):
    """Final-audit closure item 3: --verify-only must write its report to a
    SEPARATE per-piece file and NEVER overwrite the build acceptance_report.json.
    Runs the real cmd_blocking --verify-only --part 1 against the P0-8
    acceptance workdir (read-only media; only a new *.verify-only.json is
    written there, the build report bytes must be identical before/after)."""

    WORKDIR = WORK / "assembly" / "work" / "acceptance"

    def test_verify_only_writes_separate_file_and_leaves_build_report(self):
        import hashlib
        from types import SimpleNamespace
        report_path = self.WORKDIR / "acceptance_report.json"
        before = hashlib.sha256(report_path.read_bytes()).hexdigest()
        ep = Episode("juru-kunci", 1)
        args = SimpleNamespace(part="1", verify_only=True, plan_only=False,
                               mix=None, work_dir=str(self.WORKDIR), force=False,
                               allow_cover=True,
                               cover_justification="fixture: part 1 memakai cover")
        # Wave 2 W2-05: part 1 fixture ep01 berdurasi 193,33 detik, di atas
        # platform limit 180 detik, jadi acceptance run GAGAL pada cek
        # duration_within_policy (dulu cek ini tidak ada di verify_piece).
        # Yang diuji di sini tetap berlaku: laporan verify-only ditulis ke
        # file terpisah dan acceptance_report.json (build) tidak berubah.
        with self.assertRaises(PipelineError):
            B.cmd_blocking(ep, args)
        after = hashlib.sha256(report_path.read_bytes()).hexdigest()
        self.assertEqual(before, after,
                         "verify-only menimpa acceptance_report.json (build)")
        vo = self.WORKDIR / "ep01_blocking_part1.verify-only.json"
        self.assertTrue(vo.exists(), "laporan verify-only tidak ditulis")
        res = json.loads(vo.read_text(encoding="utf-8"))
        self.assertEqual(res["file"], "ep01_blocking_part1.mp4")
        self.assertFalse(res["ok"])
        self.assertFalse(res["checks"]["duration_within_policy"])
        self.assertIn("platform limit", res.get("duration_policy", ""))
        self.assertEqual(res["subtitle"]["pct"], 100.0)
        self.assertEqual(res["subtitle"]["fallback"], [])


class BuildIntegrationTest(unittest.TestCase):
    """Build two REAL segments from the ep01 fixtures: a plain trim and a
    clip + Ken Burns cover. Slow (~1-2 min ffmpeg); the E2E evidence."""

    def test_build_trim_and_cover_segments(self):
        ep = Episode("juru-kunci", 1)
        manifest = B.load_manifest(ep)
        segs = build_timeline(ep)
        plan = B.plan_shots(ep, segs, manifest, allow_cover=True,
                            cover_justification="fixture: b002 memakai cover")
        r = {**ep.render, "width": B.W, "height": B.H, "_size": (B.W, B.H)}
        with tempfile.TemporaryDirectory() as td:
            segdir = Path(td)
            by_key = {s.beat.key: s for s in segs if s.kind == "beat"}
            f1 = B.build_segment(ep, "b001", plan["b001"],
                                 by_key["b001"].slot + 0.5, segdir, r)
            self.assertAlmostEqual(B.probe_duration(f1), 7.3, delta=0.1)
            self.assertTrue(B.detect_freeze(f1)["ok"])
            f2 = B.build_segment(ep, "b002", plan["b002"],
                                 by_key["b002"].slot + 0.5, segdir, r)
            self.assertAlmostEqual(B.probe_duration(f2), 11.5, delta=0.1)
            fr = B.detect_freeze(f2)
            self.assertTrue(fr["ok"], f"b002 still run {fr['max_run_s']}s")
            # second build is a cache hit (same plan + duration)
            f2b = B.build_segment(ep, "b002", plan["b002"],
                                  by_key["b002"].slot + 0.5, segdir, r)
            self.assertEqual(f2, f2b)

    def test_mixed_segment_frames_are_colour_uniform(self):
        # Regression control (E2E run 3): b002 mixes a limited-range clip
        # trim with a full-range pc Ken Burns cover. Stream-copy concat
        # preserved the mixed frame properties, the join's filter graph
        # reconfigured at the first cover boundary and dropped 46 frames,
        # truncating the Part 1 video to 16.73 s of 193.33 s. A built
        # segment must be uniform bt601/tv on EVERY frame. (E2E run 4 also
        # found mixed SAR — source clips carry 1935:1936 — which the
        # concat filter refuses outright; hence the SAR check here too.)
        import json as _json
        import subprocess as _sp
        ep = Episode("juru-kunci", 1)
        manifest = B.load_manifest(ep)
        segs = build_timeline(ep)
        plan = B.plan_shots(ep, segs, manifest, allow_cover=True,
                            cover_justification="fixture: b002 memakai cover")
        r = {**ep.render, "width": B.W, "height": B.H, "_size": (B.W, B.H)}
        with tempfile.TemporaryDirectory() as td:
            segdir = Path(td)
            by_key = {s.beat.key: s for s in segs if s.kind == "beat"}
            f2 = B.build_segment(ep, "b002", plan["b002"],
                                 by_key["b002"].slot + 0.5, segdir, r)
            p = _sp.run(["ffprobe", "-v", "error", "-show_entries",
                         "frame=color_range,color_space,sample_aspect_ratio",
                         "-of", "csv=p=0",
                         str(f2)], capture_output=True, text=True)
            pairs = {tuple(ln.split(",")[:3]) for ln in p.stdout.splitlines()
                     if ln.strip()}
            # ffprobe csv orders the fields SAR, range, space. tv/bt470bg
            # (bt470bg is ffprobe's name for bt601) on every frame, SAR
            # 1:1 (source clips carry 1935:1936; the concat filter refuses
            # mixed SAR).
            self.assertEqual(pairs, {("1:1", "tv", "bt470bg")},
                             f"mixed frames: {pairs}")


class Wide16x9Test(unittest.TestCase):
    """The 16:9 long (references/14 §9, Bil 8 Des 2026): blurred-pillarbox
    video stage, same cues/mix/loudness as the vertical full."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def _src(self, name, spec):
        p = self.dir / name
        _run_ffmpeg(["-f", "lavfi", "-i", spec,
                     "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                     str(p)], name)
        return p

    def _frame(self, video, t, name):
        p = self.dir / name
        _run_ffmpeg(["-ss", str(t), "-i", str(video), "-frames:v", "1", "-y", str(p)],
                    f"frame {name}")
        return p

    @staticmethod
    def _mean_diff(im1, im2):
        from PIL import ImageChops, ImageStat
        return ImageStat.Stat(ImageChops.difference(im1, im2)).mean[0]

    @staticmethod
    def _sharpness(im):
        # Mean abs diff against a 1 px right-shifted copy: high for sharp
        # pictures, near zero for blurred fill.
        from PIL import Image, ImageChops, ImageStat
        shifted = im.transform(im.size, Image.AFFINE, (1, 0, -1, 0, 1, 0))
        return ImageStat.Stat(ImageChops.difference(im, shifted)).mean[0]

    def test_pillarbox_filter_geometry(self):
        # Pixel evidence, not filter-chain reading: the output frame is
        # 1920x1080, the centre 608 px reproduce the source frame, the
        # sides are non-black blurred fill.
        from PIL import Image, ImageStat
        from pipeline.common import probe_duration
        src = self._src("grad.mp4", "gradients=size=320x568:rate=30:duration=3.0")
        out = B.to_16x9(src, self.dir / "wide")
        self.assertAlmostEqual(probe_duration(out), 3.0, delta=0.1)
        info = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=width,height,r_frame_rate", "-of", "json", str(out)],
            capture_output=True, text=True).stdout)
        v = info["streams"][0]
        self.assertEqual((v["width"], v["height"]), (1920, 1080))
        self.assertTrue(v["r_frame_rate"].startswith("30"))
        src_fr = Image.open(self._frame(src, 1, "src.png")).convert("L")
        out_fr = Image.open(self._frame(out, 1, "out.png")).convert("L")
        centre = out_fr.crop((656, 0, 656 + 608, 1080))
        expect = src_fr.resize((608, 1080), Image.LANCZOS)
        # Same picture in the centre (not stretched, not cropped): the
        # only differences are scaler + re-encode noise.
        self.assertLess(self._mean_diff(centre, expect), 15.0)
        # Sides are fill, not black bars.
        left = out_fr.crop((0, 0, 200, 1080))
        self.assertGreater(ImageStat.Stat(left).mean[0], 10.0)
        # Sides are blurred: far less high-frequency content than the
        # sharp centre (testsrc2 source, full of fine detail).
        src2 = self._src("detail.mp4", "testsrc2=size=320x568:rate=30:duration=3.0")
        out2 = B.to_16x9(src2, self.dir / "wide2")
        fr2 = Image.open(self._frame(out2, 1, "out2.png")).convert("L")
        side = fr2.crop((0, 0, 400, 1080))
        cent = fr2.crop((656, 0, 656 + 608, 1080))
        self.assertLess(self._sharpness(side), self._sharpness(cent) * 0.5)
        # Second conversion is a cache hit (same source + treatment).
        self.assertEqual(B.to_16x9(src, self.dir / "wide"), out)

    def test_subtitle_cues_identical_between_vertical_and_16x9(self):
        # The 16:9 long uses the SAME Whisper-timed cue list as the
        # vertical full: same count, same times, same text. Only the ASS
        # header (PlayRes) and margins differ.
        from pipeline.vertical import cues_report, write_ass
        ep = Episode("juru-kunci", 1)
        segs = build_timeline(ep)
        cold = [s for s in segs if s.kind == "beat" and s.beat.key in ("b001", "b002", "b003")]
        a = cold[0].start
        rel = []
        for s in cold:
            c = copy(s)
            c.start = s.start - a
            rel.append(c)
        cue_list, _report = cues_report(rel, ep)
        self.assertGreater(len(cue_list), 0)
        pv = self.dir / "v.ass"
        p16 = self.dir / "w.ass"
        write_ass(pv, cue_list, "Juru Kunci · Eps 1", 30.0)
        write_ass(p16, cue_list, "Juru Kunci · Eps 1", 30.0,
                  width=B.W16, height=B.H16, sub_margin_v=120,
                  sub_margin_l=200, sub_margin_r=200, label_margin_v=60)
        tv = pv.read_text(encoding="utf-8")
        t16 = p16.read_text(encoding="utf-8")
        self.assertIn("PlayResX: 1080", tv)
        self.assertIn("PlayResX: 1920", t16)
        self.assertIn("PlayResY: 1080", t16)

        def subs(text):
            return [ln for ln in text.splitlines()
                    if ln.startswith("Dialogue:") and ",Sub," in ln]
        self.assertEqual(subs(tv), subs(t16))

    def test_verify_piece_16x9_runs_loudness_gates(self):
        # verify_piece with size=(1920, 1080) must check THAT geometry and
        # run the loudness/true-peak gates on the 16:9 file itself (not on
        # a vertical proxy). The tone level is not asserted, only that
        # each gate's result matches the measurement it ran on.
        out = self.dir / "wide.mp4"
        _run_ffmpeg(["-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=2",
                     "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                     "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
                     "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)], "wide")
        rep = {"pct": 100.0, "fallback": [], "total": 1}
        ver = B.verify_piece(out, 2.0, rep, size=(B.W16, B.H16))
        self.assertTrue(ver["checks"]["geometry_1920x1080_30fps"])
        self.assertTrue(ver["checks"]["duration_matches"])
        L = ver["loudness"]
        self.assertIsInstance(L["I"], float)
        self.assertIsInstance(L["TP"], float)
        self.assertEqual(ver["checks"]["loudness_in_band"], abs(L["I"] + 14.0) <= 1.0)
        self.assertEqual(ver["checks"]["true_peak_ok"], L["TP"] <= -1.5)
        # The same file must FAIL the vertical geometry check.
        ver_v = B.verify_piece(out, 2.0, rep, size=(B.W, B.H))
        self.assertFalse(ver_v["checks"]["geometry_1080x1920_30fps"])


if __name__ == "__main__":
    unittest.main()
