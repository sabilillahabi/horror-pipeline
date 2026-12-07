"""Regression tests for the P1-2 reuse gate (C07).

Plan §F P1-2 + §G: `check` FAILS on consecutive same-source reuse WITHOUT a
recorded `reuse_reason`; a recorded reason passes; an intra-beat wide/medium
split (one beat, one image, long slot) must NOT trigger the check.

The gate lives in exactly one place: `_continuity_findings` in
pipeline/prompts.py (error). The old `run_len == 2` warning in `format_issues`
was removed by P1-2 because it fired even on recorded reuse, contradicting
"reuse_reason yang tercatat lolos".

Broken copies are built in a temp dir (a copied story + a mutated script.yaml);
the real fixtures are never modified. Run: `python3 -m unittest tests.test_reuse_gate -v`
"""
import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import yaml

import pipeline.common as common
from pipeline.common import Episode
from pipeline.prompts import cmd_check, continuity_issues, format_issues

REPO = Path(__file__).resolve().parent.parent


def _copy_story(tmp):
    """Copy story.yaml + ep01 script.yaml + character refs into a temp story dir."""
    src = REPO / "stories" / "juru-kunci"
    dst = Path(tmp) / "stories" / "juru-kunci"
    shutil.copytree(src / "characters", dst / "characters")
    (dst / "episodes" / "ep01").mkdir(parents=True)
    shutil.copy2(src / "story.yaml", dst / "story.yaml")
    shutil.copy2(src / "episodes" / "ep01" / "script.yaml",
                 dst / "episodes" / "ep01" / "script.yaml")
    return dst


def _beat(data, key):
    for ch in data["parts"]:
        for b in ch["beats"]:
            if str(b["id"]) == key:
                return b
    raise KeyError(key)


def _mutate_script(dst, fn):
    p = dst / "episodes" / "ep01" / "script.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


class ReuseGateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._orig_stories = common.STORIES
        self.story_dir = _copy_story(self._tmp.name)
        common.STORIES = Path(self._tmp.name) / "stories"
        self.addCleanup(setattr, common, "STORIES", self._orig_stories)

    def _temp_episode(self, mutate=None):
        if mutate is not None:
            _mutate_script(self.story_dir, mutate)
        return Episode("juru-kunci", "ep01")

    # -- recorded reuse passes silently (P1-2: "reuse_reason yang tercatat lolos") --
    def test_recorded_consecutive_reuse_passes_silently(self):
        # b017 reuses b016 consecutively with reuse_reason recorded (real fixture)
        ep = Episode("juru-kunci", "ep01")
        self.assertEqual(continuity_issues(ep), [])
        berurutan = [w for w in format_issues(ep) if "berurutan" in w]
        self.assertEqual(berurutan, [], berurutan)

    # -- unrecorded consecutive reuse FAILS the gate (and only the gate) ---------
    def test_unrecorded_consecutive_reuse_fails_gate(self):
        def mutate(data):
            _beat(data, "b017").pop("reuse_reason", None)
        ep = self._temp_episode(mutate)
        errs = continuity_issues(ep)
        self.assertTrue([e for e in errs if e.startswith("b017:")
                         and "reuse_reason" in e], errs)
        # no duplicate warning: the old run_len warning is gone, the error is the gate
        self.assertEqual([w for w in format_issues(ep) if "berurutan" in w], [])

    def test_cmd_check_fails_on_unrecorded_consecutive_reuse(self):
        # end-to-end proof at the real `horror.py check` level (negative fixture)
        def mutate(data):
            _beat(data, "b017").pop("reuse_reason", None)
        ep = self._temp_episode(mutate)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cmd_check(ep, None)
        self.assertEqual(rc, 1)
        self.assertIn("b017: reuse berurutan", buf.getvalue())

    def test_cmd_check_passes_real_ep01(self):
        # the real fixture (all reuse recorded) still passes check
        common.STORIES = REPO / "stories"
        try:
            ep = Episode("juru-kunci", "ep01")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = cmd_check(ep, None)
            self.assertEqual(rc, 0)
        finally:
            common.STORIES = Path(self._tmp.name) / "stories"

    # -- intra-beat wide/medium split must NOT trigger the check ----------------
    def test_intra_beat_split_does_not_trigger(self):
        # b002 has its own image; stretch its text to ~60 words (~30 s narration,
        # slot >> max_shot 12 s) so render.py splits it into alternating
        # wide/medium shots of the SAME image. One beat, one image: not reuse.
        def mutate(data):
            _beat(data, "b002")["text"] = " ".join(["kata"] * 60)
        ep = self._temp_episode(mutate)
        self.assertFalse([e for e in continuity_issues(ep) if e.startswith("b002:")])
        self.assertFalse([w for w in format_issues(ep) if "b002" in w and "berurutan" in w])


if __name__ == "__main__":
    unittest.main()
