"""Regression tests for the continuity manifest (P0-4, A09).

Covers plan §G P0-4 and §H F3: `check` passes the clean ep01/ep04 fixtures and
fails deliberately broken copies (missing reference image, undeclared prop state
change, unrecorded consecutive reuse, cross-location_time reuse without a reason,
invalid enum values, reveal without timing).

Broken copies are built in a temp dir (a copied story + a mutated script.yaml);
the real fixtures are never modified. Run: `python3 -m unittest tests.test_continuity -v`
"""
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

import pipeline.common as common
from pipeline.common import Episode
from pipeline.prompts import continuity_issues, continuity_warnings

REPO = Path(__file__).resolve().parent.parent


def _copy_story(tmp):
    """Copy story.yaml + ep01 script.yaml + character refs into a temp story dir."""
    src = REPO / "stories" / "juru-kunci"
    dst = Path(tmp) / "stories" / "juru-kunci"
    shutil.copytree(src / "characters", dst / "characters")
    (dst / "episodes" / "ep01").mkdir(parents=True)
    (dst / "episodes" / "ep04").mkdir(parents=True)
    shutil.copy2(src / "story.yaml", dst / "story.yaml")
    shutil.copy2(src / "episodes" / "ep01" / "script.yaml",
                 dst / "episodes" / "ep01" / "script.yaml")
    shutil.copy2(src / "episodes" / "ep04" / "script.yaml",
                 dst / "episodes" / "ep04" / "script.yaml")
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


