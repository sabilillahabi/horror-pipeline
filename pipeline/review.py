"""`review`: technical self-check of the last render → output/review_report.md + contact sheets.

Reads cache/render[_preview].json (written by `build`) and checks loudness, bed level, shot lengths,
silence, black/frozen video and subtitles; contact sheets (one frame every 4 s, subtitles burned in as
in the review copy) are for a human/visual pass.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .common import (PART_MAX_S, ROOT, WPM_HIGH, WPM_LOW, Episode, PipelineError, fmt_ts, info, ok,
                     step, warn)

LUFS_TARGET, LUFS_TOL, TP_MAX = -14.0, 1.0, -1.5   # V3 A08: final file, LUFS -14 ±1, TP <= -1.5 dBTP
BED_MAX_GAP, BED_MIN_GAP = 26.0, 12.0     # bed (music+ambience) in pauses vs voice during speech
SHOT_WARN = 12.0
SILENCE_DB, SILENCE_MIN = -50.0, 3.0
SHEET_EVERY, SHEET_COLS, SHEET_ROWS, THUMB_W = 4.0, 4, 4, 480
SUB_STYLE = ("FontName=Arial,FontSize=17,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
             "BorderStyle=1,Outline=1.6,Shadow=0.6,MarginV=22")  # same as the review copy


# ------------------------------------------------------------------ Three-Layer QC (P0-5, V3 §6, schema §1)
# Status dan severity TERKUNCI di references/15-shared-schema.md §1 — jangan inventarisasi
# nilai baru di sini. Gate: Technical dan Creative wajib PASS sebelum publish; Market
# NOT_EVALUATED tidak memblokir. Kegagalan teknis tidak punya override (audit correction 4).
QC_STATUSES = ("PASS", "PENDING_REVIEW", "NEEDS_FIX", "NOT_EVALUATED")
SEVERITIES = ("critical", "major", "minor")
LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET = "technical", "creative", "market"
DECISIONS_FILE = "qc_decisions.json"   # di dir episode; keputusan Sabil per finding


def make_finding(layer: str, timestamp: str, severity: str, evidence: str,
                 reviewer: str = "pipeline") -> dict:
    """Satu temuan QC (schema §1.3): timestamp, severity, evidence, decision, reviewer.
    `id` stabil (sha1 8-hex dari layer|timestamp|evidence) supaya keputusan Sabil yang
    tercatat di qc_decisions.json tetap menunjuk temuan yang sama di review berikutnya."""
    if layer not in (LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET):
        raise ValueError(f"layer QC tidak dikenal: {layer!r}")
    if severity not in SEVERITIES:
        raise ValueError(f"severity QC tidak dikenal: {severity!r}")
    fid = hashlib.sha1(f"{layer}|{timestamp}|{evidence}".encode("utf-8")).hexdigest()[:8]
    return {"id": fid, "layer": layer, "timestamp": timestamp, "severity": severity,
            "evidence": evidence, "decision": "", "decided_by": "", "reviewer": reviewer}


def layer_status(layer: str, findings: list, ran: bool, decisions: dict | None = None) -> str:
    """Status satu layer dari temuannya (schema §1.2). `ran=False` = section tidak dijalankan
    (missing QC) -> PENDING_REVIEW, memblokir publish. Aturan keputusan: critical yang belum
    diputuskan -> NEEDS_FIX; major yang belum diputuskan -> PENDING_REVIEW; minor hanya catatan.
    Keputusan Sabil yang tercatat bisa menutup major dan critical di Creative, tapi TIDAK
    PERNAH menutup temuan Technical (major maupun critical, release audit ae989d2
    temuan 2: kegagalan teknis tidak punya override; keputusan yang tercatat atas temuan
    Technical tidak mengubah status layer itu). Technical major yang sudah diputuskan
    tetap PENDING_REVIEW (bukan PASS): kegagalannya belum diperbaiki, hanya dicatat."""
    if not ran:
        return "PENDING_REVIEW"
    decisions = decisions or {}
    status = "PASS"
    for f in findings:
        sev = f.get("severity") if f.get("severity") in SEVERITIES else "major"
        dec = decisions.get(f["id"]) or ({"decision": f.get("decision"), "by": f.get("decided_by")}
                                         if f.get("decision") else None)
        decided = bool(dec and dec.get("decision"))
        if sev == "critical":
            if layer == LAYER_TECHNICAL or not decided:
                return "NEEDS_FIX"
            continue  # Creative critical yang sudah diputuskan Sabil -> lolos (aturan V3)
        if sev == "major":
            if layer == LAYER_TECHNICAL:
                status = "PENDING_REVIEW"  # keputusan tidak pernah menutup Technical
            elif not decided:
                status = "PENDING_REVIEW"
    return status


def gate_status(layers: dict) -> tuple[bool, list[str]]:
    """(blocked, reasons) dari status per layer. Technical dan Creative wajib PASS.
    Status hilang/invalid dan section yang tidak dijalankan memblokir publish.
    Market NOT_EVALUATED tidak memblokir."""
    reasons = []
    for layer in (LAYER_TECHNICAL, LAYER_CREATIVE):
        st = layers.get(layer)
        if st not in QC_STATUSES:
            reasons.append(f"{layer}: status invalid ({st!r}) — memblokir publish")
        elif st != "PASS":
            reasons.append(f"{layer}: {st} — memblokir publish")
    return (bool(reasons), reasons)


def decisions_path(ep: Episode) -> Path:
    return ep.dir / DECISIONS_FILE


def load_decisions(ep: Episode) -> dict:
    """{finding_id: {decision, by, date}} dari qc_decisions.json episode ({} bila belum ada)."""
    p = decisions_path(ep)
    if not p.exists():
        return {}
    try:
        return (json.loads(p.read_text(encoding="utf-8")) or {}).get("findings", {}) or {}
    except (json.JSONDecodeError, OSError):
        return {}


def record_decision(ep: Episode, finding_id: str, decision: str, by: str = "Sabil") -> Path:
    """Catat keputusan Sabil atas satu finding (dipakai gate berikutnya tanpa review ulang)."""
    p = decisions_path(ep)
    data = {}
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8")) or {}
        except (json.JSONDecodeError, OSError):
            data = {}
    data.setdefault("findings", {})[finding_id] = {
        "decision": decision, "by": by, "date": dt.date.today().isoformat()}
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def file_hash(path) -> str | None:
    """SHA-256 file (streaming); None bila file tidak ada/tidak bisa dibaca."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def qc_binding(out: Path, srt: Path | None, manifest: Path | None = None) -> dict:
    """QC terikat pada versi/hash output final (audit AC 1): perubahan media, audio,
    subtitle, atau visual setelah QC membatalkan QC terkait. Release audit ae989d2
    temuan 4: binding juga mencatat manifest render yang dipakai review (path + hash).
    Manifest berubah (atau laporan lama yang tidak mencatatnya) membatalkan QC."""
    b = {"output": str(out), "output_sha256": file_hash(out),
         "output_size": out.stat().st_size if out.exists() else None,
         "srt": str(srt) if srt else None,
         "srt_sha256": file_hash(srt) if srt is not None and Path(srt).exists() else None}
    if manifest is not None:
        b["manifest"] = str(manifest)
        b["manifest_sha256"] = file_hash(manifest)
    return b


def market_qc(ep: Episode) -> tuple[str, str]:
    """Market QC (schema §1.1): hipotesis pre-publish / metrik post-publish dicatat di
    qc_market.md episode atau section '## Market' di publish.md. Tanpa catatan ->
    NOT_EVALUATED (tidak memblokir publish)."""
    f = ep.dir / "qc_market.md"
    if f.exists() and f.read_text(encoding="utf-8").strip():
        return "PASS", f"catatan Market di {f.name}"
    pub = ep.dir / "publish.md"
    if pub.exists():
        txt = pub.read_text(encoding="utf-8")
        m = re.search(r"^## Market\b(.*?)(?=^## |\Z)", txt, re.M | re.S)
        if m and m.group(1).strip():
            return "PASS", "catatan Market di publish.md"
    return "NOT_EVALUATED", "belum ada catatan Market (qc_market.md / publish.md)"


def _seg_start(m: dict, key: str) -> float | None:
    for s in m.get("segments", []):
        if s.get("key") == key:
            return s.get("start")
    return None


def _beat_ts(m: dict, key: str) -> str:
    """Timestamp temuan untuk satu beat: 'mm:ss (key)' bila ada di manifest, key saja bila tidak."""
    t = _seg_start(m, key)
    return f"{fmt_ts(t)} ({key})" if t is not None else key


def continuity_findings(ep: Episode, m: dict, reviewer: str = "pipeline") -> list[dict]:
    """Temuan Creative QC dari Continuity Manifest (P0-4, audit AC 2): data kontinuitas
    yang relevan tapi hilang TIDAK BOLEH dianggap PASS. Error kontinuitas -> major;
    warning -> minor; beat bergambar tanpa intent (wajib per skema §2.9) -> satu temuan
    major agregat."""
    from .prompts import continuity_issues, continuity_warnings
    out = []
    for s in continuity_issues(ep):
        key = s.split(":", 1)[0].strip()
        out.append(make_finding(LAYER_CREATIVE, _beat_ts(m, key), "major", s, reviewer))
    no_intent = [b.key for b in ep.beats if b.visual == "image" and not b.intent]
    if no_intent:
        out.append(make_finding(
            LAYER_CREATIVE, "00:00 (seluruh file)", "major",
            f"{len(no_intent)} beat bergambar tanpa intent (wajib per skema §2.9): "
            + ", ".join(no_intent[:5]) + (f" (+{len(no_intent) - 5} lagi)" if len(no_intent) > 5 else ""),
            reviewer))
    for s in continuity_warnings(ep):
        if "tanpa intent" in s:
            continue  # sudah dihitung langsung di atas sebagai temuan major agregat
        key = s.split(":", 1)[0].strip()
        out.append(make_finding(LAYER_CREATIVE, _beat_ts(m, key), "minor", s, reviewer))
    return out


