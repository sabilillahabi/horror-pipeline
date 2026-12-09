"""Wave 2 regression + negative tests - Shared Pipeline Reliability (P0).

18 kasus dari §5 review Jepeng (10 Des 2026 01:09 WIB):
1. valid one-shot assembly; 2. valid serial assembly; 3. missing footage
manifest; 4. missing source reference; 5. assembly window di luar approved
range; 6. revalidation terhadap corrected source range; 7. punch-in replay
tanpa creative justification; 8. intentional artistic repetition dengan
justification; 9. missing Maker Creative QC; 10. missing Independent
Creative QC; 11. unresolved material Creative finding; 12. founder
exception dengan known limitations; 13. invalid exception untuk uninspected
footage; 14. duration melebihi configured guideline; 15. duration melebihi
applicable platform constraint; 16. final artifact berubah setelah QC;
17. attempted release melalui alternate production path; 18. existing
serial regression cases (di test_qc.py / test_blocking.py, dirujuk di sini).

Semua fixture sintetis di temp dir; tidak ada episode yang di-regenerate,
tidak ada baseline historis yang diubah. Run:
`python3 -m unittest tests.test_wave2 -v`
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pipeline.review as review
from pipeline.common import duration_policy


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _qc_record(reviewer, sha, verdict="PASS", findings=None):
    return {"reviewer": reviewer, "reviewed_at": "2026-12-10T00:00:00",
            "output_sha256": sha, "verdict": verdict,
            "findings": findings or []}


def _founder_decision(sha, decision="APPROVED"):
    return {"decision": decision, "by": "Sabil", "date": "2026-12-10",
            "applies_to": sha, "known_limitations": []}


def _founder_exception(sha, scope="duration", extra=None):
    d = {"episode": "test ep99", "scope": scope,
         "reason": "durasi 176,57 dtk diterima sadar (kasus Jahitan Terakhir)",
         "known_limitations": ["durasi 1,57 dtk di atas guideline"],
         "approved_by": "Sabil", "date": "2026-12-10", "applies_to": sha,
         "original_verdict": "NEEDS_FIX", "exception_decision": "APPROVED"}
    if extra:
        d.update(extra)
    return d


def _manifest_row(beat, source, src_in, dur, op="clip", crop="wide",
                  approved=None, justification="", reuse=False):
    ai, ao = approved if approved is not None else (0.0, 30.0)
    return {"beat": beat, "source_video": source, "source_image": "",
            "approved_in": ai, "approved_out": ao,
            "asm_in": src_in, "asm_out": src_in + dur,
            "op": op, "speed": 1.0, "crop": crop, "reuse": reuse,
            "justification": justification, "narrative_function": "test"}


class OneShotFixture:
    """Work dir one-shot sintetis yang valid: 2 beat, timeline 16 detik,
    manifest cocok dengan seg plan, record QC PASS, founder APPROVED."""

    def __init__(self, td: Path, total=16.0):
        self.work = td / "work"
        (self.work / "segments").mkdir(parents=True)
        self.out = td / "final.mp4"
        self.out.write_bytes(b"vid-final")
        self.sha = _sha(b"vid-final")
        self.srt = td / "final.srt"
        self.srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nMalam.\n",
                            encoding="utf-8")
        (self.work / "timeline.json").write_text(json.dumps({
            "total": total, "segments": ["b01", "b02"],
            "silence_windows": [], "silence_checks": []}), encoding="utf-8")
        for beat, dur in (("b01", 8.0), ("b02", 8.0)):
            (self.work / "segments" / f"seg_{beat}.plan.json").write_text(
                json.dumps({"v": 3,
                            "shots": [["clip", f"clips/{beat}.mp4", 0.0, dur,
                                       "wide", "", ""]],
                            "target": dur}), encoding="utf-8")
        self.rows = [_manifest_row("b01", "clips/b01.mp4", 0.0, 8.0),
                     _manifest_row("b02", "clips/b02.mp4", 0.0, 8.0)]
        self.write_manifest()
        self.write_records()

    def write_manifest(self):
        (self.work / review.FOOTAGE_MANIFEST_FILE).write_text(
            json.dumps({"rows": self.rows}), encoding="utf-8")

    def write_records(self, maker=True, independent=True):
        if maker:
            (self.work / review.CREATIVE_QC_FILES["maker"]).write_text(
                json.dumps(_qc_record("Aboy", self.sha)), encoding="utf-8")
        if independent:
            (self.work / review.CREATIVE_QC_FILES["independent"]).write_text(
                json.dumps(_qc_record("Jepeng", self.sha)), encoding="utf-8")
        (self.work / review.FOUNDER_DECISION_FILE).write_text(
            json.dumps(_founder_decision(self.sha)), encoding="utf-8")

    def gate(self, **kw):
        return review.validate_oneshot_assembly(
            self.work, self.out, srt=self.srt, record_dir=self.work, **kw)


class TestWave2OneShot(unittest.TestCase):
    def test_01_valid_oneshot_assembly_passes(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])
            self.assertEqual(res["layers"]["technical"], "PASS")
            self.assertEqual(res["layers"]["creative"], "PASS")
            self.assertEqual(res["founder"]["status"], "PASS")

    def test_03_missing_footage_manifest_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            (fx.work / review.FOOTAGE_MANIFEST_FILE).unlink()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("manifest" in r.lower()
                                for f in res["findings"]["technical"]
                                for r in [f["evidence"]]))

    def test_04_missing_source_reference_blocks(self):
        # Baris manifest tanpa approved window = missing provenance (W2-03):
        # assembly window tidak bisa divalidasi -> blocking finding.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            fx.rows[0].pop("approved_in")
            fx.rows[0].pop("approved_out")
            fx.write_manifest()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("missing provenance" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_05_assembly_window_outside_approved_range_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            # approved 0-7 detik tapi assembly memakai 0-8 detik.
            fx.rows[0]["approved_out"] = 7.0
            fx.write_manifest()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("di luar approved range" in f["evidence"]
                                for f in res["findings"]["technical"]))
            self.assertEqual(res["findings"]["technical"][0]["severity"], "critical")

    def test_06_revalidation_against_corrected_source_range(self):
        # F-W1-04: window yang sudah diperbaiki diterima bila approved range
        # di manifest diperbarui ke rentang aktual yang sudah diperiksa
        # (bukan dengan exception). Di sini approved 0-8 cocok dengan asm 0-8.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            fx.rows[0]["approved_in"] = 0.0
            fx.rows[0]["approved_out"] = 8.0
            fx.rows[0]["revalidation"] = {"approved_range": [0.0, 8.0],
                                          "by": "Aboy", "date": "2026-12-10"}
            fx.write_manifest()
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])

    def test_07_punch_in_replay_without_justification_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            # b02 punch-in dari window b01 yang sama (tumpang tindih, crop
            # detail), tanpa justification. Plan ikut diubah supaya baris
            # manifest cocok dengan shot plan aktual.
            (fx.work / "segments" / "seg_b02.plan.json").write_text(
                json.dumps({"v": 3, "shots": [["clip", "clips/b01.mp4", 2.0, 6.0,
                                               "detail", "", ""]], "target": 6.0}),
                encoding="utf-8")
            fx.rows[1] = _manifest_row("b02", "clips/b01.mp4", 2.0, 6.0,
                                       op="punch-in", crop="detail")
            fx.write_manifest()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("punch-in" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_08_intentional_artistic_repetition_with_justification_passes(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            # Replay yang sama persis, tapi dengan justification kreatif:
            # bukan filler, dan gate tidak memblokir karenanya. Plan ikut
            # diubah supaya baris manifest cocok dengan shot plan aktual
            # (repetition yang disengaja memang ada di plan).
            (fx.work / "segments" / "seg_b02.plan.json").write_text(
                json.dumps({"v": 3, "shots": [["clip", "clips/b01.mp4", 0.0, 8.0,
                                               "wide", "", ""]], "target": 8.0}),
                encoding="utf-8")
            fx.rows[1] = _manifest_row(
                "b02", "clips/b01.mp4", 0.0, 8.0, op="clip", crop="wide",
                justification="motif berulang disengaja: cermin adegan pembuka, "
                              "fungsi naratif callback")
            fx.write_manifest()
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])

    def test_09_missing_maker_creative_qc_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            (fx.work / review.CREATIVE_QC_FILES["maker"]).unlink()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("Maker" in f["evidence"]
                                for f in res["findings"]["creative"]))

    def test_10_missing_independent_creative_qc_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            (fx.work / review.CREATIVE_QC_FILES["independent"]).unlink()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("Independent" in f["evidence"]
                                for f in res["findings"]["creative"]))

    def test_11_unresolved_material_creative_finding_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            bad = _qc_record("Jepeng", fx.sha, verdict="NEEDS_FIX", findings=[{
                "timestamp": "00:05", "severity": "major",
                "evidence": "wajah Darman berubah di tengah klip",
                "reviewer": "Jepeng", "verdict": "confirmed",
                "resolution": "open"}])
            (fx.work / review.CREATIVE_QC_FILES["independent"]).write_text(
                json.dumps(bad), encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            # Temuan Creative major memblokir sebagai PENDING_REVIEW (bukan
            # NEEDS_FIX - itu untuk critical); yang penting publish diblokir.
            self.assertEqual(res["layers"]["creative"], "PENDING_REVIEW")

    def test_12_founder_exception_with_known_limitations(self):
        # Durasi 176,57 dtk > guideline 175 tapi < platform 180, dengan
        # exception scope duration yang terikat pada artifact ini: gate lolos
        # dengan known limitations tercatat, original verdict tetap terpisah.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td), total=176.57)
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(
                json.dumps(_founder_exception(fx.sha)), encoding="utf-8")
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])
            self.assertEqual(res["founder"]["status"], "PASS")

    def test_13_invalid_exception_for_uninspected_footage_blocks(self):
        # Exception scope window TANPA revalidation tercatat tidak berlaku
        # (F-W1-04): window di luar approved range tetap FAIL.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            fx.rows[0]["approved_out"] = 7.0
            fx.write_manifest()
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(
                json.dumps(_founder_exception(fx.sha, scope="window")),
                encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("di luar approved range" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_14_duration_over_configured_guideline_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td), total=176.57)
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("guideline" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_15_duration_over_platform_constraint_blocks_even_with_exception(self):
        # 185 dtk > platform limit 180: exception tidak bisa mengubah
        # platform incompatibility menjadi PASS (W2-05).
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td), total=185.0)
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(
                json.dumps(_founder_exception(fx.sha)), encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("platform limit" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_16_final_artifact_changed_after_qc_blocks(self):
        # Output berubah setelah record QC + founder decision dicatat:
        # hash tidak cocok lagi -> record stale, gate memblokir.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            fx.out.write_bytes(b"vid-final-v2")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("stale" in f["evidence"]
                                for f in res["findings"]["creative"]))

    def test_17_alternate_production_path_cannot_bypass_gate(self):
        # Tidak ada seg plan (driver ad-hoc tanpa plan): gate gagal tertutup,
        # bukan lolos diam-diam. Jalur apa pun yang tidak lewat kontrak
        # (timeline + seg plan + manifest + record) tidak bisa publish.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            for p in (fx.work / "segments").glob("seg_*.plan.json"):
                p.unlink()
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("Shot plan" in f["evidence"]
                                for f in res["findings"]["technical"]))


class TestWave2DurationPolicy(unittest.TestCase):
    def test_policy_configurable_not_hardcoded_175(self):
        # W2-05: guideline bisa diubah per episode; 175 bukan maximum universal.
        pol = duration_policy({"guideline_s": 200.0, "platform_limit_s": 210.0})
        st, _ = review.check_duration(190.0, pol)
        self.assertEqual(st, "ok")
        # 176 dtk di atas guideline default 175 (tapi di bawah platform 180).
        st2, _ = review.check_duration(176.0, duration_policy())
        self.assertEqual(st2, "guideline_exceeded")
        # 190 dtk di atas platform limit default 180.
        st3, _ = review.check_duration(190.0, duration_policy())
        self.assertEqual(st3, "platform_exceeded")

    def test_serial_regression_cases_still_covered(self):
        # Kasus 18: regression serial yang sudah ada tetap jalan.
        # Kasus 2 (valid serial assembly) di sini: manifest + report QC
        # sintetis dengan Technical PASS + Creative PASS + founder APPROVED
        # -> qc_gate lolos. Kasus lengkapnya ada di tests/test_qc.py dan
        # tests/test_blocking.py.
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "out.mp4").write_bytes(b"vid")
            (tmp / "out.srt").write_bytes(b"srt")
            sha = _sha(b"vid")
            ssha = _sha(b"srt")
            man = tmp / "render.json"
            man.write_text(json.dumps({"output": str(tmp / "out.mp4"),
                                       "srt": str(tmp / "out.srt")}),
                           encoding="utf-8")
            (tmp / "review_report.json").write_text(json.dumps({
                "episode": "test ep99", "output": str(tmp / "out.mp4"),
                "reviewed_at": "2026-12-10T00:00:00", "reviewer": "pipeline",
                "binding": {"output": str(tmp / "out.mp4"), "output_sha256": sha,
                            "output_size": 3, "srt": str(tmp / "out.srt"),
                            "srt_sha256": ssha, "manifest": str(man),
                            "manifest_sha256": review.file_hash(man)},
                "layers": {
                    "technical": {"status": "PASS", "ran": True, "findings": []},
                    "creative": {"status": "PASS", "ran": True, "findings": []},
                    "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}},
                "gate": {"blocked": False, "reasons": []}}), encoding="utf-8")
            (tmp / review.FOUNDER_DECISION_FILE).write_text(
                json.dumps(_founder_decision(sha)), encoding="utf-8")
            res = review.qc_gate(SimpleNamespace(dir=tmp, cache=tmp), man)
            self.assertFalse(res["blocked"], res["reasons"])
            self.assertTrue(res["binding_ok"])


if __name__ == "__main__":
    unittest.main()