class ContinuityTest(unittest.TestCase):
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

    # -- clean fixtures (F3) -------------------------------------------------
    def test_clean_ep01_passes(self):
        ep = Episode("juru-kunci", "ep01")
        self.assertEqual(continuity_issues(ep), [])
        # C02 gap warga is closed (reference image landed 2026-12-08): no warning
        self.assertFalse(any("warga" in w for w in continuity_warnings(ep)))

    def test_clean_ep04_passes(self):
        ep = Episode("juru-kunci", "ep04")
        self.assertEqual(continuity_issues(ep), [])
        # C02 gap lurah is closed (reference image + story.yaml field, 2026-12-08)
        self.assertFalse(any("lurah" in w for w in continuity_warnings(ep)))

    def test_all_reference_gaps_closed(self):
        # C02/P1-6: all three gaps closed 2026-12-08 (Flow images landed in
        # stories/juru-kunci/characters/); the dict stays empty until a new gap
        # is recorded, and every character in story.yaml has its file present.
        from pipeline.prompts import OPEN_REFERENCE_GAPS
        self.assertEqual(OPEN_REFERENCE_GAPS, {})
        for name in ("warga", "penunggu", "lurah"):
            self.assertTrue((self.story_dir / "characters" / f"{name}.png").exists(), name)

    def test_recorded_gap_still_warns_not_errors(self):
        # P1-6 mechanism, kept after the gaps closed: a missing reference that
        # IS a recorded open gap warns (with its reason), it is not an error.
        import pipeline.prompts as prompts
        story_path = self.story_dir / "story.yaml"
        data = yaml.safe_load(story_path.read_text(encoding="utf-8"))
        data["characters"].append({
            "name": "hantu_baru", "display_name": "Hantu Baru",
            "character_block": "A ghost",
            "reference": "characters/hantu_baru.png",
        })
        story_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                              encoding="utf-8")
        old = prompts.OPEN_REFERENCE_GAPS
        prompts.OPEN_REFERENCE_GAPS = {
            "hantu_baru": {"reason": "test gap", "plan": "test"},
        }
        self.addCleanup(setattr, prompts, "OPEN_REFERENCE_GAPS", old)
        def mutate(d):
            _beat(d, "b002")["characters_in_scene"] = [{"name": "hantu_baru", "position": "center"}]
        ep = self._temp_episode(mutate)
        self.assertEqual(continuity_issues(ep), [])
        self.assertTrue([w for w in continuity_warnings(ep)
                         if "hantu_baru" in w and "test gap" in w], continuity_warnings(ep))

    def test_unrecorded_missing_reference_fails(self):
        # P1-6: a missing reference that is NOT a recorded open gap is an error
        story_path = self.story_dir / "story.yaml"
        data = yaml.safe_load(story_path.read_text(encoding="utf-8"))
        data["characters"].append({
            "name": "hantu_baru", "display_name": "Hantu Baru",
            "character_block": "A ghost",
            "reference": "characters/hantu_baru.png",
        })
        story_path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                              encoding="utf-8")
        def mutate(d):
            _beat(d, "b002")["characters_in_scene"] = [{"name": "hantu_baru", "position": "center"}]
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "hantu_baru" in e and "reference image" in e], errs)

    def test_non_consecutive_reuse_needs_no_reason(self):
        # b007 reuses b002 but not consecutively: no error, no recorded reason needed
        ep = Episode("juru-kunci", "ep01")
        self.assertFalse([e for e in continuity_issues(ep) if e.startswith("b007:")])

    def test_missing_intent_is_warning_not_error(self):
        ep = Episode("juru-kunci", "ep01")
        self.assertEqual(continuity_issues(ep), [])
        self.assertTrue(any("tanpa intent" in w for w in continuity_warnings(ep)))

    # -- broken copies: characters / reference images -------------------------
    def test_unknown_character_fails(self):
        def mutate(data):
            _beat(data, "b002")["characters_in_scene"] = [{"name": "hantu", "position": "center"}]
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "hantu" in e and "tidak ada di story.yaml" in e], errs)

    def test_missing_reference_image_fails(self):
        (self.story_dir / "characters" / "bayu.png").unlink()
        ep = Episode("juru-kunci", "ep01")
        errs = continuity_issues(ep)
        bayu = [e for e in errs if "bayu" in e and "reference image" in e]
        self.assertTrue(bayu, errs)
        # the recorded open gap (warga) still only warns
        self.assertFalse([e for e in errs if "warga" in e], errs)

    # -- broken copies: prop state changes ------------------------------------
    def _prop_change(self, data, transition=None, action=None):
        _beat(data, "b002")["props"] = [{"name": "sesaji", "state": "on-ground",
                                         "owner": "bayu", "location": "tanah_makam"}]
        b3 = _beat(data, "b003")
        b3["props"] = [{"name": "sesaji", "state": "in-hand",
                        "owner": "bayu", "location": "tangan_bayu"}]
        if transition is not None:
            b3["transition"] = transition
        if action is not None:
            b3["action"] = action

    def test_prop_state_change_without_transition_fails(self):
        errs = continuity_issues(self._temp_episode(self._prop_change))
        self.assertTrue([e for e in errs if "sesaji" in e and "on-ground -> in-hand" in e], errs)

    def test_prop_state_change_with_implied_transition_passes(self):
        ep = self._temp_episode(lambda d: self._prop_change(d, transition="implied"))
        self.assertFalse([e for e in continuity_issues(ep) if "sesaji" in e])

    def test_prop_state_change_with_action_passes(self):
        ep = self._temp_episode(lambda d: self._prop_change(d, action="mengambil sesaji dari tanah"))
        self.assertFalse([e for e in continuity_issues(ep) if "sesaji" in e])

    def test_prop_invalid_state_fails(self):
        def mutate(data):
            _beat(data, "b002")["props"] = [{"name": "sesaji", "state": "melayang"}]
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "melayang" in e], errs)

    def test_prop_unknown_owner_fails(self):
        def mutate(data):
            _beat(data, "b002")["props"] = [{"name": "sesaji", "state": "on-ground",
                                             "owner": "hantu"}]
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "hantu" in e], errs)

    # -- broken copies: reuse --------------------------------------------------
    def test_consecutive_reuse_without_reason_fails(self):
        def mutate(data):
            _beat(data, "b017").pop("reuse_reason", None)
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if e.startswith("b017:") and "reuse_reason" in e], errs)

    def test_cross_location_time_reuse_without_reason_fails(self):
        def mutate(data):
            _beat(data, "b017").pop("reuse_reason", None)
            _beat(data, "b017")["location_time"] = {"location": "gerbang_makam", "time": "night"}
            _beat(data, "b016")["location_time"] = {"location": "rumah_mbah_karto", "time": "day"}
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if e.startswith("b017:") and "location_time" in e], errs)

    def test_cross_location_time_reuse_with_reason_passes(self):
        def mutate(data):
            _beat(data, "b017")["location_time"] = {"location": "gerbang_makam", "time": "night"}
            _beat(data, "b016")["location_time"] = {"location": "rumah_mbah_karto", "time": "day"}
        ep = self._temp_episode(mutate)
        self.assertFalse([e for e in continuity_issues(ep) if e.startswith("b017:")])

    # -- broken copies: enums, wardrobe, reveal -------------------------------
    def test_invalid_shot_type_fails(self):
        def mutate(data):
            _beat(data, "b002")["shot_type"] = "bogus"
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "shot_type" in e and "bogus" in e], errs)

    def test_invalid_intent_fails(self):
        def mutate(data):
            _beat(data, "b002")["intent"] = "bogus"
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "intent" in e and "bogus" in e], errs)

    def test_invalid_transition_fails(self):
        def mutate(data):
            _beat(data, "b002")["transition"] = "bogus"
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "transition" in e and "bogus" in e], errs)

    def test_wardrobe_unknown_character_fails(self):
        def mutate(data):
            _beat(data, "b002")["wardrobe"] = {"hantu": "jubah hitam"}
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "wardrobe" in e and "hantu" in e], errs)

    def test_reveal_without_timing_fails(self):
        def mutate(data):
            _beat(data, "b002")["reveal_type"] = "turn-and-smile"
        errs = continuity_issues(self._temp_episode(mutate))
        self.assertTrue([e for e in errs if "reveal_type" in e and "reveal_timing" in e], errs)

    def test_reveal_with_timing_passes(self):
        def mutate(data):
            _beat(data, "b002")["reveal_type"] = "turn-and-smile"
            _beat(data, "b002")["reveal_timing"] = "b002 @ 00:05"
        ep = self._temp_episode(mutate)
        self.assertFalse([e for e in continuity_issues(ep) if "reveal" in e])


if __name__ == "__main__":
    unittest.main()