def dialogue_findings(ep: Episode, m: dict, reviewer: str = "pipeline") -> list[dict]:
    """Satu temuan Creative QC agregat untuk dialog tanpa coverage (P1-3, C05):
    beat dialog bergambar tanpa `dialogue_mode` tercatat. Mirrors the no-intent
    aggregate above: one major finding, not one per beat. A dialogue beat is
    spoken by a character (not the narrator) with text on an image shot.
    P1-3 only adds this finding; the audit wave reworks review.py gating later."""
    from .common import DIALOGUE_MODES
    no_mode, bad_mode = [], []
    for b in ep.beats:
        if b.speaker.lower() == "narrator" or not b.text or b.visual != "image":
            continue
        if not b.dialogue_mode:
            no_mode.append(b.key)
        elif b.dialogue_mode not in DIALOGUE_MODES:
            bad_mode.append(b.key)
    out = []
    if no_mode:
        out.append(make_finding(
            LAYER_CREATIVE, "00:00 (seluruh file)", "major",
            f"{len(no_mode)} beat dialog tanpa dialogue_mode (vo|direct|reaction, C05): "
            + ", ".join(no_mode[:5]) + (f" (+{len(no_mode) - 5} lagi)" if len(no_mode) > 5 else ""),
            reviewer))
    if bad_mode:
        out.append(make_finding(
            LAYER_CREATIVE, "00:00 (seluruh file)", "major",
            f"{len(bad_mode)} beat dialog dengan dialogue_mode tidak dikenal: "
            + ", ".join(bad_mode[:5]) + (f" (+{len(bad_mode) - 5} lagi)" if len(bad_mode) > 5 else ""),
            reviewer))
    return out


_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_REVIEWER_RE = re.compile(r"(?im)\b(?:dicek|diperiksa|reviewer|oleh)\s*:?\s+([A-Za-z][\w.-]*)")
_WHAT_MARKERS = ("review_sheet", "first_frames", "frame", "playback", "diputar", "ditonton")


def _playback_evidence(text: str, base: str) -> tuple[str | None, str | None]:
    """(nama reviewer, tanggal) bila catatan merekam bukti playback: apa yang diputar
    (nama output/base atau sumber frame/playback), kapan (tanggal YYYY-MM-DD), oleh siapa
    (nama reviewer, "pipeline", identitas build otomatis, tidak dihitung sebagai reviewer).
    (None, None) bila salah satu unsur hilang. Konvensi yang sudah dipakai catatan
    ep02/ep03: "Dicek <nama> <tanggal>, dari <sumber frame>", aturan ini hanya
    memformalkan konvensi itu, bukan format baru."""
    low = text.lower()
    if base.lower() not in low and not any(k in low for k in _WHAT_MARKERS):
        return None, None
    d = _DATE_RE.search(text)
    if not d:
        return None, None
    m = _REVIEWER_RE.search(text)
    if not m:
        return None, None
    name = m.group(1).strip(".,:;")
    if not name or name.lower() == "pipeline":
        return None, None
    return name, d.group(0)


def visual_findings(ep: Episode, outdir: Path, base: str, reviewer: str = "pipeline") -> tuple[list[dict], str]:
    """Cek visual Creative QC: catatan frame/playback manusia di review_visual_*.md wajib ada
    (schema §1.1: contact sheet saja tidak cukup) DAN merekam bukti playback, apa yang
    diputar, kapan, oleh siapa, DAN reviewer-nya independen, bukan pembuat video
    (schema §1.3; release audit ae989d2 temuan 3). Reviewer adalah nama yang menjalankan
    review (`--reviewer`); "pipeline" adalah identitas build otomatis (pembuat), jadi
    review yang dijalankan pipeline tidak pernah menutup cek visual. Final-audit
    closure item 1: reviewer yang dicatat di notes HARUS SAMA dengan identitas
    `--reviewer` yang menjalankan review (case-insensitive); reviewer A di catatan
    sementara review dijalankan B bukan QC independen, tidak bisa di-waive. Belum
    dicek / bukti tidak lengkap / reviewer bukan independen / reviewer tidak cocok
    -> major; sudah lengkap dan cocok -> lolos."""
    notes = Path(outdir) / f"review_visual_{base}.md"
    if not notes.exists() or "belum dicek" in notes.read_text(encoding="utf-8"):
        return ([make_finding(LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                              f"cek visual belum dilakukan — tulis temuan frame/playback di {notes.name} "
                              "(contact sheet saja tidak cukup)", reviewer)],
                f"cek visual belum dilakukan ({notes.name})")
    text = notes.read_text(encoding="utf-8")
    who, when = _playback_evidence(text, base)
    if who is None or when is None:
        return ([make_finding(LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                              f"cek visual belum bisa ditutup, catatan di {notes.name} harus merekam "
                              "bukti playback: apa yang diputar, kapan (tanggal YYYY-MM-DD), oleh siapa "
                              "(nama reviewer). Contact sheet saja tidak cukup", reviewer)],
                f"cek visual belum lengkap, bukti playback tidak tercatat ({notes.name})")
    if not reviewer or reviewer.lower() == "pipeline":
        return ([make_finding(LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                              "cek visual butuh reviewer independen, jalankan review dengan "
                              "--reviewer <nama> (bukan pipeline, pembuat video)", reviewer)],
                "cek visual butuh reviewer independen (--reviewer <nama>)")
    if who.lower() != reviewer.lower():
        return ([make_finding(LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                              f"cek visual belum bisa ditutup, reviewer di catatan ({who}) tidak cocok "
                              f"dengan reviewer yang menjalankan review ({reviewer}), cek visual harus "
                              "dilakukan oleh reviewer yang sama dengan yang menjalankan review, "
                              "tidak bisa di-waive", reviewer)],
                f"cek visual: reviewer catatan ({who}) tidak cocok dengan reviewer review ({reviewer})")
    return [], f"cek visual tercatat di {notes.name} (diputar oleh {who}, {when})"


def parts_binding(outdir: Path, parts: list[dict], manifest: Path | None = None) -> dict:
    """Binding QC untuk output multi-file (vertical parts): sha256 gabungan per part + SRT-nya.
    Satu part berubah -> binding tidak cocok -> QC harus diulang. Release audit ae989d2
    temuan 4: manifest render yang dipakai review ikut dicatat (path + hash)."""
    per, srt_hashes = {}, []
    for p in parts or []:
        f = Path(outdir) / p.get("file", "")
        per[p.get("file", "")] = file_hash(f)
        s = f.with_suffix(".srt")
        if s.exists():
            srt_hashes.append(file_hash(s))
    joined = "|".join(f"{k}:{v}" for k, v in sorted(per.items()))
    b = {"output": str(outdir),
         "output_sha256": hashlib.sha256(joined.encode("utf-8")).hexdigest(),
         "output_size": None, "parts": per,
         "srt": None,
         "srt_sha256": hashlib.sha256("|".join(sorted(srt_hashes)).encode("utf-8")).hexdigest()
                       if srt_hashes else None}
    if manifest is not None:
        b["manifest"] = str(manifest)
        b["manifest_sha256"] = file_hash(manifest)
    return b


class _QC:
    """Kolektor temuan per layer + catatan lolos untuk satu review."""

    def __init__(self, reviewer: str = "pipeline"):
        self.reviewer = reviewer
        self.findings: dict[str, list[dict]] = {LAYER_TECHNICAL: [], LAYER_CREATIVE: [],
                                                LAYER_MARKET: []}
        self.passes: list[str] = []

    def add(self, layer: str, timestamp: str, severity: str, evidence: str) -> dict:
        f = make_finding(layer, timestamp, severity, evidence, self.reviewer)
        self.findings[layer].append(f)
        return f

    def ok(self, text: str) -> None:
        self.passes.append(text)

    def statuses(self, decisions: dict | None = None, market: tuple[str, str] | None = None) -> dict:
        st = {layer: layer_status(layer, fs, True, decisions)
              for layer, fs in self.findings.items()}
        if market is not None:
            st[LAYER_MARKET] = market[0]
        return st


def _rel(p: Path) -> str:
    """Path untuk log: relatif terhadap repo bila di dalam repo, absolut bila di luar
    (mis. review atas salinan fixture di temp dir)."""
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def _finding_lines(findings: list[dict]) -> list[str]:
    """Satu baris markdown per temuan, dengan semua field wajib skema §1.3."""
    rows = []
    for f in findings:
        line = (f"- [{f['id']}] `{f['timestamp']}` **{f['severity']}** — {f['evidence']} "
                f"(reviewer: {f['reviewer']})")
        if f.get("decision"):
            line += f" — keputusan {f['decided_by']}: {f['decision']}"
        rows.append(line)
    return rows


def _latest_manifest(ep: Episode) -> Path | None:
    cands = sorted(ep.cache.glob("render*.json"), key=lambda p: p.stat().st_mtime)
    return cands[-1] if cands else None


