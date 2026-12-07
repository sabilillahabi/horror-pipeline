"""Regression tests for the Three-Layer QC split + blocking publish gate (P0-5, A02).

Covers plan §G P0-5, V3 §6, schema §1 and audit corrections 3-4 + AC 1-2:
- review output splits into Technical / Creative / Market with independent statuses
  (schema §1.2 locked values only);
- findings carry timestamp, severity, evidence, decision, reviewer (schema §1.3);
- gate blocks publish on Technical/Creative PENDING_REVIEW / NEEDS_FIX, missing QC,
  invalid status, or stale binding; Market NOT_EVALUATED never blocks;
- a recorded Sabil decision clears Creative/major findings but NEVER a Technical
  critical finding (audit correction 4);
- QC PASS is bound to the output version/hash (audit AC 1);
- missing continuity data is a finding, never a silent PASS (audit AC 2).

Unit tests use synthetic fixtures in temp dirs. The integration tests run the real
review() on a synthetic 6 s video + copied manifest (never the real fixture files),
so no test video is regenerated or modified. Run:
`python3 -m unittest tests.test_qc -v`
"""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import pipeline.review as review
from pipeline.common import Episode

REPO = Path(__file__).resolve().parent.parent


def _finding(layer="technical", severity="major", evidence="x", ts="00:00 (seluruh file)"):
    return review.make_finding(layer, ts, severity, evidence)


def _qc_json(tmp: Path, layers, binding_sha="a" * 64, srt_sha=None):
    q = {"episode": "test ep99", "output": str(tmp / "out.mp4"),
         "reviewed_at": "2026-12-07T00:00:00", "reviewer": "pipeline",
         "binding": {"output": str(tmp / "out.mp4"), "output_sha256": binding_sha,
                     "output_size": 3, "srt": str(tmp / "out.srt"), "srt_sha256": srt_sha},
         "layers": layers, "gate": {"blocked": False, "reasons": []}}
    (tmp / "review_report.json").write_text(json.dumps(q), encoding="utf-8")
    return q


def _manifest(tmp: Path, kind=None):
    m = {"output": str(tmp / "out.mp4"), "srt": str(tmp / "out.srt")}
    if kind:
        m["kind"] = kind
    p = tmp / "render.json"
    p.write_text(json.dumps(m), encoding="utf-8")
    return p


def _ep(tmp: Path):
    return SimpleNamespace(dir=tmp, cache=tmp)


class TestFinding(unittest.TestCase):
    def test_fields_and_stable_id(self):
        f = _finding()
        for k in ("id", "layer", "timestamp", "severity", "evidence", "decision",
                  "decided_by", "reviewer"):
            self.assertIn(k, f)
        self.assertEqual(f["id"], _finding()["id"])
        self.assertNotEqual(f["id"], _finding(evidence="y")["id"])
        self.assertNotEqual(f["id"], _finding(layer="creative")["id"])

    def test_invalid_layer_or_severity_rejected(self):
        with self.assertRaises(ValueError):
            review.make_finding("bogus", "00:00", "major", "x")
        with self.assertRaises(ValueError):
            review.make_finding("technical", "00:00", "fatal", "x")


class TestLayerStatus(unittest.TestCase):
    def test_empty_and_minor_pass(self):
        self.assertEqual(review.layer_status("technical", [], True), "PASS")
        self.assertEqual(review.layer_status("creative", [_finding(severity="minor")], True),
                         "PASS")

    def test_major_pending_and_decision_clears(self):
        f = _finding(severity="major")
        self.assertEqual(review.layer_status("technical", [f], True), "PENDING_REVIEW")
        dec = {f["id"]: {"decision": "diterima", "by": "Sabil"}}
        self.assertEqual(review.layer_status("technical", [f], True, dec), "PASS")
        self.assertEqual(review.layer_status("creative", [f], True, dec), "PASS")

    def test_critical_needs_fix(self):
        f = _finding(severity="critical")
        self.assertEqual(review.layer_status("technical", [f], True), "NEEDS_FIX")
        self.assertEqual(review.layer_status("creative", [f], True), "NEEDS_FIX")

    def test_technical_critical_never_overridden(self):
        # Audit correction 4: jangan override kegagalan teknis.
        f = _finding(severity="critical")
        dec = {f["id"]: {"decision": "diterima", "by": "Sabil"}}
        self.assertEqual(review.layer_status("technical", [f], True, dec), "NEEDS_FIX")

    def test_creative_critical_decision_clears(self):
        f = _finding(layer="creative", severity="critical")
        dec = {f["id"]: {"decision": "diterima apa adanya", "by": "Sabil"}}
        self.assertEqual(review.layer_status("creative", [f], True, dec), "PASS")

    def test_not_run_is_pending(self):
        self.assertEqual(review.layer_status("technical", [], False), "PENDING_REVIEW")

    def test_unknown_severity_treated_as_major(self):
        f = _finding(severity="major")
        f["severity"] = "fatal"
        self.assertEqual(review.layer_status("technical", [f], True), "PENDING_REVIEW")


