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


class BlockingPlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ep = Episode("juru-kunci", 1)
        cls.manifest = B.load_manifest(cls.ep)
        cls.segs = build_timeline(cls.ep)
        cls.plan = B.plan_shots(cls.ep, cls.segs, cls.manifest)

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
        self.assertEqual(shots[1].src.name, "b015.png")

    def test_long_overflow_cover_splits_at_8s(self):
        # b038b: slot 25.8 -> target 26.3 = 10.0 clip (tail of b037) + 8 + 8 + 0.3 cover
        shots = self.plan["b038b"]
        kinds = [sh.kind for sh in shots]
        self.assertEqual(kinds, ["clip", "cover", "cover", "cover"])
        self.assertTrue(all(sh.dur <= 8.0 + 1e-9 for sh in shots if sh.kind == "cover"))
        self.assertEqual(shots[1].src.name, "b037.png")  # b038b.png missing -> fallback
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

    def test_missing_cover_still_is_build_error(self):
        with tempfile.TemporaryDirectory() as td:
            m = dict(self.manifest)
            m["stills_dir"] = Path(td)  # empty: no still anywhere
            with self.assertRaises(PipelineError) as cm:
                B.plan_shots(self.ep, self.segs, m)
            self.assertIn("b002", str(cm.exception))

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


class BuildIntegrationTest(unittest.TestCase):
    """Build two REAL segments from the ep01 fixtures: a plain trim and a
    clip + Ken Burns cover. Slow (~1-2 min ffmpeg); the E2E evidence."""

    def test_build_trim_and_cover_segments(self):
        ep = Episode("juru-kunci", 1)
        manifest = B.load_manifest(ep)
        segs = build_timeline(ep)
        plan = B.plan_shots(ep, segs, manifest)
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
        plan = B.plan_shots(ep, segs, manifest)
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


if __name__ == "__main__":
    unittest.main()