def qc_gate(ep: Episode, manifest: Path | None = None) -> dict:
    """Gate publish: baca review_report.json terbaru untuk render ini, verifikasi binding
    hash output/SRT, terapkan keputusan Sabil yang tercatat sesudah review, lalu nilai gate.
    Tidak me-raise; pemanggil yang menentukan exit code. Missing QC / status invalid /
    hash tidak cocok -> blocked."""
    if manifest is None:
        manifest = _latest_manifest(ep)
    if manifest is None:
        return {"blocked": True, "missing_qc": True, "layers": {}, "binding_ok": False,
                "reasons": ["tidak ada manifest render — QC belum pernah dijalankan"],
                "report": None, "output": None}
    m = json.loads(Path(manifest).read_text(encoding="utf-8"))
    vertical_parts = m.get("kind") == "vertical_parts"
    out = Path(m["outdir"]) if vertical_parts else Path(m["output"])
    qpath = out / "review_report.json" if vertical_parts else out.parent / "review_report.json"
    if not qpath.exists():
        return {"blocked": True, "missing_qc": True, "layers": {}, "binding_ok": False,
                "reasons": [f"tidak ada {qpath.name} — QC belum dijalankan (missing QC memblokir publish)"],
                "report": str(qpath), "output": str(out)}
    try:
        qc = json.loads(qpath.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"blocked": True, "missing_qc": False, "layers": {}, "binding_ok": False,
                "reasons": [f"{qpath.name} rusak (bukan JSON valid), QC harus diulang"],
                "report": str(qpath), "output": str(out)}
    reasons = []
    b = qc.get("binding", {}) if isinstance(qc, dict) else {}
    if not isinstance(qc, dict) or not isinstance(qc.get("layers"), dict):
        return {"blocked": True, "missing_qc": False, "layers": {}, "binding_ok": False,
                "reasons": [f"{qpath.name} rusak (struktur layers tidak valid), QC harus diulang"],
                "report": str(qpath), "output": str(out)}
    # Release audit ae989d2 temuan 4, fail closed: laporan dengan status tersimpan
    # yang invalid/tidak dikenal, section bukan dict, atau findings bukan list
    # memblokir publish (laporan rusak/tamper tidak boleh lolos diam-diam).
    # Final-audit closure item 2: field status/ran/findings yang HILANG di
    # Technical/Creative juga memblokir: laporan dengan status PASS tersimpan
    # tapi tanpa findings/ran tidak boleh lolos diam-diam.
    report_ok = True
    for layer in (LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET):
        sec = qc["layers"].get(layer)
        if sec is None:
            continue  # section hilang -> PENDING_REVIEW di bawah, sudah memblokir
        if not isinstance(sec, dict):
            reasons.append(f"status {layer} di laporan invalid (section bukan object), QC harus diulang")
            report_ok = False
            continue
        st = sec.get("status")
        if st is not None and st not in QC_STATUSES:
            reasons.append(f"status {layer} di laporan invalid ({st!r}), QC harus diulang")
            report_ok = False
        if "findings" in sec and not isinstance(sec["findings"], list):
            reasons.append(f"temuan {layer} di laporan invalid (findings bukan list), QC harus diulang")
            report_ok = False
        if layer in (LAYER_TECHNICAL, LAYER_CREATIVE):
            for key in ("status", "ran", "findings"):
                if key not in sec:
                    reasons.append(f"{layer}: field {key} hilang di laporan "
                                   "(QC tidak lengkap), QC harus diulang")
                    report_ok = False
    binding_ok = True
    # Manifest render yang dipakai review ikut terikat (temuan 4): berubah, berganti
    # file, atau tidak tercatat di binding -> QC batal (fail closed, laporan lama
    # tanpa manifest_sha256 harus di-review ulang).
    bound_man = b.get("manifest_sha256")
    if bound_man is None:
        reasons.append("binding QC tidak mencatat manifest render (laporan lama), QC harus diulang")
        binding_ok = False
    else:
        if b.get("manifest") is not None and str(b["manifest"]) != str(manifest):
            reasons.append("manifest render berganti sejak QC, QC harus diulang pada manifest baru")
            binding_ok = False
        cur_man = file_hash(manifest)
        if cur_man is None:
            reasons.append(f"manifest render tidak ada: {manifest}, tidak bisa verifikasi binding")
            binding_ok = False
        elif cur_man != bound_man:
            reasons.append("manifest render berubah sejak QC (hash tidak cocok), QC harus diulang")
            binding_ok = False
    if vertical_parts:
        cur = parts_binding(out, m.get("parts") or [])
        if b.get("output_sha256") != cur["output_sha256"]:
            reasons.append("salah satu part berubah sejak QC (hash tidak cocok) — QC harus diulang")
            binding_ok = False
        if b.get("srt_sha256") != cur["srt_sha256"]:
            reasons.append("subtitle part berubah sejak QC (hash tidak cocok) — QC harus diulang")
            binding_ok = False
    else:
        cur_out = file_hash(out)
        if cur_out is None:
            reasons.append(f"output tidak ada: {out}")
            binding_ok = False
        elif b.get("output_sha256") != cur_out:
            reasons.append("output berubah sejak QC (hash tidak cocok) — QC harus diulang pada output baru")
            binding_ok = False
        srt = Path(m["srt"]) if m.get("srt") else None
        if b.get("srt_sha256") is not None:
            # QC terikat pada sebuah SRT: SRT itu harus masih ada dan cocok. Dihapus
            # (atau manifest tidak lagi menunjuknya) -> QC batal, bukan lolos diam-diam.
            if srt is None or not srt.exists():
                reasons.append("subtitle yang terikat QC tidak ada lagi (dihapus), QC harus diulang")
                binding_ok = False
            elif file_hash(srt) != b["srt_sha256"]:
                reasons.append("subtitle berubah sejak QC (hash tidak cocok), QC harus diulang pada output baru")
                binding_ok = False
        elif srt is not None and srt.exists() and file_hash(srt) is not None:
            reasons.append("subtitle muncul setelah QC (tidak terikat), QC harus diulang")
            binding_ok = False
    decisions = load_decisions(ep)
    layers = {}
    for layer in (LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET):
        sec = (qc.get("layers") or {}).get(layer)
        if sec is None or not isinstance(sec, dict):
            layers[layer] = "PENDING_REVIEW" if layer != LAYER_MARKET else "NOT_EVALUATED"
        elif layer == LAYER_MARKET:
            layers[layer] = sec.get("status") if sec.get("status") in QC_STATUSES else "NOT_EVALUATED"
        elif ("status" not in sec or "ran" not in sec
              or not isinstance(sec.get("findings"), list)):
            # Final-audit closure item 2: field hilang di Technical/Creative
            # tidak boleh dihitung ulang jadi PASS: section ini PENDING_REVIEW.
            layers[layer] = "PENDING_REVIEW"
        else:
            layers[layer] = layer_status(layer, sec["findings"], sec["ran"], decisions)
    blocked, greasons = gate_status(layers)
    return {"blocked": blocked or not binding_ok or not report_ok, "missing_qc": False,
            "layers": layers,
            "binding_ok": binding_ok, "reasons": reasons + greasons,
            "report": str(qpath), "output": str(out)}


def _ff(args: list, cwd=None) -> str:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *map(str, args)], cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise PipelineError(f"ffmpeg (review) gagal:\n{p.stderr[-800:]}")
    return p.stderr


# ------------------------------------------------------------------ checks
def loudness(out: Path) -> dict:
    """Integrated loudness + true peak of a finished file (ebur128). A file with no measurable
    audio fails loudly (PipelineError) instead of passing silently or crashing on the parse."""
    s = _ff(["-i", out, "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"])
    summ = s[s.rfind("Summary:"):]
    m = re.search(r"I:\s*(-?[\d.]+) LUFS", summ)
    if m is None:
        raise PipelineError(f"loudness tidak bisa diukur (tidak ada trek audio?): {out}")
    g = lambda pat: float(re.search(pat, summ).group(1))  # noqa: E731
    return {"I": float(m.group(1)), "LRA": g(r"LRA:\s*(-?[\d.]+) LU"),
            "TP": g(r"Peak:\s*(-?[\d.]+|-inf) dBFS") if "Peak:" in summ else None}


def bed_gap(m: dict) -> dict | None:
    from .sound import _emean, _momentary, _psum
    st = m["stems"]
    if not all(Path(st[k]).exists() for k in ("music", "amb")):
        return None
    voice, music, amb = (_momentary(Path(p)) for p in (m["narration"], st["music"], st["amb"]))
    story = [s for s in m["segments"] if s["kind"] in ("beat", "lead", "recap", "card")]
    if not story:
        return None
    s0 = story[0]["story_start"]
    end = story[-1]["story_start"] + story[-1]["slot"]
    speech = [(s["story_start"] + s["lead"], s["story_start"] + s["lead"] + s["audio_dur"])
              for s in story if s["audio_dur"] > 0.8]
    muted = {k.lower() for k in m.get("mute_on_beats", [])}
    mute_iv = [(s["story_start"], s["story_start"] + s["slot"]) for s in story if s["key"].lower() in muted]
    inside = lambda t, iv, a=0.0, b=0.0: any(x - a <= t <= y + b for x, y in iv)  # noqa: E731
    v_sp = [v for t, v in voice if inside(t, speech, -0.4, -0.1)]          # well inside each line
    vmap = {round(t, 1): v for t, v in voice}
    bed = {round(t, 1): v for t, v in music}
    bed_all = [(t, _psum(bed.get(round(t, 1), -120.0), v)) for t, v in amb]
    # pauses: the 400 ms window holds (almost) no voice; skip mute_on_beats and the fades at either end
    pauses = [v for t, v in bed_all if s0 + 3.0 <= t <= end - 4.0 and vmap.get(round(t, 1), -120.0) < -45.0
              and not inside(t, mute_iv)]
    under = [v for t, v in bed_all if inside(t, speech, -0.4 - 0.25, -0.1)]
    if not v_sp or not pauses:
        return None
    vs, bp = _emean(v_sp), _emean(pauses)
    return {"voice": vs, "bed": bp, "gap": vs - bp, "pause_s": len(pauses) / 10,
            "under": _emean(under) if under else None}


def long_shots(m: dict) -> list[dict]:
    """Images on screen > SHOT_WARN s: one shot, or consecutive shots of the same image (split crops)."""
    rows, run_ = [], None
    for s in m["shots"] + [{"kind": None}]:
        same = run_ and s["kind"] == "image" and s.get("src") == run_["src"]
        if same:
            run_["slot"] += s["slot"]
            run_["n"] += 1
            continue
        if run_ and run_["slot"] > SHOT_WARN + 1e-3:
            rows.append(run_)
        run_ = ({"start": s["start"], "src": s["src"], "slot": s["slot"], "n": 1, "crop": s.get("crop")}
                if s["kind"] == "image" else None)
    return rows


def _seg_at(m: dict, t: float) -> list[dict]:
    return [s for s in m["segments"] if s["start"] - 0.05 <= t <= s["start"] + s["slot"] + 0.05]