class TestGateStatus(unittest.TestCase):
    def test_market_not_evaluated_does_not_block(self):
        blocked, _ = review.gate_status({"technical": "PASS", "creative": "PASS",
                                         "market": "NOT_EVALUATED"})
        self.assertFalse(blocked)

    def test_technical_pending_blocks(self):
        blocked, reasons = review.gate_status({"technical": "PENDING_REVIEW",
                                               "creative": "PASS", "market": "PASS"})
        self.assertTrue(blocked)
        self.assertTrue(any("technical" in r for r in reasons))

    def test_creative_needs_fix_blocks(self):
        blocked, _ = review.gate_status({"technical": "PASS", "creative": "NEEDS_FIX",
                                         "market": "NOT_EVALUATED"})
        self.assertTrue(blocked)

    def test_missing_or_invalid_status_blocks(self):
        blocked, _ = review.gate_status({"creative": "PASS"})
        self.assertTrue(blocked)
        blocked, _ = review.gate_status({"technical": "LOLOS", "creative": "PASS"})
        self.assertTrue(blocked)

    def test_market_needs_fix_does_not_block(self):
        blocked, _ = review.gate_status({"technical": "PASS", "creative": "PASS",
                                         "market": "NEEDS_FIX"})
        self.assertFalse(blocked)


