"""Tests for the dialogue policy (P1-3, C05).

Covers plan §G P1-3: `dialogue_mode` field exists (locked enum vo|direct|reaction
from the plan's C05 row), `check` WARNS (never fails) on image dialogue beats
without a recorded mode, and review Creative QC carries one aggregate finding
for unrecorded dialogue coverage.

Fixtures use temp copies of the real ep01 script (same pattern as
test_continuity.py); the real fixtures are never modified.
Run: `python3 -m unittest tests.test_dialogue -v`
"""
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

import pipeline.common as common
from pipeline.common import DIALOGUE_MODES, Beat, Episode
from pipeline.prompts import continuity_issues, format_issues
from pipeline.review import LAYER_CREATIVE, dialogue_findings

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


def _mutate_script(dst, fn):
    p = dst / "episodes" / "ep01" / "script.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(data)
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _dialogue_beats(data):
    """(speaker != narrator, has text) beats of the ep01 script dict."""
    return [b for ch in data["parts"] for b in ch["beats"]
            if str(b.get("speaker", "narrator")).lower() != "narrator" and b.get("text")]


def _set_mode(data, mode):
    for b in _dialogue_beats(data):
        if b.get("visual", "image") == "image":
            b["dialogue_mode"] = mode


def _dialogue_warnings(issues):
    return [x for x in issues if "dialogue_mode" in x]


class DialogueModeTest(unittest.TestCase):
    def test_enum_is_locked_to_plan(self):
        # Plan C05 row (§C): dialogue_mode: vo|direct|reaction. The task brief's
        # example set is not used; the plan's locked spec wins.
        self.assertEqual(DIALOGUE_MODES, ("vo", "direct", "reaction"))

    def test_beat_property(self):
        base = dict(id="b001", key="b001", chapter=0, speaker="sekar",
                    text="Hai.", scene="", chars=[])
        self.assertEqual(Beat(**base, raw={"dialogue_mode": "direct"}).dialogue_mode, "direct")
        self.assertEqual(Beat(**base, raw={"dialogue_mode": "VO"}).dialogue_mode, "vo")
        self.assertEqual(Beat(**base, raw={}).dialogue_mode, "")
        # unknown values pass through raw; validation warns, it does not rewrite
        self.assertEqual(Beat(**base, raw={"dialogue_mode": "lip_sync"}).dialogue_mode, "lip_sync")


class DialogueCheckTest(unittest.TestCase):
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

    def test_warns_on_dialogue_without_mode(self):
        # ep01 has 15 dialogue beats on image shots (18 dialogue beats minus the
        # 3 text_card rule cards b041/b042/b045, which need no mode), aggregated
        # once per part like the other format warnings: 3 + 5 + 5 + 2.
        ep = self._temp_episode()
        warns = _dialogue_warnings(format_issues(ep))
        self.assertEqual(len(warns), 4)
        self.assertIn("Part 1: 3 beat dialog tanpa dialogue_mode", warns[0])
        self.assertIn("b011", warns[0])
        self.assertIn("Part 2: 5 beat dialog tanpa dialogue_mode", warns[1])
        self.assertIn("Part 4: 2 beat dialog tanpa dialogue_mode", warns[3])
        for card in ("b041", "b042", "b045"):
            self.assertTrue(all(card not in w for w in warns))

    def test_silent_when_all_modes_declared(self):
        ep = self._temp_episode(lambda d: _set_mode(d, "vo"))
        self.assertEqual(_dialogue_warnings(format_issues(ep)), [])

    def test_warns_on_unknown_mode(self):
        def mutate(d):
            _set_mode(d, "vo")
            _dialogue_beats(d)[0]["dialogue_mode"] = "lip_sync"
        ep = self._temp_episode(mutate)
        warns = _dialogue_warnings(format_issues(ep))
        self.assertEqual(len(warns), 1)
        self.assertIn("tidak dikenal", warns[0])
        self.assertIn("lip_sync", warns[0])

    def test_dialogue_never_fails_check(self):
        # The warning is a warning: it adds zero errors to the check gate.
        ep = self._temp_episode()
        self.assertEqual(continuity_issues(ep), [])
        self.assertTrue(_dialogue_warnings(format_issues(ep)))

    def test_narrator_beats_never_warned(self):
        # 80 narrator beats in ep01 have no mode and must stay silent: the only
        # dialogue warnings are the 4 per-part aggregates (15 beats total).
        ep = self._temp_episode()
        warns = _dialogue_warnings(format_issues(ep))
        self.assertEqual(len(warns), 4)
        total = sum(int(w.split("beat dialog")[0].split(": ")[1]) for w in warns)
        self.assertEqual(total, 15)


class DialogueReviewTest(unittest.TestCase):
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

    def test_finding_when_modes_missing(self):
        ep = self._temp_episode()
        found = dialogue_findings(ep, {})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["layer"], LAYER_CREATIVE)
        self.assertEqual(found[0]["severity"], "major")
        self.assertIn("15 beat dialog tanpa dialogue_mode", found[0]["evidence"])

    def test_no_finding_when_all_declared(self):
        ep = self._temp_episode(lambda d: _set_mode(d, "reaction"))
        self.assertEqual(dialogue_findings(ep, {}), [])

    def test_finding_on_unknown_mode(self):
        def mutate(d):
            _set_mode(d, "vo")
            _dialogue_beats(d)[0]["dialogue_mode"] = "ots"
        ep = self._temp_episode(mutate)
        found = dialogue_findings(ep, {})
        self.assertEqual(len(found), 1)
        self.assertIn("tidak dikenal", found[0]["evidence"])


if __name__ == "__main__":
    unittest.main()
