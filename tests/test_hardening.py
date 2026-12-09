"""Final hardening tests - F-W2-01 s.d. F-W2-04 (Jepeng, 10 Des 2026 02:17 WIB).

F-W2-01: exception_covers() fail closed bila artifact hash hilang/tidak cocok.
F-W2-02: segment plan integrity - aggregate SHA-256 seg_*.plan.json terikat
  di binding; perubahan plan setelah QC tidak lolos pakai approval lama.
F-W2-03: reusable one-shot driver - jalur produksi yang didukung (kontrak +
  gate) bekerja untuk episode BERBEDA via reusable configuration.
F-W2-04: creative acceptance authority - `resolution: accepted` / inline
  `decision` di record TIDAK PERNAH menutup temuan; hanya keputusan founder
  (qc_decisions.json atau founder exception scope creative yang terikat
  hash artifact) yang menutupnya.

Semua fixture sintetis di temp dir; tidak ada episode yang di-regenerate,
tidak ada baseline historis yang diubah. Run:
`python3 -m unittest tests.test_hardening -v`
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pipeline.review as review
from pipeline.common import PipelineError, duration_policy
from tests.test_wave2 import (
    OneShotFixture, _founder_decision, _founder_exception, _qc_record, _sha,
)


def _finding_id(timestamp, evidence, severity="major"):
    return review.make_finding("creative", timestamp, severity, evidence)["id"]


def _creative_finding(evidence, severity="major", verdict="confirmed",
                      resolution="open", decision=None, decided_by=None):
    f = {"timestamp": "00:05", "severity": severity, "evidence": evidence,
         "reviewer": "Jepeng", "verdict": verdict, "resolution": resolution}
    if decision is not None:
        f["decision"] = decision
    if decided_by is not None:
        f["decided_by"] = decided_by
    return f


class TestFW201ExceptionFailClosed(unittest.TestCase):
    def test_matching_hash_is_eligible(self):
        exc = _founder_exception(_sha(b"vid-final"))
        self.assertTrue(review.exception_covers(exc, "duration", _sha(b"vid-final")))

    def test_missing_hash_blocks(self):
        # F-W2-01: exception butuh artifact binding; hash tidak tersedia
        # (None, mis. file output tidak ada saat file_hash dipanggil) -> BLOCK.
        exc = _founder_exception(_sha(b"vid-final"))
        self.assertFalse(review.exception_covers(exc, "duration", None))

    def test_mismatched_hash_blocks(self):
        exc = _founder_exception(_sha(b"vid-final"))
        self.assertFalse(review.exception_covers(exc, "duration", _sha(b"vid-lain")))

    def test_no_applies_to_blocks(self):
        exc = _founder_exception(_sha(b"vid-final"))
        exc.pop("applies_to")
        self.assertFalse(review.exception_covers(exc, "duration", _sha(b"vid-final")))
        exc2 = _founder_exception(_sha(b"vid-final"))
        exc2["applies_to"] = ""
        self.assertFalse(review.exception_covers(exc2, "duration", _sha(b"vid-final")))

    def test_check_duration_without_artifact_hash_cannot_be_accepted(self):
        # Durasi di atas guideline + exception tercatat + hash artifact
        # tidak tersedia -> guideline_exceeded (bukan guideline_accepted).
        exc = _founder_exception(_sha(b"vid-final"))
        st, _ = review.check_duration(176.0, duration_policy(), exc, None)
        self.assertEqual(st, "guideline_exceeded")
        st2, _ = review.check_duration(176.0, duration_policy(), exc, _sha(b"vid-final"))
        self.assertEqual(st2, "guideline_accepted")

    def test_window_exception_without_hash_blocks(self):
        exc = _founder_exception(_sha(b"vid-final"), scope="window",
                                 extra={"revalidation": {"approved_range": [0.0, 8.0],
                                                        "by": "Aboy"}})
        self.assertFalse(review.exception_covers(exc, "window", None))
        self.assertTrue(review.exception_covers(exc, "window", _sha(b"vid-final")))


class TestFW202SegmentPlanIntegrity(unittest.TestCase):
    def test_seg_plans_hash_deterministic_and_sensitive(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            h1 = review.seg_plans_hash(fx.work)
            h2 = review.seg_plans_hash(fx.work)
            self.assertIsNotNone(h1)
            self.assertEqual(h1, h2)
            # Satu byte berubah di satu plan -> aggregate berubah.
            p = fx.work / "segments" / "seg_b01.plan.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["target"] = 7.0
            p.write_text(json.dumps(data), encoding="utf-8")
            self.assertNotEqual(review.seg_plans_hash(fx.work), h1)

    def test_seg_plans_hash_none_without_segments(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(review.seg_plans_hash(Path(td)))
            empty = Path(td) / "work"
            (empty / "segments").mkdir(parents=True)
            self.assertIsNone(review.seg_plans_hash(empty))

    def test_gate_binding_includes_seg_plans_hash(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])
            self.assertEqual(res["binding"].get("seg_plans_sha256"),
                             review.seg_plans_hash(fx.work))

    def test_changed_plan_after_qc_blocks_on_stale_approval(self):
        # Gate LOLOS menulis oneshot_gate.json; plan diubah sesudahnya;
        # gate ulang harus DIBLOKIR dengan temuan aggregate hash.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            args = SimpleNamespace(work_dir=str(fx.work), output=str(fx.out),
                                   srt=str(fx.srt), record_dir=str(fx.work),
                                   guideline=None, platform_limit=None,
                                   reviewer="pipeline")
            review.cmd_oneshot_gate(args)  # LOLOS, menulis oneshot_gate.json
            self.assertTrue((fx.work / "oneshot_gate.json").exists())
            p = fx.work / "segments" / "seg_b01.plan.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["shots"][0][3] = 7.0
            p.write_text(json.dumps(data), encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("aggregate hash" in f["evidence"]
                                for f in res["findings"]["technical"]))

    def test_verify_stored_gate(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            args = SimpleNamespace(work_dir=str(fx.work), output=str(fx.out),
                                   srt=str(fx.srt), record_dir=str(fx.work),
                                   guideline=None, platform_limit=None,
                                   reviewer="pipeline")
            review.cmd_oneshot_gate(args)
            # Tidak ada perubahan -> stored gate masih berlaku.
            v = review.verify_oneshot_gate(fx.work)
            self.assertFalse(v["blocked"], v["reasons"])
            # Plan berubah -> stored gate tidak berlaku lagi.
            p = fx.work / "segments" / "seg_b02.plan.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["target"] = 9.0
            p.write_text(json.dumps(data), encoding="utf-8")
            v2 = review.verify_oneshot_gate(fx.work)
            self.assertTrue(v2["blocked"])
            self.assertTrue(any("plan.json" in r for r in v2["reasons"]))
            # Output berubah -> stored gate tidak berlaku lagi.
            fx.out.write_bytes(b"vid-final-v3")
            v3 = review.verify_oneshot_gate(fx.work)
            self.assertTrue(v3["blocked"])
            # Laporan tidak ada -> blocked.
            (fx.work / "oneshot_gate.json").unlink()
            v4 = review.verify_oneshot_gate(fx.work)
            self.assertTrue(v4["blocked"])

    def test_verify_old_report_without_seg_binding_blocks(self):
        # Laporan lama pra-hardening (tanpa seg_plans_sha256) tidak bisa
        # membuktikan plan tidak berubah -> fail closed.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            args = SimpleNamespace(work_dir=str(fx.work), output=str(fx.out),
                                   srt=str(fx.srt), record_dir=str(fx.work),
                                   guideline=None, platform_limit=None,
                                   reviewer="pipeline")
            review.cmd_oneshot_gate(args)
            stored = json.loads((fx.work / "oneshot_gate.json").read_text(encoding="utf-8"))
            stored["binding"].pop("seg_plans_sha256", None)
            (fx.work / "oneshot_gate.json").write_text(
                json.dumps(stored), encoding="utf-8")
            v = review.verify_oneshot_gate(fx.work)
            self.assertTrue(v["blocked"])
            self.assertTrue(any("laporan lama" in r for r in v["reasons"]))

    def test_cli_verify_only(self):
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td))
            repo = Path(__file__).resolve().parent.parent
            base = [sys.executable, "horror.py", "oneshot-gate",
                    str(fx.work), str(fx.out), "--record-dir", str(fx.work)]
            r1 = subprocess.run(base, cwd=repo, capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            r2 = subprocess.run(base + ["--verify-only"], cwd=repo,
                                capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            p = fx.work / "segments" / "seg_b01.plan.json"
            data = json.loads(p.read_text(encoding="utf-8"))
            data["target"] = 6.5
            p.write_text(json.dumps(data), encoding="utf-8")
            r3 = subprocess.run(base + ["--verify-only"], cwd=repo,
                                capture_output=True, text=True)
            self.assertNotEqual(r3.returncode, 0)


class TestFW203ReusableOneShotPath(unittest.TestCase):
    def _write_config(self, td: Path, episode: str):
        cfg = (td / "oneshot-config.yaml")
        cfg.write_text(
            f"episode: {episode}\n"
            "production_mode: one-shot\n"
            f"title: \"{episode}\"\n"
            "paths:\n"
            "  work_dir: work\n"
            "  output_dir: .\n"
            "  episode_dir: .\n",
            encoding="utf-8")
        return cfg

    def test_config_loading_and_episode_relative_paths(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "work").mkdir()
            cfg = self._write_config(root, "uji-dua")
            loaded = review.load_oneshot_config(cfg)
            self.assertEqual(loaded["episode"], "uji-dua")
            self.assertEqual(loaded["production_mode"], "one-shot")
            self.assertEqual(loaded["paths"]["work_dir"], root / "work")
            self.assertEqual(loaded["paths"]["output_dir"], root)
            self.assertEqual(loaded["paths"]["episode_dir"], root)
            # Semua path hasil resolve berada di dalam project dir.
            for p in loaded["paths"].values():
                self.assertTrue(str(p).startswith(str(root)))

    def test_config_validation_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "work").mkdir()
            with self.assertRaises(ValueError):
                review.load_oneshot_config(root / "tidak-ada.yaml")
            bad = root / "bad.yaml"
            bad.write_text("episode: x\nproduction_mode: serial\npaths:\n"
                           "  work_dir: work\n  output_dir: .\n  episode_dir: .\n",
                           encoding="utf-8")
            with self.assertRaises(ValueError):
                review.load_oneshot_config(bad)
            bad2 = root / "bad2.yaml"
            bad2.write_text("episode: x\nproduction_mode: one-shot\npaths:\n"
                            "  output_dir: .\n  episode_dir: .\n",
                            encoding="utf-8")
            with self.assertRaises(ValueError):
                review.load_oneshot_config(bad2)

    def test_same_gate_path_works_for_different_episode(self):
        # Jalur yang didukung (kontrak + gate) dipakai dua episode berbeda
        # lewat config reusable masing-masing; binding tiap episode terikat
        # pada output-nya sendiri.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            results = {}
            for slug, blob in (("uji-satu", b"vid-episode-satu"),
                               ("uji-dua", b"vid-episode-dua")):
                ep_dir = root / slug
                fx = OneShotFixture(ep_dir)
                fx.out.write_bytes(blob)
                sha = _sha(blob)
                fx.sha = sha
                fx.write_records()
                (ep_dir / "final.srt").write_text(
                    "1\n00:00:00,000 --> 00:00:02,000\nMalam.\n", encoding="utf-8")
                cfg = self._write_config(ep_dir, slug)
                loaded = review.load_oneshot_config(cfg)
                res = review.validate_oneshot_assembly(
                    loaded["paths"]["work_dir"], ep_dir / "final.mp4",
                    srt=ep_dir / "final.srt", record_dir=loaded["paths"]["work_dir"])
                self.assertFalse(res["blocked"], (slug, res["reasons"]))
                results[slug] = res["binding"]["output_sha256"]
            self.assertNotEqual(results["uji-satu"], results["uji-dua"])
            self.assertEqual(results["uji-satu"], _sha(b"vid-episode-satu"))
            self.assertEqual(results["uji-dua"], _sha(b"vid-episode-dua"))


class TestFW204CreativeAcceptanceAuthority(unittest.TestCase):
    def _fixture_with_finding(self, td: Path, **finding_kw):
        fx = OneShotFixture(Path(td))
        ev = "wajah berubah di tengah klip"
        finding = _creative_finding(ev, **finding_kw)
        # Record verdict PASS supaya yang diuji murni mekanisme acceptance
        # atas temuan ini (bukan temuan tambahan dari verdict NEEDS_FIX).
        bad = _qc_record("Jepeng", fx.sha, verdict="PASS", findings=[finding])
        (fx.work / review.CREATIVE_QC_FILES["independent"]).write_text(
            json.dumps(bad), encoding="utf-8")
        return fx, _finding_id("00:05", ev)

    def test_inline_decision_in_record_cannot_close_finding(self):
        # Maker/reviewer menulis decision "accepted" di dalam record,
        # tanpa keputusan founder apa pun -> tetap DIBLOKIR.
        with tempfile.TemporaryDirectory() as td:
            fx, _fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted",
                decision="accepted", decided_by="Aboy")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertEqual(res["layers"]["creative"], "PENDING_REVIEW")

    def test_resolution_accepted_without_founder_acceptance_blocks(self):
        # Matriks 18 baris 16 (lama) salah: resolution accepted + verdict
        # accepted di record saja TIDAK PERNAH meloloskan baris ini.
        with tempfile.TemporaryDirectory() as td:
            fx, _fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_verdict_rejected_does_not_change_status(self):
        # 15 §1.3: verdict tidak mengubah severity atau status section.
        with tempfile.TemporaryDirectory() as td:
            fx, _fid = self._fixture_with_finding(Path(td), verdict="rejected")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_resolution_fixed_still_needs_reverification(self):
        # 15 §1.3: fixed = diperbaiki, perlu verifikasi ulang. Sampai ada
        # record baru (re-review) yang tidak lagi mencantumkannya, atau
        # keputusan founder, temuan tetap memblokir.
        with tempfile.TemporaryDirectory() as td:
            fx, _fid = self._fixture_with_finding(Path(td), resolution="fixed")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_rereview_without_finding_passes(self):
        # Jalur RESOLVED: re-review sesudah perbaikan tidak lagi
        # mencantumkan temuan -> gate lolos.
        with tempfile.TemporaryDirectory() as td:
            fx, _fid = self._fixture_with_finding(Path(td), resolution="open")
            self.assertTrue(fx.gate()["blocked"])
            (fx.work / review.CREATIVE_QC_FILES["independent"]).write_text(
                json.dumps(_qc_record("Jepeng", fx.sha)), encoding="utf-8")
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])

    def test_founder_decision_in_qc_decisions_closes_finding(self):
        with tempfile.TemporaryDirectory() as td:
            fx, fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            (fx.work / review.DECISIONS_FILE).write_text(json.dumps(
                {"findings": {fid: {"decision": "diterima apa adanya",
                                    "by": "Sabil", "date": "2026-12-10"}}}),
                encoding="utf-8")
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])
            self.assertEqual(res["layers"]["creative"], "PASS")

    def test_founder_exception_creative_with_finding_ids_closes_finding(self):
        with tempfile.TemporaryDirectory() as td:
            fx, fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(json.dumps(
                _founder_exception(fx.sha, scope="creative",
                                   extra={"finding_ids": [fid]})),
                encoding="utf-8")
            res = fx.gate()
            self.assertFalse(res["blocked"], res["reasons"])

    def test_founder_exception_creative_wrong_artifact_blocks(self):
        # Approval dari artifact berbeda tidak berlaku (F-W2-01 + F-W2-04).
        with tempfile.TemporaryDirectory() as td:
            fx, fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(json.dumps(
                _founder_exception(_sha(b"vid-lain"), scope="creative",
                                   extra={"finding_ids": [fid]})),
                encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_founder_exception_creative_wrong_finding_id_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            fx, fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(json.dumps(
                _founder_exception(fx.sha, scope="creative",
                                   extra={"finding_ids": ["deadbeef"]})),
                encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_founder_exception_creative_without_finding_ids_blocks(self):
        # Tanpa finding_ids, exception creative tidak menutup temuan apa pun.
        with tempfile.TemporaryDirectory() as td:
            fx, fid = self._fixture_with_finding(
                Path(td), resolution="accepted", verdict="accepted")
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(json.dumps(
                _founder_exception(fx.sha, scope="creative")),
                encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])

    def test_founder_acceptance_cannot_change_platform_incompatibility(self):
        # Founder acceptance tidak boleh mengabaikan platform technical
        # incompatibility: durasi di atas platform limit tetap DIBLOKIR
        # walau ada exception creative untuk temuan durasi.
        with tempfile.TemporaryDirectory() as td:
            fx = OneShotFixture(Path(td), total=185.0)
            (fx.work / review.FOUNDER_EXCEPTION_FILE).write_text(json.dumps(
                _founder_exception(fx.sha, scope="creative",
                                   extra={"finding_ids": ["deadbeef"]})),
                encoding="utf-8")
            res = fx.gate()
            self.assertTrue(res["blocked"])
            self.assertTrue(any("platform limit" in f["evidence"]
                                for f in res["findings"]["technical"]))


if __name__ == "__main__":
    unittest.main()