class TestDecisionsAndHash(unittest.TestCase):
    def test_record_and_load_decision(self):
        with tempfile.TemporaryDirectory() as td:
            ep = _ep(Path(td))
            review.record_decision(ep, "abc123", "diterima apa adanya", "Sabil")
            dec = review.load_decisions(ep)
            self.assertEqual(dec["abc123"]["decision"], "diterima apa adanya")
            self.assertEqual(dec["abc123"]["by"], "Sabil")
            self.assertIn("date", dec["abc123"])

    def test_load_decisions_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(review.load_decisions(_ep(Path(td))), {})

    def test_file_hash(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "f.bin"
            p.write_bytes(b"abc")
            self.assertEqual(review.file_hash(p), hashlib.sha256(b"abc").hexdigest())
            self.assertIsNone(review.file_hash(Path(td) / "nope.bin"))


class TestMarketQc(unittest.TestCase):
    def test_no_notes_is_not_evaluated(self):
        with tempfile.TemporaryDirectory() as td:
            st, _ = review.market_qc(_ep(Path(td)))
            self.assertEqual(st, "NOT_EVALUATED")

    def test_qc_market_md_passes(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "qc_market.md").write_text("# Market\nHipotesis: penonton horor 18-35.\n",
                                                  encoding="utf-8")
            st, _ = review.market_qc(_ep(Path(td)))
            self.assertEqual(st, "PASS")

    def test_publish_md_market_section_passes(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "publish.md").write_text("# Publish\n\n## Market\n\nHipotesis: ...\n",
                                                encoding="utf-8")
            st, _ = review.market_qc(_ep(Path(td)))
            self.assertEqual(st, "PASS")


class TestQcGateSynthetic(unittest.TestCase):
    def _setup(self, tmp: Path, layers, out_bytes=b"vid", srt_bytes=b"srt"):
        (tmp / "out.mp4").write_bytes(out_bytes)
        (tmp / "out.srt").write_bytes(srt_bytes)
        sha = hashlib.sha256(out_bytes).hexdigest()
        ssha = hashlib.sha256(srt_bytes).hexdigest()
        _qc_json(tmp, layers, binding_sha=sha, srt_sha=ssha)
        return _manifest(tmp), sha

    def test_all_pass_with_market_not_evaluated(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            man, _ = self._setup(tmp, {
                "technical": {"status": "PASS", "ran": True, "findings": []},
                "creative": {"status": "PASS", "ran": True, "findings": []},
                "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}})
            res = review.qc_gate(_ep(tmp), man)
            self.assertFalse(res["blocked"])
            self.assertTrue(res["binding_ok"])

    def test_technical_failure_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            f = _finding(severity="critical", evidence="loudness -15.9 LUFS")
            man, _ = self._setup(tmp, {
                "technical": {"status": "NEEDS_FIX", "ran": True, "findings": [f]},
                "creative": {"status": "PASS", "ran": True, "findings": []},
                "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}})
            res = review.qc_gate(_ep(tmp), man)
            self.assertTrue(res["blocked"])
            self.assertTrue(any("technical" in r for r in res["reasons"]))

    def test_changed_output_invalidates_qc(self):
        # Audit AC 1: perubahan media membatalkan QC terkait.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            man, _ = self._setup(tmp, {
                "technical": {"status": "PASS", "ran": True, "findings": []},
                "creative": {"status": "PASS", "ran": True, "findings": []},
                "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}})
            (tmp / "out.mp4").write_bytes(b"vid2")
            res = review.qc_gate(_ep(tmp), man)
            self.assertTrue(res["blocked"])
            self.assertFalse(res["binding_ok"])
            self.assertTrue(any("hash tidak cocok" in r for r in res["reasons"]))

    def test_missing_qc_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "out.mp4").write_bytes(b"vid")
            man = _manifest(tmp)
            res = review.qc_gate(_ep(tmp), man)
            self.assertTrue(res["blocked"])
            self.assertTrue(res["missing_qc"])

    def test_creative_major_decision_unblocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            f = _finding(layer="creative", severity="major",
                         evidence="cek visual belum dilakukan")
            man, _ = self._setup(tmp, {
                "technical": {"status": "PASS", "ran": True, "findings": []},
                "creative": {"status": "PENDING_REVIEW", "ran": True, "findings": [f]},
                "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}})
            ep = _ep(tmp)
            review.record_decision(ep, f["id"], "diterima apa adanya", "Sabil")
            res = review.qc_gate(ep, man)
            self.assertFalse(res["blocked"])
            self.assertEqual(res["layers"]["creative"], "PASS")

    def test_technical_critical_decision_still_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            f = _finding(severity="critical", evidence="loudness -15.9 LUFS")
            man, _ = self._setup(tmp, {
                "technical": {"status": "NEEDS_FIX", "ran": True, "findings": [f]},
                "creative": {"status": "PASS", "ran": True, "findings": []},
                "market": {"status": "NOT_EVALUATED", "ran": True, "findings": []}})
            ep = _ep(tmp)
            review.record_decision(ep, f["id"], "diterima", "Sabil")
            res = review.qc_gate(ep, man)
            self.assertTrue(res["blocked"])
            self.assertEqual(res["layers"]["technical"], "NEEDS_FIX")


class TestContinuityFindings(unittest.TestCase):
    def test_missing_intent_is_a_finding_not_a_silent_pass(self):
        # Audit AC 2: data kontinuitas yang relevan tapi hilang tidak boleh dianggap PASS.
        ep = Episode("juru-kunci", "ep04")
        fs = review.continuity_findings(ep, {"segments": []})
        for f in fs:
            self.assertIn("timestamp", f)
            self.assertIn(f["severity"], review.SEVERITIES)
            self.assertTrue(f["evidence"])
        intent = [f for f in fs if "tanpa intent" in f["evidence"]]
        self.assertEqual(len(intent), 1)
        self.assertEqual(intent[0]["severity"], "major")
        self.assertEqual(intent[0]["layer"], "creative")


def _synth_video(path: Path, dur: float = 6.0) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"testsrc2=size=1280x720:rate=30:duration={dur}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}",
                    "-t", str(dur), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(path)],
                   check=True)


class TestReviewIntegration(unittest.TestCase):
    """End-to-end review() on a synthetic video + copied ep04 manifest (temp dir only)."""

    def test_review_writes_split_report_and_gate_blocks_on_missing_narration(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            vid = tmp / "ep04.mp4"
            _synth_video(vid)
            srt = tmp / "ep04.srt"
            srt.write_text("1\n00:00:00,000 --> 00:00:02,000\nMalam itu, jam menunjukkan pukul dua belas.\n\n"
                           "2\n00:00:02,500 --> 00:00:05,000\nAku mendengar sesuatu di luar.\n",
                           encoding="utf-8")
            m = json.loads((REPO / "stories/juru-kunci/episodes/ep04/cache/render.json")
                           .read_text(encoding="utf-8"))
            m["output"] = str(vid)
            m["srt"] = str(srt)
            m["narration"] = str(tmp / "tidak-ada.wav")   # missing stem -> critical finding
            man = tmp / "render.json"
            man.write_text(json.dumps(m), encoding="utf-8")
            ep = Episode("juru-kunci", "ep04")
            path = review.review(ep, man)
            self.assertTrue(path.exists())
            self.assertEqual(path.parent, tmp)
            qj = tmp / "review_report.json"
            self.assertTrue(qj.exists())
            qc = json.loads(qj.read_text(encoding="utf-8"))
            for layer in ("technical", "creative", "market"):
                self.assertIn(layer, qc["layers"])
                self.assertIn(qc["layers"][layer]["status"], review.QC_STATUSES)
            for layer in ("technical", "creative"):
                for f in qc["layers"][layer]["findings"]:
                    for k in ("id", "timestamp", "severity", "evidence", "decision",
                              "decided_by", "reviewer"):
                        self.assertIn(k, f)
            # Binding: hash recorded in the JSON matches the video file.
            self.assertEqual(qc["binding"]["output_sha256"], hashlib.sha256(vid.read_bytes()).hexdigest())
            # Missing narration stem is a critical Technical finding -> gate blocks.
            self.assertEqual(qc["layers"]["technical"]["status"], "NEEDS_FIX")
            self.assertTrue(qc["gate"]["blocked"])
            md = path.read_text(encoding="utf-8")
            self.assertIn("## QC — Technical", md)
            self.assertIn("## QC — Creative", md)
            self.assertIn("## QC — Market", md)
            self.assertIn("## Gate publish", md)
            self.assertIn("DIBLOKIR", md)
            # qc_gate on the same manifest agrees, and binding is still OK.
            res = review.qc_gate(ep, man)
            self.assertTrue(res["blocked"])
            self.assertTrue(res["binding_ok"])
            # Changing one byte of the video invalidates the QC (audit AC 1).
            vid.write_bytes(vid.read_bytes() + b"\x00")
            res2 = review.qc_gate(ep, man)
            self.assertTrue(res2["blocked"])
            self.assertFalse(res2["binding_ok"])

    def test_review_parts_writes_split_report(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            part = tmp / "ep04_part1.mp4"
            _synth_video(part)
            (tmp / "ep04_part1.srt").write_text(
                "1\n00:00:00,000 --> 00:00:02,000\nMalam itu.\n", encoding="utf-8")
            m = {"kind": "vertical_parts", "outdir": str(tmp), "base": "ep04",
                 "parts": [{"n": 1, "file": "ep04_part1.mp4", "words": 8,
                            "first_beat": "b160", "last_beat": "b165",
                            "first_line": "Malam itu.", "last_line": "Aku mendengar sesuatu.",
                            "first3": []}]}
            ep = Episode("juru-kunci", "ep04")
            path = review.review_parts(ep, m)
            self.assertTrue(path.exists())
            qc = json.loads((tmp / "review_report.json").read_text(encoding="utf-8"))
            for layer in ("technical", "creative", "market"):
                self.assertIn(qc["layers"][layer]["status"], review.QC_STATUSES)
            self.assertIn("parts", qc["binding"])


if __name__ == "__main__":
    unittest.main()