def _intentional(m: dict, a: float, b: float) -> str | None:
    """Why a silent/black stretch [a, b] is on purpose, or None."""
    muted = {k.lower() for k in m.get("mute_on_beats", [])}
    segs = [s for s in m["segments"] if s["start"] < b - 0.2 and s["start"] + s["slot"] > a + 0.2]
    why, plain = [], False
    for s in segs:
        if s["kind"] in ("lead", "outro", "intro", "card"):
            why.append({"lead": "cold open", "outro": "outro", "intro": "intro", "card": "kartu bab"}[s["kind"]])
        elif s["visual"] in ("black", "text_card"):
            why.append(f"{s['key']} ({s['visual']})")
        elif (s["pause_after"] or 0) >= 2.0:
            why.append(f"{s['key']} (pause_after {s['pause_after']}s)")
        elif s["key"].lower() in muted:
            why.append(f"{s['key']} (mute_on_beats)")
        else:
            plain = True
    # a stretch is only "intentional" if every segment it covers is one of the above
    return " + ".join(why) if why and not plain else None


def silences(m: dict, out: Path) -> list[dict]:
    s = _ff(["-i", out, "-map", "0:a", "-af", f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN}",
             "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", s)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", s)]
    rows = []
    for i, a in enumerate(starts):
        b = ends[i] if i < len(ends) else m["total"]
        rows.append({"a": max(0.0, a), "b": b, "why": _intentional(m, a, b)})
    return rows


def video_gaps(m: dict, out: Path) -> dict:
    s = _ff(["-i", out, "-an", "-vf", "scale=480:-2,blackdetect=d=1.0:pic_th=0.98:pix_th=0.08,"
             "freezedetect=n=-55dB:d=5", "-f", "null", "-"])
    black = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", s)]
    fs = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", s)]
    fe = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", s)]
    freeze = [(a, fe[i] if i < len(fe) else m["total"]) for i, a in enumerate(fs)]
    tag = lambda iv: [{"a": a, "b": b, "why": _intentional(m, a, b)} for a, b in iv]  # noqa: E731
    return {"black": tag(black), "freeze": tag(freeze)}


def subtitles(m: dict) -> dict:
    srt = Path(m["srt"])
    if not srt.exists():
        return {"cues": 0, "times": [], "issues": ["SRT tidak ada"]}
    blocks = [b for b in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8").strip()) if b.strip()]
    ts = lambda x: sum(float(p) * f for p, f in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))  # noqa: E731
    cues, issues = [], []
    for b in blocks:
        ln = b.splitlines()
        a, z = (ts(x.strip()) for x in ln[1].split("-->"))
        cues.append((a, z, " ".join(ln[2:])))
    for i, (a, z, t) in enumerate(cues):
        if i and a < cues[i - 1][1] - 0.01:
            issues.append(f"cue {i + 1} tumpang tindih dengan cue {i} ({fmt_ts(a)})")
        cps = len(t) / max(0.01, z - a)
        if cps > 22:
            issues.append(f"cue {i + 1} terlalu cepat dibaca: {cps:.0f} karakter/detik ({fmt_ts(a)})")
    if m.get("channel"):
        from .channel import Channel
        tag = Channel(m["channel"]).tagline.split(".")[0]
        if any(tag in t for _, _, t in cues):
            issues.append("tagline channel masih ada di subtitle")
    return {"cues": len(cues), "times": [a for a, _, _ in cues], "issues": issues}


def _subtitle_severity(issue: str) -> str:
    """critical: cue tidak bisa dibaca / SRT hilang; major: bisa dibaca tapi di luar batas."""
    if "tumpang tindih" in issue or "SRT tidak ada" in issue:
        return "critical"
    return "major"


def narration(m: dict, ep: Episode) -> dict:
    """P0-1 (V3 §A A07): compare the mix/narration transcript against the script.
    Transcribes the narration stem once (cached), aligns it per beat with the
    proven anchor/interpolate/positional logic (`whisper.word_times_for_beat`),
    and counts beats Whisper-timed vs proportional fallback. Acceptance (§G):
    >=95% of beats Whisper-timed; every fallback beat is listed in the review.
    A mix whose transcript cannot be aligned is a NEEDS FIX, not a silent pass."""
    from . import whisper as W

    narr = Path(m.get("narration", ""))
    if not narr.exists():
        return {"timed": 0, "fallback": [], "total": 0, "pct": 0.0,
                "issues": ["trek narasi tidak ada - transkrip mix tidak bisa dicek"]}
    try:
        W.whisper_bin()
    except PipelineError:
        return {"timed": 0, "fallback": [], "total": 0, "pct": 0.0,
                "issues": ["Whisper tidak tersedia - transkrip mix tidak terverifikasi"]}
    # Model "tiny" here (not "small"): the check only needs word order/count
    # for alignment, and the transcript is cached - the first review after a
    # narration change pays the transcription cost once, later reviews reuse it.
    words = W.transcribe_mix(ep, narr, model=W.MODEL_WAV)
    res = W.mix_alignment(ep, m["segments"], words)
    issues = []
    if res["total"] and res["pct"] < 95.0:
        issues.append(f"hanya {res['timed']}/{res['total']} beat ({res['pct']:.0f}%) "
                      "Whisper-timed (batas >=95%)")
    return {**res, "issues": issues}


def chapters(ep: Episode, m: dict) -> dict:
    out = Path(m["output"])
    desc = ep.output / ("description.txt" if not out.stem.startswith("preview_") else f"description_{out.stem}.txt")
    if not desc.exists():
        return {"file": None, "stamps": [], "issues": ["deskripsi tidak ada"]}
    stamps = re.findall(r"^(\d{2}:\d{2}(?::\d{2})?) (.+)$", desc.read_text(encoding="utf-8"), re.M)
    want = sorted({s["chapter"] for s in m["segments"] if s["chapter"] is not None})
    issues = []
    if not stamps or stamps[0][0] not in ("00:00", "00:00:00"):
        issues.append("timestamp pertama bukan 00:00")
    if len([x for x in stamps if x[1].startswith(("Bab", "Part"))]) != len(want):
        issues.append(f"{len(stamps)} timestamp untuk {len(want)} part")
    return {"file": desc.name, "stamps": stamps, "issues": issues}


def thumbs_check(ep: Episode) -> list[str]:
    """thumbnail/thumbnail_16x9.jpg (1280x720, < 2 MB) and thumbnail_9x16.jpg (1080x1920)."""
    from . import thumbs
    issues = []
    for r, (w, h) in thumbs.SIZES.items():
        p = thumbs.path(ep, r)
        if not p.exists():
            issues.append(f"thumbnail_{r}.jpg tidak ada")
            continue
        with Image.open(p) as im:
            if im.size != (w, h):
                issues.append(f"thumbnail_{r}.jpg {im.size[0]}x{im.size[1]} (harus {w}x{h})")
        if r == "16x9" and p.stat().st_size > 2 * 1024 * 1024:
            issues.append(f"thumbnail_16x9.jpg {p.stat().st_size / 1e6:.2f} MB (> 2 MB, ditolak YouTube)")
    return issues


def parts_check(m: dict) -> list[dict]:
    """Each IG/FB part file: duration, loudness, true peak, silence and black frames outside the cards."""
    outdir = Path(m["output"]).parent
    rows = []
    for p in m.get("parts") or []:
        f = outdir / p.get("file", "")
        if not f.is_file():
            rows.append({"n": p["n"], "file": f.name, "issues": ["file tidak ada"]})
            continue
        L = loudness(f)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                    "csv=p=0", str(f)], stdout=subprocess.PIPE, text=True).stdout.strip() or 0)
        start_card, end_card = 1.0, (0.0 if p["last"] else 1.5)
        to_full = lambda t: t - start_card + p["a"]  # noqa: E731
        s = _ff(["-i", f, "-af", f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN}", "-vf",
                 "scale=320:-2,blackdetect=d=1.0:pic_th=0.98:pix_th=0.08", "-f", "null", "-"])
        issues = []
        s_starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", s)]
        s_ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", s)]
        for i, a in enumerate(s_starts):
            b = s_ends[i] if i < len(s_ends) else dur
            if b <= start_card + 0.2 or a >= dur - end_card - 0.2:
                continue
            if not _intentional(m, to_full(a), to_full(b)):
                issues.append(f"hening {fmt_ts(a)}–{fmt_ts(b)}")
        for a, b in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)", s):
            a, b = float(a), float(b)
            if b <= start_card + 0.3 or a >= dur - end_card - 0.3:
                continue
            if not _intentional(m, to_full(max(a, start_card)), to_full(min(b, dur - end_card))):
                issues.append(f"layar hitam {fmt_ts(a)}–{fmt_ts(b)}")
        if abs(L["I"] - LUFS_TARGET) > LUFS_TOL:
            issues.append(f"loudness {L['I']:.1f} LUFS")
        if L["TP"] is None or L["TP"] > TP_MAX:
            issues.append(f"true peak {L['TP']} dBTP")
        if dur > 180.0 + 0.05:
            issues.append(f"durasi {fmt_ts(dur)} > 3 menit")
        rows.append({"n": p["n"], "file": f.name, "dur": dur, "I": L["I"], "TP": L["TP"],
                     "cover": f.with_name(f.stem + "_cover.jpg").exists(), "issues": issues})
    return rows


def threads_check(ep: Episode) -> dict | None:
    """output/threads/threads.json: posts over the Threads limit, threads over 15 posts."""
    f = ep.output / "threads" / "threads.json"
    if not f.exists():
        return None
    from .threads import HARD_LIMIT, MAX_POSTS
    th = json.loads(f.read_text(encoding="utf-8"))
    issues = []
    for t in th:
        issues += [f"{t['bab']} post {i}: {n} karakter (> {HARD_LIMIT})" for i, n in enumerate(t["posts"], 1) if n > HARD_LIMIT]
        if len(t["posts"]) > MAX_POSTS:
            issues.append(f"{t['bab']}: {len(t['posts'])} post (> {MAX_POSTS})")
    return {"n": len(th), "threads": th, "issues": issues}


# ------------------------------------------------------------------ contact sheets
def contact_sheets(m: dict, ep: Episode, prefix: str = "review_sheet") -> list[Path]:
    out, srt = Path(m["output"]), Path(m["srt"])
    base = out.parent
    for old in base.glob(f"{prefix}_[0-9]*.png"):
        old.unlink()
    vertical = bool(m.get("vertical"))
    cols, rows, thumb = (6, 3, 300) if vertical else (SHEET_COLS, SHEET_ROWS, THUMB_W)
    tmp = Path(tempfile.mkdtemp(prefix="review_", dir=ep.cache))
    try:
        # subtitles burned like the review copy, unless the video already has them burned in
        sub = (f",subtitles={srt.name}:force_style='{SUB_STYLE}'"
               if srt.exists() and not m.get("burned_subs") else "")
        vf = (f"trim=start={SHEET_EVERY / 2},select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,"
              f"{SHEET_EVERY - 0.02})'{sub},scale={thumb}:-2")
        _ff(["-i", out, "-an", "-vf", vf, "-fps_mode", "vfr", tmp / "f_%04d.png"], cwd=srt.parent)
        frames = sorted(tmp.glob("f_*.png"))
        from . import fonts
        fnt = fonts.font("sans_bold", 18)
        per = cols * rows
        sheets = []
        for n in range(0, len(frames), per):
            batch = frames[n:n + per]
            w0, h0 = Image.open(batch[0]).size
            pad = 6
            sheet = Image.new("RGB", (cols * (w0 + pad) + pad, rows * (h0 + pad) + pad), (40, 40, 40))
            d = ImageDraw.Draw(sheet)
            for j, f in enumerate(batch):
                t = SHEET_EVERY / 2 + (n + j) * SHEET_EVERY
                x, y = pad + (j % cols) * (w0 + pad), pad + (j // cols) * (h0 + pad)
                sheet.paste(Image.open(f), (x, y))
                segs = _seg_at(m, t)
                label = f"{fmt_ts(t)}  {segs[0]['key'] if segs else ''}"
                d.rectangle((x, y, x + fnt.getlength(label) + 10, y + 26), fill=(0, 0, 0))
                d.text((x + 5, y + 3), label, font=fnt, fill=(255, 210, 60))
            p = base / f"{prefix}_{n // per + 1:02d}.png"
            sheet.save(p)
            sheets.append(p)
        return sheets
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def crop_maps(m: dict) -> list[Path]:
    """Vertical only: each source image with its 9:16 window (yellow = start, cyan = end of a pan)."""
    base = Path(m["output"]).parent
    for old in base.glob("review_crops_*.png"):
        old.unlink()
    seen, tiles = set(), []
    from . import fonts
    fnt = fonts.font("sans_bold", 16)
    TW = 420
    for c in m.get("crops", []):
        if c["key"] in seen:
            continue
        seen.add(c["key"])
        img = Image.open(c["src"]).convert("RGB")
        s = TW / img.width
        th = img.resize((TW, int(img.height * s)))
        d = ImageDraw.Draw(th)
        bx0, by0, bx1, by1 = (v * s for v in c["box"])
        if (bx1 - bx0) < TW - 2:
            d.rectangle((bx0, by0, bx1, by1), outline=(150, 150, 150), width=1)
        rw = bx1 - bx0
        ww = (by1 - by0) * 9 / 16
        for x, col in ((c["x0"], (255, 210, 60)), (c["x1"], (60, 220, 255))):
            left = bx0 + min(max(0, x * rw - ww / 2), rw - ww)
            d.rectangle((left, by0, left + ww, by1 - 1), outline=col, width=3)
            if c["mode"] != "pan":
                break
        label = f"{c['key']} · {c['mode']} · {c['why']}"
        tile = Image.new("RGB", (TW, th.height + 24), (25, 25, 25))
        tile.paste(th, (0, 24))
        ImageDraw.Draw(tile).text((4, 3), label[:52], font=fnt, fill=(255, 255, 255))
        tiles.append(tile)
    out, per, cols = [], 12, 4
    for n in range(0, len(tiles), per):
        batch = tiles[n:n + per]
        th = max(t.height for t in batch)
        rows = (len(batch) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (TW + 6) + 6, rows * (th + 6) + 6), (40, 40, 40))
        for j, t in enumerate(batch):
            sheet.paste(t, (6 + (j % cols) * (TW + 6), 6 + (j // cols) * (th + 6)))
        p = base / f"review_crops_{n // per + 1:02d}.png"
        sheet.save(p)
        out.append(p)
    return out


# ------------------------------------------------------------------ report
def wpm_by_part(ep: Episode, m: dict) -> list[dict]:
    """Words per minute per script part, from the long video's segments (part = beat range incl. pauses)."""
    rows = {}
    for s in m["segments"]:
        if s["kind"] != "beat" or s["chapter"] is None:
            continue
        b = ep.resolve_ref(s["key"])
        if b is not None and b.long_only:
            continue
        r = rows.setdefault(s["chapter"], {"n": s["chapter"] + 1, "a": s["start"], "b": 0.0, "words": 0})
        r["b"] = s["start"] + s["slot"]
        r["words"] += s.get("words", 0)
    out = []
    for r in rows.values():
        r["dur"] = r["b"] - r["a"]
        r["wpm"] = r["words"] / (r["dur"] / 60) if r["dur"] else 0.0
        out.append(r)
    return sorted(out, key=lambda r: r["n"])


# ------------------------------------------------------------------ vertical parts
FIRST_S, LUMA_MIN = 3.0, 20.0


def _first_lumas(f: Path) -> list[tuple[float, float]]:
    """Mean luma (0-255) of frames every 0.25 s over the first 3 s."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-t", f"{FIRST_S:.2f}", "-i", str(f), "-an", "-vf",
                        "fps=4,scale=270:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                        "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       encoding="utf-8", errors="replace")
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", p.stderr)]
    ys = [float(x) for x in re.findall(r"YAVG=([\d.]+)", p.stderr)]
    return list(zip(ts, ys))


def _first_second_db(f: Path) -> float:
    s = _ff(["-t", "1", "-i", f, "-vn", "-af", "astats=measure_overall=RMS_level:measure_perchannel=none",
             "-f", "null", "-"])
    m = re.findall(r"RMS level dB:\s*(-?[\d.]+|-inf)", s)
    return float(m[-1]) if m and m[-1] != "-inf" else -120.0


def first_frames_sheet(parts: list[dict], outdir: Path) -> Path:
    """output/vertical/first_frames.png: frame 0 of every part, labelled."""
    from .covers import contact_sheet
    tmp = Path(tempfile.mkdtemp(prefix="ff_", dir=outdir))
    try:
        paths, labels = [], []
        for p in parts:
            png = tmp / f"p{p['n']}.png"
            _ff(["-i", outdir / p["file"], "-frames:v", "1", "-an", png])
            paths.append(png)
            labels.append(f"Part {p['n']} · {fmt_ts(p['dur'])} · {p['wpm']:.0f} wpm")
        return contact_sheet(paths, labels, outdir / "first_frames.png")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def pose_sheets(ep: Episode, outdir: Path) -> list[Path]:
    """references/12: review_poses.png (one row per multi-pose beat, base first) and, when
    episodes/epXX/flow_plan.yaml exists, review_flow_accounts.png (images grouped per Flow account with the
    story's style kit refs on the left of each group). Visual drift check before rendering."""
    import yaml
    from . import fonts
    fnt = fonts.font("sans_bold", 20)
    out, TH = [], 220

    def thumb(path, w=TH):
        im = Image.open(path).convert("RGB")
        return im.resize((w, max(1, round(im.height * w / im.width))))

    def sheet(rows, name):
        rows = [(lab, ims) for lab, ims in rows if ims]
        if not rows:
            return None
        pad, lw = 8, 150
        rh = max(i.height for _, ims in rows for i in ims) + pad
        W = lw + pad + max(len(ims) for _, ims in rows) * (TH + pad)
        img = Image.new("RGB", (W, len(rows) * rh + pad), (35, 35, 35))
        d = ImageDraw.Draw(img)
        for r, (lab, ims) in enumerate(rows):
            y = pad + r * rh
            d.text((pad, y + 4), lab, font=fnt, fill=(255, 210, 60))
            for c, im in enumerate(ims):
                img.paste(im, (lw + pad + c * (TH + pad), y))
        p = outdir / name
        img.save(p)
        return p

    rows = []
    for b in ep.beats:
        if b.visual == "image" and b.poses:
            rows.append((b.key, [thumb(x) for x in ep.pose_images(b) if x]))
    p = sheet(rows, "review_poses.png")
    if p:
        out.append(p)
    plan = ep.dir / "flow_plan.yaml"
    if plan.exists():
        cfg = yaml.safe_load(plan.read_text(encoding="utf-8")) or {}
        refs_dir = ep.dir.parent.parent / "style_kit" / "refs"
        refs = sorted(x for x in refs_dir.glob("*") if x.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")) \
            if refs_dir.is_dir() else []
        ref_th = [thumb(x, 120) for x in refs[:3]]
        rows = []
        for acc, keys in (cfg.get("accounts") or {}).items():
            ims = []
            for k in keys or []:
                b = ep.resolve_ref(k)
                for x in (ep.pose_images(b) if b else [ep.find_image(str(k))]):
                    if x:
                        ims.append(thumb(x))
            rows.append((str(acc), ref_th + ims))
        p = sheet(rows, "review_flow_accounts.png")
        if p:
            out.append(p)
    return out


def review_parts(ep: Episode, m: dict, reviewer: str = "pipeline",
                 manifest: Path | None = None) -> Path:
    outdir = Path(m["outdir"])
    step(f"Review part vertikal ({len(m['parts'])} part)")
    qc = _QC(reviewer)
    T = LAYER_TECHNICAL
    rows = []
    for p in m["parts"]:
        f = outdir / p["file"]
        if not f.is_file():
            qc.add(T, f"Part {p['n']}", "critical", f"Part {p['n']}: file {p['file']} tidak ada")
            continue
        ts = f"Part {p['n']} ({p.get('first_beat', '')})"
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(f)], stdout=subprocess.PIPE, text=True).stdout.strip() or 0)
        L = loudness(f)
        lum = _first_lumas(f)
        dark = [(t, y) for t, y in lum if y < LUMA_MIN]
        cards = [x for x in p.get("first3", []) if x["kind"] in ("text", "black", "channel")]
        db1 = _first_second_db(f)
        wpm = p["words"] / (dur / 60) if dur else 0
        iss = []
        if dur > PART_MAX_S + 0.05:
            qc.add(T, ts, "critical", f"Part {p['n']}: durasi {fmt_ts(dur)} > 2:55 (batas YouTube Shorts)")
            iss.append(f"durasi {fmt_ts(dur)} > 2:55")
        if dark:
            qc.add(LAYER_CREATIVE, ts, "major",
                   f"Part {p['n']}: 3 detik pertama gelap (luma {min(y for _, y in dark):.0f} < {LUMA_MIN:.0f} "
                   f"di {', '.join(f'{t:.2f}s' for t, _ in dark[:4])})")
            iss.append(f"3 detik pertama gelap (luma {min(y for _, y in dark):.0f} < {LUMA_MIN:.0f})")
        if cards:
            qc.add(LAYER_CREATIVE, ts, "major",
                   f"Part {p['n']}: 3 detik pertama berisi "
                   + ", ".join(f"{x['kind']} ({x['key']})" for x in cards))
            iss.append("3 detik pertama berisi " + ", ".join(f"{x['kind']} ({x['key']})" for x in cards))
        if db1 < SILENCE_DB:
            qc.add(LAYER_CREATIVE, ts, "major", f"Part {p['n']}: detik pertama hening ({db1:.0f} dB)")
            iss.append(f"detik pertama hening ({db1:.0f} dB)")
        if not (WPM_LOW <= wpm <= WPM_HIGH):
            qc.add(T, ts, "major", f"Part {p['n']}: tempo {wpm:.0f} wpm (batas {WPM_LOW}–{WPM_HIGH})")
            iss.append(f"tempo {wpm:.0f} wpm (batas {WPM_LOW}–{WPM_HIGH})")
        if abs(L["I"] - LUFS_TARGET) > LUFS_TOL:
            qc.add(T, ts, "critical", f"Part {p['n']}: loudness {L['I']:.1f} LUFS")
            iss.append(f"loudness {L['I']:.1f} LUFS")
        if L["TP"] is None or L["TP"] > TP_MAX:
            qc.add(T, ts, "critical", f"Part {p['n']}: true peak {L['TP']} dBTP")
            iss.append(f"true peak {L['TP']} dBTP")
        size = f.stat().st_size / 1e6
        if size > 40:
            qc.add(T, ts, "minor", f"Part {p['n']}: {size:.0f} MB (target 20–40 MB)")
        cover = f.with_name(f.stem + "_cover.jpg").exists()
        rows.append({**p, "dur": dur, "wpm": wpm, "I": L["I"], "TP": L["TP"], "db1": db1, "size": size,
                     "luma_min": min((y for _, y in lum), default=0), "issues": iss, "cover": cover})
        if not iss:
            qc.ok(f"Part {p['n']}: {fmt_ts(dur)}, {wpm:.0f} wpm, 3 dtk pertama terang (luma ≥ "
                  f"{min((y for _, y in lum), default=0):.0f}), detik 1 {db1:.0f} dB")
    sheet = first_frames_sheet([r for r in rows], outdir) if rows else None
    sheets = []
    for r in rows:
        f = outdir / r["file"]
        sheets += contact_sheets({"output": str(f), "srt": str(f.with_suffix(".srt")), "burned_subs": True,
                                  "vertical": True, "segments": []}, ep, prefix=f"review_sheet_part{r['n']}")
    crop_sheets = crop_maps({"output": str(outdir / "x.mp4"), "crops": [c for r in rows for c in r.get("crops", [])]})
    crop_sheets += pose_sheets(ep, outdir)
    TB = thumbs_check(ep)
    if TB:
        for iss in TB:
            qc.add(T, "00:00 (seluruh file)", "major", f"Thumbnail: {iss}")
    else:
        qc.ok("Thumbnail 16x9 + 9x16: ada")
    qc.findings[LAYER_CREATIVE] += continuity_findings(ep, m, reviewer)
    vf, vnote = visual_findings(ep, outdir, f"{m['base']}_parts", reviewer)
    qc.findings[LAYER_CREATIVE] += vf
    if not vf:
        qc.ok(vnote)
    market = market_qc(ep)
    decisions = load_decisions(ep)
    for layer, fs in qc.findings.items():
        for f in fs:
            if f["id"] in decisions and not f.get("decision"):
                f["decision"] = decisions[f["id"]].get("decision", "")
                f["decided_by"] = decisions[f["id"]].get("by", "")
    statuses = qc.statuses(decisions, market)
    blocked, greasons = gate_status(statuses)
    if manifest is None:
        manifest = _latest_manifest(ep)  # best effort; tanpa manifest, binding tak lengkap
    binding = parts_binding(outdir, m.get("parts") or [], manifest)

    rep = [f"# Review — part vertikal {m['base']}", "",
           f"{dt.datetime.now():%Y-%m-%d %H:%M} · {len(rows)} part · first frames: first_frames.png", "",
           "| Part | Durasi | Kata | WPM | Ukuran | LUFS / TP | Luma min 0–3 s | Detik 1 | Cover | Status |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        rep.append(f"| {r['n']} | {fmt_ts(r['dur'])} | {r['words']} | {r['wpm']:.0f} | {r['size']:.0f} MB | "
                   f"{r['I']:.1f} / {r['TP']:.1f} | {r['luma_min']:.0f} | {r['db1']:.0f} dB | "
                   f"{'✓' if r['cover'] else '✗'} | {'**' + '; '.join(r['issues']) + '**' if r['issues'] else 'OK'} |")
    rep += ["", "## Baris pertama / terakhir", ""]
    for r in rows:
        rep += [f"- **Part {r['n']}** ({r['first_beat']}–{r['last_beat']})",
                f"  - hook: {r['first_line']}", f"  - cliffhanger: {r['last_line']}"]
        if r.get("stand_ins"):
            rep.append("  - 3 detik pertama: " + ", ".join(f"{k} diganti gambar {v}" for k, v in r["stand_ins"].items()))
    rep += ["", "## Contact sheet", ""] + [f"- {x.name}" for x in sheets + crop_sheets]
    notes = outdir / f"review_visual_{m['base']}_parts.md"
    rep += ["", "### Cek visual", ""]
    rep += (notes.read_text(encoding="utf-8").strip().splitlines() if notes.exists()
            else [f"- (belum dicek — tulis temuan di {notes.name})"])
    rep += [""]
    rep += ["## QC — Technical", "", f"Status: **{statuses[LAYER_TECHNICAL]}**", ""]
    rep += _finding_lines(qc.findings[LAYER_TECHNICAL]) or ["- tidak ada temuan"]
    rep += ["", "## QC — Creative", "", f"Status: **{statuses[LAYER_CREATIVE]}**", ""]
    rep += _finding_lines(qc.findings[LAYER_CREATIVE]) or ["- tidak ada temuan"]
    rep += ["", "## QC — Market", "", f"Status: **{statuses[LAYER_MARKET]}**", "",
            f"- {market[1]}"]
    rep += ["", "## Gate publish", "",
            f"**{'DIBLOKIR — jangan publish' if blocked else 'LOLOS — boleh publish'}**"]
    rep += [f"- {x}" for x in greasons] or ["- Technical PASS, Creative PASS"]
    rep += ["", "## QC binding (audit AC 1)", "",
            f"- output: `{binding['output']}`",
            f"- sha256 gabungan part: `{binding['output_sha256']}`",
            "- QC PASS hanya berlaku untuk hash di atas; satu part berubah membatalkan QC — "
            "QC harus diulang."]
    rep += ["", "## Hasil (lolos)", ""] + ([f"- {x}" for x in qc.passes] or ["- tidak ada"])
    path = outdir / "review_report.md"
    path.write_text("\n".join(rep) + "\n", encoding="utf-8")
    qj = outdir / "review_report.json"
    qj.write_text(json.dumps({
        "episode": f"{ep.slug} {ep.ep}", "output": str(outdir),
        "reviewed_at": dt.datetime.now().isoformat(timespec="seconds"),
        "reviewer": reviewer, "binding": binding,
        "layers": {layer: {"status": statuses[layer], "ran": True,
                           "findings": qc.findings[layer]}
                   for layer in (LAYER_TECHNICAL, LAYER_CREATIVE)}
                  | {LAYER_MARKET: {"status": statuses[LAYER_MARKET], "ran": True,
                                   "findings": [], "note": market[1]}},
        "gate": {"blocked": blocked, "reasons": greasons},
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok(f"Review: {_rel(path)} · {sheet.name if sheet else '-'} · "
       f"Technical {statuses[LAYER_TECHNICAL]}, Creative {statuses[LAYER_CREATIVE]}, "
       f"Market {statuses[LAYER_MARKET]} · gate {'DIBLOKIR' if blocked else 'LOLOS'}")
    return path


def review(ep: Episode, manifest: Path | None = None, reviewer: str = "pipeline") -> Path:
    if manifest is None:
        cands = sorted(ep.cache.glob("render*.json"), key=lambda p: p.stat().st_mtime)
        if not cands:
            raise PipelineError(f"Belum ada render untuk direview. Jalankan dulu: build {ep.slug} {ep.ep}")
        manifest = cands[-1]
    m = json.loads(manifest.read_text(encoding="utf-8"))
    if m.get("kind") == "vertical_parts":
        return review_parts(ep, m, reviewer=reviewer, manifest=manifest)
    out = Path(m["output"])
    if not out.exists():
        raise PipelineError(f"Video tidak ada: {out}")
    step(f"Review {out.name}")
    qc = _QC(reviewer)
    T = LAYER_TECHNICAL
    ALL = "00:00 (seluruh file)"

    def _at(t: float) -> str:
        segs = _seg_at(m, t)
        return f"{fmt_ts(t)} ({segs[0]['key']})" if segs else fmt_ts(t)

    L = loudness(out)
    l_ok = abs(L["I"] - LUFS_TARGET) <= LUFS_TOL
    tp_ok = L["TP"] is not None and L["TP"] <= TP_MAX
    if l_ok:
        qc.ok(f"Loudness {L['I']:.1f} LUFS (target {LUFS_TARGET:.0f} ±{LUFS_TOL:.0f})")
    else:
        qc.add(T, ALL, "critical", f"Loudness {L['I']:.1f} LUFS (target {LUFS_TARGET:.0f} ±{LUFS_TOL:.0f})")
    if tp_ok:
        qc.ok(f"True peak {L['TP']:.1f} dBTP (maks {TP_MAX:.1f})")
    else:
        qc.add(T, ALL, "critical", f"True peak {L['TP']} dBTP (maks {TP_MAX:.1f})")

    B = bed_gap(m)
    if B:
        b_ok = BED_MIN_GAP <= B["gap"] <= BED_MAX_GAP
        if b_ok:
            qc.ok(f"Bed di jeda {B['gap']:.1f} dB di bawah suara (batas {BED_MIN_GAP:.0f}–{BED_MAX_GAP:.0f})")
        else:
            qc.add(T, ALL, "major", f"Bed di jeda {B['gap']:.1f} dB di bawah suara "
                                    f"(batas {BED_MIN_GAP:.0f}–{BED_MAX_GAP:.0f})")

    W_ = wpm_by_part(ep, m)
    for w in W_:
        ok_ = WPM_LOW <= w["wpm"] <= WPM_HIGH
        if ok_:
            qc.ok(f"Tempo part {w['n']}: {w['wpm']:.0f} wpm ({w['words']} kata / "
                  f"{fmt_ts(w['dur'])}; batas {WPM_LOW}–{WPM_HIGH})")
        else:
            qc.add(T, f"{fmt_ts(w['a'])} (Part {w['n']})", "major",
                   f"Tempo part {w['n']}: {w['wpm']:.0f} wpm ({w['words']} kata / "
                   f"{fmt_ts(w['dur'])}; batas {WPM_LOW}–{WPM_HIGH})")
        if w["dur"] > PART_MAX_S + 0.05:
            qc.add(T, f"{fmt_ts(w['a'])} (Part {w['n']})", "critical",
                   f"Part {w['n']} {fmt_ts(w['dur'])} > 2:55 (batas YouTube Shorts)")

    LS = long_shots(m)
    if LS:
        for s in LS:
            qc.add(LAYER_CREATIVE, fmt_ts(s["start"]), "minor",
                   f"shot gambar > {SHOT_WARN:.0f} s: {s['src']} · {s['slot']:.1f} s"
                   + (f" (dibagi {s['n']} shot/crop)" if s["n"] > 1 else "")
                   + " (coverage/pacing — audit AC 4: validasi shot coverage tetap wajib)")
    else:
        qc.ok(f"Tidak ada shot gambar > {SHOT_WARN:.0f} s")

    S = silences(m, out)
    bad_sil = [x for x in S if not x["why"]]
    if bad_sil:
        for x in bad_sil:
            qc.add(T, _at(x["a"]), "critical",
                   f"Hening tak disengaja {fmt_ts(x['a'])}–{fmt_ts(x['b'])} ({x['b'] - x['a']:.1f} s)")
    else:
        qc.ok(f"Hening > {SILENCE_MIN:.0f} s tak disengaja: 0")

    V = video_gaps(m, out)
    bad_black = [x for x in V["black"] if not x["why"]]
    bad_freeze = [x for x in V["freeze"] if not x["why"]]
    if bad_black:
        for x in bad_black:
            qc.add(T, _at(x["a"]), "critical",
                   f"Layar hitam tak disengaja {fmt_ts(x['a'])}–{fmt_ts(x['b'])} ({x['b'] - x['a']:.1f} s)")
    else:
        qc.ok("Layar hitam tak disengaja: 0")
    if bad_freeze:
        for x in bad_freeze:
            qc.add(T, _at(x["a"]), "critical",
                   f"Gambar beku tak disengaja {fmt_ts(x['a'])}–{fmt_ts(x['b'])} ({x['b'] - x['a']:.1f} s)")
    else:
        qc.ok("Gambar beku tak disengaja: 0")

    T_ = subtitles(m)
    if T_["issues"]:
        for iss in T_["issues"]:
            cm = re.search(r"cue (\d+)", iss)
            ts = fmt_ts(T_["times"][int(cm.group(1)) - 1]) if cm and int(cm.group(1)) <= len(T_["times"]) else ALL
            qc.add(T, ts, _subtitle_severity(iss), f"Subtitle: {iss}")
    else:
        qc.ok(f"Subtitle: {T_['cues']} cue, 0 masalah")

    N = narration(m, ep)
    if N["issues"]:
        for iss in N["issues"]:
            qc.add(T, ALL, "critical", f"Narasi vs naskah (Whisper): {iss}")
    else:
        qc.ok(f"Narasi vs naskah (Whisper): {N['timed']}/{N['total']} beat Whisper-timed ({N['pct']:.0f}%)")
    if N["fallback"]:
        # Audit AC 3: fallback proporsional wajib diverifikasi sebelum publish, bukan hanya di-flag.
        first = _seg_start(m, N["fallback"][0])
        qc.add(T, fmt_ts(first) if first is not None else ALL, "major",
               f"Subtitle fallback proporsional (belum terverifikasi RMS): {', '.join(N['fallback'])}")
    vertical = bool(m.get("vertical"))
    C = chapters(ep, m) if not vertical else {"file": None, "stamps": [], "issues": []}
    if not vertical:
        if C["issues"]:
            for iss in C["issues"]:
                qc.add(T, ALL, "major", f"Chapter YouTube: {iss}")
        else:
            qc.ok(f"Chapter YouTube: {len(C['stamps'])} timestamp")
    parts = m.get("parts") or []
    PC = parts_check(m) if vertical and parts else []
    if PC:
        part_a = {p["n"]: p.get("a", 0.0) for p in parts}
        bad = [r for r in PC if r["issues"]]
        if bad:
            for r in bad:
                for iss in r["issues"]:
                    qc.add(T, f"{fmt_ts(part_a.get(r['n'], 0.0))} (Part {r['n']})", "critical",
                           f"Part IG/FB {r['n']} ({r['file']}): {iss}")
        else:
            qc.ok(f"Part IG/FB: {len(PC)}/{len(PC)} lolos cek "
                  "(durasi ≤ 3 menit, loudness, true peak, hening, layar hitam)")
    TB = thumbs_check(ep)
    if TB:
        for iss in TB:
            qc.add(T, ALL, "major", f"Thumbnail: {iss}")
    else:
        qc.ok("Thumbnail 16x9 (1280x720, < 2 MB) + 9x16 (1080x1920): ada")

    TH = threads_check(ep)
    if TH is not None:
        if TH["issues"]:
            for iss in TH["issues"]:
                qc.add(T, ALL, "major", f"Threads: {iss}")
        else:
            qc.ok(f"Threads: {TH['n']} thread, 0 masalah")

    # Creative: kontinuitas (P0-4) + cek visual manusia + long shots (di atas).
    qc.findings[LAYER_CREATIVE] += continuity_findings(ep, m, reviewer)
    # P1-3 (C05): dialog tanpa coverage tercatat. Small and clearly marked; the
    # audit wave reworks review.py gating later, this only adds findings.
    qc.findings[LAYER_CREATIVE] += dialogue_findings(ep, m, reviewer)
    vf, vnote = visual_findings(ep, out.parent, out.stem, reviewer)
    qc.findings[LAYER_CREATIVE] += vf
    if not vf:
        qc.ok(vnote)
    market = market_qc(ep)
    decisions = load_decisions(ep)
    for layer, fs in qc.findings.items():
        for f in fs:
            if f["id"] in decisions and not f.get("decision"):
                f["decision"] = decisions[f["id"]].get("decision", "")
                f["decided_by"] = decisions[f["id"]].get("by", "")
    statuses = qc.statuses(decisions, market)
    blocked, greasons = gate_status(statuses)
    binding = qc_binding(out, Path(m["srt"]) if m.get("srt") else None, manifest)

    info("Membuat contact sheet (1 frame / 4 s, subtitle ikut dibakar)")
    sheets = contact_sheets(m, ep)
    crop_sheets = crop_maps(m) if vertical else []
    crop_sheets += pose_sheets(ep, out.parent)

    r = [f"# Review — {out.name}", "",
         f"{dt.datetime.now():%Y-%m-%d %H:%M} · durasi {fmt_ts(m['total'])} · "
         f"{len(m['segments'])} segmen · {len(m['shots'])} shot", ""]
    r += ["## Loudness", "",
          f"- Integrated: **{L['I']:.1f} LUFS** (target {LUFS_TARGET:.0f} ±{LUFS_TOL:.0f}) — {'OK' if l_ok else 'PERLU DIPERBAIKI'}",
          f"- True peak: **{L['TP']:.1f} dBTP** (≤ {TP_MAX:.1f}) — {'OK' if tp_ok else 'PERLU DIPERBAIKI'}",
          f"- LRA: {L['LRA']:.1f} LU", ""]
    r += ["## Bed (musik + ambience)", ""]
    if B:
        r += [f"- Suara saat bicara: {B['voice']:.1f} LUFS (momentary, rata-rata energi)",
              f"- Musik+ambience di jeda: {B['bed']:.1f} LUFS ({B['pause_s']:.0f} s jeda diukur)",
              *([f"- Musik+ambience saat bicara (sesudah ducking, sebelum batas 6 dB): "
                 f"{B['under']:.1f} LUFS = {B['under'] - B['voice']:+.1f} dB dari suara"] if B.get("under") else []),
              f"- Jarak: **{B['gap']:.1f} dB** di bawah suara (batas {BED_MIN_GAP:.0f}–{BED_MAX_GAP:.0f} dB) — "
              f"{'OK' if BED_MIN_GAP <= B['gap'] <= BED_MAX_GAP else ('terlalu pelan' if B['gap'] > BED_MAX_GAP else 'terlalu keras')}", ""]
    else:
        r += ["- Tidak bisa diukur (stem musik/ambience tidak ada — render tanpa sound.yaml?)", ""]
    r += [f"## Shot gambar > {SHOT_WARN:.0f} s (peringatan, tidak diubah otomatis)", ""]
    r += [f"- {fmt_ts(s['start'])} · {s['src']} · {s['slot']:.1f} s"
          + (f" (dibagi {s['n']} shot/crop)" if s["n"] > 1 else "") for s in LS] or ["- tidak ada"]
    r += ["", f"## Hening > {SILENCE_MIN:.0f} s (di bawah {SILENCE_DB:.0f} dB)", ""]
    r += [f"- {fmt_ts(x['a'])}–{fmt_ts(x['b'])} ({x['b'] - x['a']:.1f} s): "
          + (f"disengaja — {x['why']}" if x["why"] else "**TIDAK DISENGAJA**") for x in S] or ["- tidak ada"]
    r += ["", "## Layar hitam / gambar beku", ""]
    rows = [("hitam", x) for x in V["black"]] + [("beku", x) for x in V["freeze"]]
    r += [f"- {k} {fmt_ts(x['a'])}–{fmt_ts(x['b'])} ({x['b'] - x['a']:.1f} s): "
          + (f"disengaja — {x['why']}" if x["why"] else "**TIDAK DISENGAJA**") for k, x in rows] or ["- tidak ada"]
    r += ["", "## Subtitle", "", f"- {T_['cues']} cue di {Path(m['srt']).name}"]
    r += [f"- {i}" for i in T_["issues"]] or ["- tidak ada tumpang tindih / cue terlalu cepat; tagline tidak ada di subtitle"]
    r += ["", "## Narasi vs naskah (Whisper)", "",
          f"- {N['timed']}/{N['total']} beat Whisper-timed ({N['pct']:.0f}%, batas >=95%)"]
    if N["fallback"]:
        r += [f"- fallback proporsional (terdaftar, bukan disembunyikan): {', '.join(N['fallback'])}"]
    r += [f"- {i}" for i in N["issues"]] or ["- tidak ada masalah"]
    if not vertical:
        r += ["", "## Chapter YouTube", "", f"- dari {C['file']}:" if C["file"] else "- (tidak ada deskripsi)"]
        r += [f"  - {a} {b}" for a, b in C["stamps"]] + [f"- {i}" for i in C["issues"]]
    if parts:
        r += ["", "## Part Instagram/Facebook", ""]
        pc = {x["n"]: x for x in PC}
        for p in parts:
            c = pc.get(p["n"], {})
            r.append(f"- Part {p['n']}: **{fmt_ts(c.get('dur', p['dur']))}** ({fmt_ts(p['a'])}–{fmt_ts(p['b'])} dari "
                     f"video penuh) · " + (f"potong setelah {p['after']} ({p['why']})" if not p["last"] else "diakhiri outro")
                     + (f" · {c['I']:.1f} LUFS / {c['TP']:.1f} dBTP" if c.get("I") is not None else "")
                     + (" · cover ✓" if c.get("cover") else " · cover ✗")
                     + (" · **" + "; ".join(c["issues"]) + "**" if c.get("issues") else " · OK"))
    r += ["", "## Thumbnail", ""]
    from . import thumbs as _t
    for rr in _t.SIZES:
        tp = _t.path(ep, rr)
        if tp.exists():
            with Image.open(tp) as im:
                r.append(f"- thumbnail/{tp.name}: {im.size[0]}x{im.size[1]}, {tp.stat().st_size / 1e6:.2f} MB")
        else:
            r.append(f"- thumbnail/thumbnail_{rr}.jpg: **tidak ada**")
    if TH is not None:
        r += ["", "## Threads", ""]
        r += [f"- {t['bab']}: {len(t['posts'])} post, terpanjang {max(t['posts'])} karakter, {len(t['images'])} gambar"
              for t in TH["threads"]]
        r += [f"- **{i}**" for i in TH["issues"]]
    r += ["", "## Contact sheet (1 frame / 4 s, subtitle seperti tampil di video)", ""]
    r += [f"- {p.name}" for p in sheets]
    if crop_sheets:
        r += ["", "## Peta crop 9:16 (kuning = posisi awal, biru = akhir pan)", ""]
        r += [f"- {p.name}" for p in crop_sheets]
    # visual findings are written by a person/agent into review_visual.md next to the video and kept
    notes = out.parent / f"review_visual_{out.stem}.md"
    r += ["", "### Cek visual", ""]
    r += (notes.read_text(encoding="utf-8").strip().splitlines() if notes.exists()
          else [f"- (belum dicek — tulis temuan di {notes.name})"])
    r += [""]
    # Three-Layer QC (P0-5): status independen per layer + gate publish + binding output.
    r += ["## QC — Technical", "", f"Status: **{statuses[LAYER_TECHNICAL]}**", ""]
    r += _finding_lines(qc.findings[LAYER_TECHNICAL]) or ["- tidak ada temuan"]
    r += ["", "## QC — Creative", "", f"Status: **{statuses[LAYER_CREATIVE]}**", ""]
    r += _finding_lines(qc.findings[LAYER_CREATIVE]) or ["- tidak ada temuan"]
    r += ["", "## QC — Market", "", f"Status: **{statuses[LAYER_MARKET]}**", "",
          f"- {market[1]}"]
    r += ["", "## Gate publish", "",
          f"**{'DIBLOKIR — jangan publish' if blocked else 'LOLOS — boleh publish'}**"]
    r += [f"- {x}" for x in greasons] or ["- Technical PASS, Creative PASS"]
    r += ["", "## QC binding (audit AC 1)", "",
          f"- output: `{binding['output']}`",
          f"- sha256 output: `{binding['output_sha256']}`",
          f"- ukuran output: {binding['output_size']} byte" if binding["output_size"] is not None else "- ukuran output: (tidak ada)",
          f"- sha256 SRT: `{binding['srt_sha256']}`" if binding["srt_sha256"] else "- SRT: (tidak ada)",
          "- QC PASS hanya berlaku untuk hash di atas; perubahan media/audio/subtitle/visual "
          "membatalkan QC terkait — QC harus diulang pada output baru."]
    r += ["", "## Hasil (lolos)", ""] + ([f"- {x}" for x in qc.passes] or ["- tidak ada"])
    path = out.parent / "review_report.md"
    path.write_text("\n".join(r) + "\n", encoding="utf-8")
    qj = out.parent / "review_report.json"
    qj.write_text(json.dumps({
        "episode": f"{ep.slug} {ep.ep}", "output": str(out),
        "reviewed_at": dt.datetime.now().isoformat(timespec="seconds"),
        "reviewer": reviewer, "binding": binding,
        "layers": {layer: {"status": statuses[layer], "ran": True,
                           "findings": qc.findings[layer]}
                   for layer in (LAYER_TECHNICAL, LAYER_CREATIVE)}
                  | {LAYER_MARKET: {"status": statuses[LAYER_MARKET], "ran": True,
                                   "findings": [], "note": market[1]}},
        "gate": {"blocked": blocked, "reasons": greasons},
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok(f"Review: {_rel(path)} · {len(sheets)} contact sheet · "
       f"Technical {statuses[LAYER_TECHNICAL]}, Creative {statuses[LAYER_CREATIVE]}, "
       f"Market {statuses[LAYER_MARKET]} · gate {'DIBLOKIR' if blocked else 'LOLOS'}")
    return path


def cmd_review(ep: Episode, args) -> None:
    path = review(ep, reviewer=getattr(args, "reviewer", None) or "pipeline")
    res = qc_gate(ep)
    info(f"Gate publish: Technical {res['layers'].get(LAYER_TECHNICAL)} · "
         f"Creative {res['layers'].get(LAYER_CREATIVE)} · Market {res['layers'].get(LAYER_MARKET)} · "
         f"{'DIBLOKIR' if res['blocked'] else 'LOLOS'}")
    if res["blocked"]:
        for r in res["reasons"]:
            warn(f"gate: {r}")
    _ = path


def cmd_gate(ep: Episode, args) -> None:
    """`horror.py qc-gate <story> <ep>`: gate publish dari review_report.json terbaru.
    Exit non-zero (PipelineError) bila publish diblokir."""
    res = qc_gate(ep)
    info(f"QC {res['report']} · output {res['output']}")
    info(f"Technical {res['layers'].get(LAYER_TECHNICAL)} · Creative {res['layers'].get(LAYER_CREATIVE)} · "
         f"Market {res['layers'].get(LAYER_MARKET)} · binding {'OK' if res['binding_ok'] else 'TIDAK COCOK'}")
    if res["blocked"]:
        raise PipelineError("Publish DIBLOKIR:\n" + "\n".join(f"- {r}" for r in res["reasons"]))
    ok("Gate publish LOLOS — boleh publish")


def cmd_decide(ep: Episode, args) -> None:
    """`horror.py qc-decide <story> <ep> <finding_id> --decision ... [--by Sabil]`:
    catat keputusan Sabil atas satu finding. Keputusan membuka blokir Creative (major
    dan critical), TIDAK PERNAH membuka blokir Technical, major maupun critical
    Technical hanya hilang bila diperbaiki (release audit ae989d2 temuan 2). Keputusan
    atas temuan Technical tetap dicatat (sebagai catatan Sabil) tapi gate mengabaikannya,
    dan command ini memperingatkan itu bila finding-nya ketemu di laporan terbaru."""
    p = record_decision(ep, args.finding, args.decision, getattr(args, "by", None) or "Sabil")
    ok(f"Keputusan tercatat di {p.relative_to(ROOT)} untuk finding {args.finding}")
    try:
        man = _latest_manifest(ep)
        if man is not None:
            m = json.loads(Path(man).read_text(encoding="utf-8"))
            out = Path(m["outdir"]) if m.get("kind") == "vertical_parts" else Path(m["output"])
            qpath = (out / "review_report.json" if m.get("kind") == "vertical_parts"
                     else out.parent / "review_report.json")
            if qpath.exists():
                qc = json.loads(qpath.read_text(encoding="utf-8"))
                for layer in (LAYER_TECHNICAL, LAYER_CREATIVE):
                    for f in (qc.get("layers") or {}).get(layer, {}).get("findings", []):
                        if f.get("id") == args.finding and layer == LAYER_TECHNICAL:
                            warn("finding ini Technical, keputusan TIDAK membuka blokirnya; "
                                 "perbaiki temuan itu dan jalankan review ulang")
                            return
    except (OSError, ValueError, KeyError):
        pass
