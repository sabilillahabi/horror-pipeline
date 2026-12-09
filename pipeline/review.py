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
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont

from .common import (ROOT, WPM_HIGH, WPM_LOW, Episode, PipelineError,
                     duration_policy, episode_duration_policy, fmt_ts, info, ok, step, warn)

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
# Wave 2 (W2-02, 15 §1.3 diperluas lewat decision log IMPROVEMENT_PLAN):
# verdict = penilaian reviewer atas temuan; resolution = status penyelesaian.
VERDICTS = ("", "confirmed", "accepted", "rejected")
RESOLUTIONS = ("open", "fixed", "accepted", "wontfix")
LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET = "technical", "creative", "market"
DECISIONS_FILE = "qc_decisions.json"   # di dir episode; keputusan Sabil per finding
# Wave 2 (W2-02): structured Creative QC records + founder decision/exception.
# Maker dan Independent adalah DUA record terpisah (bukan satu layer gabungan);
# keduanya wajib ada sebelum publish. Founder decision adalah section gate
# tersendiri, terpisah dari verdict QC asli.
CREATIVE_QC_FILES = {"maker": "qc_creative_maker.json",
                     "independent": "qc_creative_independent.json"}
FOUNDER_DECISION_FILE = "founder_decision.json"
FOUNDER_EXCEPTION_FILE = "founder_exception.json"
FOOTAGE_MANIFEST_FILE = "footage_manifest.json"
EXCEPTION_SCOPES = ("duration", "window", "creative")


def make_finding(layer: str, timestamp: str, severity: str, evidence: str,
                 reviewer: str = "pipeline", verdict: str = "",
                 resolution: str = "open") -> dict:
    """Satu temuan QC (schema §1.3): timestamp, severity, evidence, decision, reviewer.
    `id` stabil (sha1 8-hex dari layer|timestamp|evidence) supaya keputusan Sabil yang
    tercatat di qc_decisions.json tetap menunjuk temuan yang sama di review berikutnya.
    Wave 2: `verdict` (penilaian reviewer: confirmed/accepted/rejected) dan
    `resolution` (open/fixed/accepted/wontfix) adalah field tambahan yang wajib ada
    di structured Creative QC records; `decision` tetap keputusan Sabil."""
    if layer not in (LAYER_TECHNICAL, LAYER_CREATIVE, LAYER_MARKET):
        raise ValueError(f"layer QC tidak dikenal: {layer!r}")
    if severity not in SEVERITIES:
        raise ValueError(f"severity QC tidak dikenal: {severity!r}")
    if verdict not in VERDICTS:
        raise ValueError(f"verdict temuan tidak dikenal: {verdict!r}")
    if resolution not in RESOLUTIONS:
        raise ValueError(f"resolution temuan tidak dikenal: {resolution!r}")
    fid = hashlib.sha1(f"{layer}|{timestamp}|{evidence}".encode("utf-8")).hexdigest()[:8]
    return {"id": fid, "layer": layer, "timestamp": timestamp, "severity": severity,
            "evidence": evidence, "decision": "", "decided_by": "", "reviewer": reviewer,
            "verdict": verdict, "resolution": resolution}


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
        # F-W2-04: hanya keputusan founder yang tercatat di decisions map
        # (qc_decisions.json, atau penerimaan exception creative yang sudah
        # digabung pemanggil) yang menutup temuan. `decision` inline di
        # temuan, `verdict`, dan `resolution` TIDAK PERNAH menutup temuan
        # dengan sendirinya (15 §1.3: verdict tidak mengubah status;
        # resolution accepted tanpa penerimaan founder tetap memblokir;
        # resolution fixed butuh verifikasi ulang lewat record baru).
        dec = decisions.get(f["id"])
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


# ------------------------------------------------------------------ Wave 2: structured QC records
# Maker Creative QC dan Independent Creative QC adalah dua record JSON terpisah
# di dir episode (17-production-contract.md §7). Record yang hilang, rusak,
# atau terikat pada output yang sudah berubah TIDAK PERNAH dihitung sebagai
# PASS: file exists bukan visually correct (W2-02). Founder decision dan
# founder exception adalah record terpisah yang juga terikat hash artifact.
def _load_json_record(path: Path, what: str) -> dict:
    """Dict dari file JSON record; ValueError bila hilang/rusak/bukan object.
    Pemanggil mengubah ValueError menjadi blocking finding (fail closed)."""
    if not path.exists():
        raise ValueError(f"{what} tidak ada: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        raise ValueError(f"{what} rusak: {path.name}: {e}")
    if not isinstance(data, dict):
        raise ValueError(f"{what} bukan object JSON: {path.name}")
    return data


def load_creative_qc_record(ep_dir, kind: str) -> dict | None:
    """Structured Creative QC record (`maker` atau `independent`) dari dir episode.
    None bila file tidak ada; ValueError bila rusak. Field wajib: reviewer,
    reviewed_at, output_sha256, verdict (PASS/NEEDS_FIX/PENDING_REVIEW),
    findings (list temuan schema §1.3 + verdict/resolution)."""
    if kind not in CREATIVE_QC_FILES:
        raise ValueError(f"jenis Creative QC tidak dikenal: {kind!r}")
    p = Path(ep_dir) / CREATIVE_QC_FILES[kind]
    if not p.exists():
        return None
    data = _load_json_record(p, f"Creative QC {kind}")
    for k in ("reviewer", "reviewed_at", "output_sha256", "verdict", "findings"):
        if k not in data:
            raise ValueError(f"Creative QC {kind} tidak punya field {k}: {p.name}")
    if data["verdict"] not in ("PASS", "NEEDS_FIX", "PENDING_REVIEW"):
        raise ValueError(f"Creative QC {kind} verdict invalid: {data['verdict']!r}")
    if not isinstance(data["findings"], list):
        raise ValueError(f"Creative QC {kind} findings bukan list: {p.name}")
    for f in data["findings"]:
        if not isinstance(f, dict):
            raise ValueError(f"Creative QC {kind} punya temuan bukan object: {p.name}")
        for k in ("timestamp", "severity", "evidence", "reviewer"):
            if k not in f:
                raise ValueError(f"Creative QC {kind} temuan tidak punya field {k}: {p.name}")
        if f["severity"] not in SEVERITIES:
            raise ValueError(f"Creative QC {kind} severity invalid: {f['severity']!r}")
        if f.get("verdict", "") not in VERDICTS:
            raise ValueError(f"Creative QC {kind} verdict temuan invalid: {f.get('verdict')!r}")
        if f.get("resolution", "open") not in RESOLUTIONS:
            raise ValueError(f"Creative QC {kind} resolution temuan invalid: {f.get('resolution')!r}")
    return data


def creative_qc_findings(ep_dir, output_sha256: str | None,
                         reviewer: str = "pipeline") -> tuple[list[dict], list[str]]:
    """(temuan, catatan) dari kedua Creative QC record. Missing record, record
    rusak, record terikat pada output lain (stale), atau verdict NEEDS_FIX
    menjadi temuan Creative major (memblokir publish). Temuan dari record
    yang valid digabung apa adanya (reviewer asli dipertahankan); status
    layer dihitung dari gabungan itu oleh layer_status()."""
    out, notes = [], []
    for kind in ("maker", "independent"):
        label = "Maker" if kind == "maker" else "Independent"
        try:
            rec = load_creative_qc_record(ep_dir, kind)
        except ValueError as e:
            out.append(make_finding(LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                                    f"Creative QC {label} tidak bisa dipakai: {e}", reviewer))
            continue
        if rec is None:
            out.append(make_finding(
                LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                f"Creative QC {label} belum ada ({CREATIVE_QC_FILES[kind]}) - "
                "QC kreatif tanpa record terstruktur tidak boleh PASS", reviewer))
            continue
        if output_sha256 and rec["output_sha256"] not in (None, "", output_sha256):
            out.append(make_finding(
                LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                f"Creative QC {label} stale: terikat pada output {str(rec['output_sha256'])[:12]} "
                "sementara output saat ini berbeda - QC harus diulang pada output baru", reviewer))
            continue
        for f in rec["findings"]:
            # F-W2-04: record QC adalah BUKTI, bukan otoritas keputusan.
            # `decision`/`decided_by` yang tertulis di record TIDAK disalin:
            # keputusan founder hanya berasal dari qc_decisions.json
            # (dicatat lewat `horror.py qc-decide`) atau founder exception
            # scope creative (finding_ids + terikat hash artifact). Record
            # yang menulis decision sendiri tidak bisa menutup temuan.
            out.append(make_finding(
                LAYER_CREATIVE, f["timestamp"], f["severity"], f["evidence"],
                f.get("reviewer", rec["reviewer"]),
                verdict=f.get("verdict", ""), resolution=f.get("resolution", "open")))
        if rec["verdict"] == "NEEDS_FIX":
            out.append(make_finding(
                LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                f"Creative QC {label} verdict NEEDS_FIX (reviewer {rec['reviewer']}, "
                f"{rec['reviewed_at']}) - perbaiki temuan atau catat keputusan founder", reviewer))
        elif rec["verdict"] == "PENDING_REVIEW":
            out.append(make_finding(
                LAYER_CREATIVE, "00:00 (seluruh file)", "major",
                f"Creative QC {label} verdict PENDING_REVIEW (reviewer {rec['reviewer']})",
                reviewer))
        else:
            notes.append(f"Creative QC {label} PASS (reviewer {rec['reviewer']}, "
                         f"{rec['reviewed_at']}, {len(rec['findings'])} temuan tercatat)")
    return out, notes


def load_founder_exception(ep_dir) -> dict | None:
    """Founder exception record (founder_exception.json) dari dir episode.
    None bila tidak ada; ValueError bila rusak. Field wajib: episode, scope
    (duration/window/creative), reason, known_limitations, approved_by,
    date, applies_to (hash artifact), original_verdict, exception_decision.
    Exception TIDAK PERNAH mengubah original_verdict: keduanya disimpan
    terpisah (W2-05). Field opsional `finding_ids` (scope `creative`) -
    daftar ID temuan yang ditutup exception ini; tanpa itu exception
    creative tidak menutup temuan apa pun (F-W2-04)."""
    p = Path(ep_dir) / FOUNDER_EXCEPTION_FILE
    if not p.exists():
        return None
    data = _load_json_record(p, "founder exception")
    for k in ("episode", "scope", "reason", "known_limitations", "approved_by",
              "date", "applies_to", "original_verdict", "exception_decision"):
        if k not in data:
            raise ValueError(f"founder exception tidak punya field {k}: {p.name}")
    if data["scope"] not in EXCEPTION_SCOPES:
        raise ValueError(f"founder exception scope invalid: {data['scope']!r}")
    if not isinstance(data["known_limitations"], list):
        raise ValueError("founder exception known_limitations harus list")
    return data


def founder_creative_acceptances(ep_dir, artifact_sha: str | None) -> dict:
    """{finding_id: {decision, by}} dari founder exception scope creative
    (F-W2-04): founder menerima temuan tertentu sebagai known limitation.
    Hanya berlaku bila exception terikat pada artifact ini
    (exception_covers, fail closed bila hash hilang/tidak cocok) dan
    finding id tercatat di field opsional `finding_ids` exception. Tanpa
    finding_ids, exception creative tidak menutup temuan apa pun. Ini
    BUKAN pengganti qc_decisions.json; pemanggil menggabung keduanya
    (qc_decisions menang bila bentrok)."""
    try:
        exc = load_founder_exception(ep_dir)
    except ValueError:
        return {}
    if exc is None or exc.get("scope") != "creative":
        return {}
    if not exception_covers(exc, "creative", artifact_sha):
        return {}
    by = exc.get("approved_by") or "Sabil"
    out = {}
    for fid in exc.get("finding_ids") or []:
        if isinstance(fid, str) and fid:
            out[fid] = {"decision": "accepted", "by": by}
    return out


def founder_decisions_for_gate(ep_dir, artifact_sha: str | None) -> dict:
    """Decisions map untuk layer_status(): penerimaan founder dari exception
    scope creative + qc_decisions.json. qc_decisions.json menang bila ada
    bentrok (keputusan per-finding yang lebih spesifik)."""
    merged = founder_creative_acceptances(ep_dir, artifact_sha)
    merged.update(load_decisions(SimpleNamespace(dir=Path(ep_dir))))
    return merged


def load_founder_decision(ep_dir) -> dict | None:
    """Founder publication decision (founder_decision.json) dari dir episode.
    None bila tidak ada; ValueError bila rusak. Field wajib: decision
    (APPROVED / APPROVED_WITH_ACCEPTED_LIMITATIONS / REJECTED), by, date,
    applies_to (hash artifact), known_limitations (list). Keputusan ini adalah
    section gate tersendiri (W2-02): publish butuh keputusan founder yang
    tercatat, bukan hanya QC PASS."""
    p = Path(ep_dir) / FOUNDER_DECISION_FILE
    if not p.exists():
        return None
    data = _load_json_record(p, "founder decision")
    for k in ("decision", "by", "date", "applies_to", "known_limitations"):
        if k not in data:
            raise ValueError(f"founder decision tidak punya field {k}: {p.name}")
    if data["decision"] not in ("APPROVED", "APPROVED_WITH_ACCEPTED_LIMITATIONS", "REJECTED"):
        raise ValueError(f"founder decision invalid: {data['decision']!r}")
    if not isinstance(data["known_limitations"], list):
        raise ValueError("founder decision known_limitations harus list")
    return data


def exception_covers(exception: dict | None, scope: str, artifact_sha: str | None) -> bool:
    """Apakah exception berlaku untuk scope + artifact ini. Exception yang
    scope-nya tidak cocok, applies_to-nya tidak cocok dengan hash artifact,
    atau tanpa applies_to -> TIDAK berlaku (fail closed). Exception scope
    window TIDAK PERNAH menggantikan pemeriksaan footage (F-W1-04): ia hanya
    berlaku bila revalidasi tercatat (field `revalidation` dengan approved
    range yang sudah diperiksa); tanpa itu exception window tidak berlaku.
    Final hardening F-W2-01: exception yang butuh artifact binding TIDAK
    berlaku bila hash artifact tidak tersedia (None) atau tidak cocok.
    Matching hash = eligible; missing hash = BLOCK; mismatched hash = BLOCK;
    invalid required binding = BLOCK."""
    if not exception or exception.get("scope") != scope:
        return False
    applies = exception.get("applies_to")
    if not applies:
        return False
    if artifact_sha is None or applies != artifact_sha:
        return False
    if scope == "window":
        rev = exception.get("revalidation") or {}
        if not isinstance(rev, dict) or not rev.get("approved_range") or not rev.get("by"):
            return False
    return True


def check_duration(duration_s: float, policy: dict, exception: dict | None = None,
                   artifact_sha: str | None = None) -> tuple[str, str | None]:
    """Validasi durasi terhadap configurable policy (W2-05, 16 §8). Kembali
    (status, catatan): "ok" | "guideline_exceeded" | "guideline_accepted" |
    "platform_exceeded". Guideline boleh dilanggar hanya dengan founder
    exception scope duration yang berlaku untuk artifact ini; platform limit
    TIDAK PERNAH bisa di-exception (final harus dipendekkan + QC ulang).
    `exception` yang rusak scope-nya diperlakukan sebagai tidak ada."""
    plat = policy["platform_limit_s"]
    guide = policy["guideline_s"]
    if duration_s > plat + 0.05:
        return ("platform_exceeded",
                f"durasi {fmt_ts(duration_s)} > platform limit {fmt_ts(plat)} "
                "(founder exception tidak bisa mengubah platform incompatibility menjadi PASS)")
    if duration_s > guide + 0.05:
        if exception_covers(exception, "duration", artifact_sha):
            return ("guideline_accepted",
                    f"durasi {fmt_ts(duration_s)} > guideline {fmt_ts(guide)} - diterima founder "
                    f"(exception tercatat: {exception['reason']}; original verdict tetap tercatat terpisah)")
        return ("guideline_exceeded",
                f"durasi {fmt_ts(duration_s)} > guideline {fmt_ts(guide)} "
                "(butuh founder exception tercatat sebelum publish)")
    return ("ok", None)


# ------------------------------------------------------------------ Wave 2: footage manifest (W2-03/W2-04)
# Satu baris per shot final. Kolom mengikuti template manifest (16 §14):
# beat, source_video, source_image, approved_in, approved_out, asm_in,
# asm_out, op, speed, crop, reuse, justification, narrative_function.
# `op` yang dikenali: clip, trim, speed, punch-in, crop, reverse, reuse,
# cover, black, card, freeze, loop. Window memakai toleransi 0,05 detik
# (kuantisasi frame 30 fps).
MANIFEST_OPS = ("clip", "trim", "speed", "punch-in", "crop", "reverse", "reuse",
                "cover", "black", "card", "freeze", "loop")
WINDOW_EPS = 0.05


def load_footage_manifest(ep_dir) -> list[dict] | None:
    """Baris manifest dari dir episode. None bila file tidak ada; ValueError
    bila rusak/bukan list/baris bukan object."""
    p = Path(ep_dir) / FOOTAGE_MANIFEST_FILE
    if not p.exists():
        return None
    data = _load_json_record(p, "footage manifest")
    rows = data.get("rows")
    if not isinstance(rows, list):
        raise ValueError(f"footage manifest tidak punya rows (list): {p.name}")
    for r in rows:
        if not isinstance(r, dict):
            raise ValueError(f"footage manifest punya baris bukan object: {p.name}")
    return rows


def validate_windows(rows: list[dict], reviewer: str = "pipeline") -> list[dict]:
    """Validasi actual assembly in/out terhadap approved source in/out (W2-03).
    Setiap baris: approved_in/out wajib ada (missing provenance = blocking
    finding critical); window assembly harus berada dalam [approved_in,
    approved_out]; op wajib dikenal; speed harus numerik. Window di luar
    rentang = status awal FAIL (critical); revalidasi dilakukan dengan
    memperbarui approved range di manifest + catatan `revalidation`
    (F-W1-04), bukan dengan exception. Mengembalikan temuan Technical."""
    out = []
    for i, r in enumerate(rows):
        beat = str(r.get("beat") or f"baris {i + 1}")
        ts = f"{beat}"
        ai, ao = r.get("approved_in"), r.get("approved_out")
        si, so = r.get("asm_in"), r.get("asm_out")
        if ai is None or ao is None:
            out.append(make_finding(
                LAYER_TECHNICAL, ts, "critical",
                f"Manifest {beat}: missing provenance - approved source window tidak tercatat "
                "(assembly window tidak bisa divalidasi; blocking finding)", reviewer))
            continue
        if si is None or so is None:
            out.append(make_finding(
                LAYER_TECHNICAL, ts, "critical",
                f"Manifest {beat}: actual assembly in/out tidak tercatat (blocking finding)",
                reviewer))
            continue
        op = str(r.get("op") or "clip")
        if op not in MANIFEST_OPS:
            out.append(make_finding(
                LAYER_TECHNICAL, ts, "major",
                f"Manifest {beat}: editing operation tidak dikenal: {op!r} "
                f"(harus salah satu dari {', '.join(MANIFEST_OPS)})", reviewer))
        if si < float(ai) - WINDOW_EPS or so > float(ao) + WINDOW_EPS:
            out.append(make_finding(
                LAYER_TECHNICAL, ts, "critical",
                f"Manifest {beat}: assembly window {si:.2f}-{so:.2f} di luar approved range "
                f"{ai:.2f}-{ao:.2f} (source {r.get('source_video') or '-'}) - status awal FAIL; "
                "review actual footage window, catat hasil + updated approved range di manifest "
                "sebelum assembly diterima", reviewer))
        speed = r.get("speed", 1.0)
        try:
            speed = float(speed)
        except (TypeError, ValueError):
            out.append(make_finding(LAYER_TECHNICAL, ts, "major",
                                    f"Manifest {beat}: speed tidak valid: {speed!r}", reviewer))
        # speed != 1.0 adalah op yang tercatat, bukan temuan: efeknya pada
        # durasi final sudah tercakup cek durasi total + freeze/replay pada
        # output render. Yang divalidasi di sini adalah window-nya.
    return out


def detect_filler(rows: list[dict], reviewer: str = "pipeline") -> list[dict]:
    """Deteksi objective editing operation filler dari manifest (W2-04).
    Yang dicegah: identical replay, reframed replay, punch-in replay tanpa
    justification, reverse, artificial loop, freeze-frame padding, unmotivated
    cover. Intentional artistic repetition / dramatic hold DENGAN justification
    tercatat bukan temuan (dicatat sebagai intentional). Ini deteksi operasi
    dari manifest, BUKAN semantic similarity (tidak ada sistem AI visual di
    Wave 2); semantic repetition tetap dinilai manual di Maker QC."""
    out = []

    def _just(r):
        return str(r.get("justification") or "").strip()

    def _win(r):
        try:
            return (float(r.get("asm_in", 0.0)), float(r.get("asm_out", 0.0)))
        except (TypeError, ValueError):
            return (0.0, 0.0)

    def _same_win(a, b):
        return abs(a[0] - b[0]) <= WINDOW_EPS and abs(a[1] - b[1]) <= WINDOW_EPS

    def _overlap(a, b):
        return a[0] < b[1] - WINDOW_EPS and b[0] < a[1] - WINDOW_EPS

    for i, r in enumerate(rows):
        beat = str(r.get("beat") or f"baris {i + 1}")
        op = str(r.get("op") or "clip")
        src = str(r.get("source_video") or "")
        if op == "reverse" and not _just(r):
            out.append(make_finding(
                LAYER_TECHNICAL, beat, "major",
                f"Filler: {beat} memakai reverse playback tanpa creative justification tercatat",
                reviewer))
        if op == "loop" and not _just(r):
            out.append(make_finding(
                LAYER_TECHNICAL, beat, "critical",
                f"Filler: {beat} memakai artificial loop tanpa creative justification tercatat",
                reviewer))
        if op == "freeze" and not _just(r):
            out.append(make_finding(
                LAYER_TECHNICAL, beat, "critical",
                f"Filler: {beat} memakai freeze-frame padding tanpa creative justification tercatat",
                reviewer))
        if op == "cover" and not _just(r):
            out.append(make_finding(
                LAYER_TECHNICAL, beat, "major",
                f"Filler: {beat} memakai cover tanpa creative justification tercatat "
                "(unmotivated cover; cover yang disengaja wajib punya alasan)", reviewer))
        for j in range(i):
            q = rows[j]
            qbeat = str(q.get("beat") or f"baris {j + 1}")
            if str(q.get("source_video") or "") != src or not src:
                continue
            wa, wq = _win(r), _win(q)
            if _same_win(wa, wq) and (r.get("crop") or "wide") == (q.get("crop") or "wide"):
                if not _just(r) and not _just(q):
                    out.append(make_finding(
                        LAYER_TECHNICAL, beat, "critical",
                        f"Filler: {beat} identical replay dari {qbeat} (source + window + crop sama) "
                        "tanpa creative justification tercatat", reviewer))
            elif _same_win(wa, wq) and (r.get("crop") or "wide") != (q.get("crop") or "wide"):
                if not _just(r) and not _just(q):
                    out.append(make_finding(
                        LAYER_TECHNICAL, beat, "critical",
                        f"Filler: {beat} reframed replay dari {qbeat} (window sama, crop berbeda) "
                        "tanpa creative justification tercatat", reviewer))
            elif _overlap(wa, wq) and (r.get("crop") or "wide") != "wide":
                if op in ("punch-in", "crop") and not _just(r):
                    out.append(make_finding(
                        LAYER_TECHNICAL, beat, "major",
                        f"Filler: {beat} punch-in re-show dari {qbeat} (window tumpang tindih, "
                        "crop detail) tanpa creative justification tercatat", reviewer))
    return out


def manifest_findings(ep_dir, reviewer: str = "pipeline") -> list[dict]:
    """Temuan Technical dari footage manifest (W2-03 + W2-04): manifest hilang
    atau rusak = blocking finding; bila ada, jalankan window validation +
    filler detection."""
    try:
        rows = load_footage_manifest(ep_dir)
    except ValueError as e:
        return [make_finding(LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
                             f"Footage manifest tidak bisa dipakai: {e}", reviewer)]
    if rows is None:
        return [make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "major",
            f"Footage manifest belum ada ({FOOTAGE_MANIFEST_FILE}) - manifest wajib sebelum "
            "assembly final (16 §14, kontrak 17); tanpa manifest, window dan reuse tidak "
            "bisa divalidasi", reviewer)]
    return validate_windows(rows, reviewer) + detect_filler(rows, reviewer)


def qc_binding(out: Path, srt: Path | None, manifest: Path | None = None,
               extra: dict | None = None) -> dict:
    """QC terikat pada versi/hash output final (audit AC 1): perubahan media, audio,
    subtitle, atau visual setelah QC membatalkan QC terkait. Release audit ae989d2
    temuan 4: binding juga mencatat manifest render yang dipakai review (path + hash).
    Manifest berubah (atau laporan lama yang tidak mencatatnya) membatalkan QC.
    Wave 2 (§4 release integrity): `extra` mengikat file QC lain ke artifact yang
    sama - {nama: path} (mis. maker/independent QC record, founder decision,
    founder exception, footage manifest). Hash berubah/dihapus setelah QC -> stale."""
    b = {"output": str(out), "output_sha256": file_hash(out),
         "output_size": out.stat().st_size if out.exists() else None,
         "srt": str(srt) if srt else None,
         "srt_sha256": file_hash(srt) if srt is not None and Path(srt).exists() else None}
    if manifest is not None:
        b["manifest"] = str(manifest)
        b["manifest_sha256"] = file_hash(manifest)
    for name, p in (extra or {}).items():
        pp = Path(p)
        b[f"{name}"] = str(pp)
        b[f"{name}_sha256"] = file_hash(pp) if pp.exists() else None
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


def parts_binding(outdir: Path, parts: list[dict], manifest: Path | None = None,
                  extra: dict | None = None) -> dict:
    """Binding QC untuk output multi-file (vertical parts): sha256 gabungan per part + SRT-nya.
    Satu part berubah -> binding tidak cocok -> QC harus diulang. Release audit ae989d2
    temuan 4: manifest render yang dipakai review ikut dicatat (path + hash).
    Wave 2 (§4): `extra` mengikat file QC lain (record Maker/Independent,
    founder decision/exception, footage manifest) ke hash gabungan yang sama."""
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
    for name, p in (extra or {}).items():
        pp = Path(p)
        b[f"{name}"] = str(pp)
        b[f"{name}_sha256"] = file_hash(pp) if pp.exists() else None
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


def _founder_gate(ep: Episode, output_sha256: str | None) -> tuple[bool, dict]:
    """Section gate founder publication decision (W2-02). Kembali
    (blocked, info). Keputusan hilang -> PENDING_REVIEW (memblokir);
    REJECTED -> memblokir; APPROVED / APPROVED_WITH_ACCEPTED_LIMITATIONS
    dengan applies_to yang cocok dengan hash output saat ini -> lolos;
    applies_to tidak cocok -> stale, memblokir. Keputusan founder TIDAK
    mengubah verdict QC asli (yang tetap tercatat di layers)."""
    info_d: dict = {"decision": None, "by": None, "date": None, "status": "PENDING_REVIEW"}
    try:
        dec = load_founder_decision(ep.dir)
    except ValueError as e:
        return True, {**info_d, "reason": f"founder decision rusak: {e}"}
    if dec is None:
        return True, {**info_d, "reason": "keputusan publikasi founder belum tercatat "
                      f"({FOUNDER_DECISION_FILE}) - publish butuh ACC founder yang tercatat"}
    info_d.update({"decision": dec["decision"], "by": dec["by"], "date": dec["date"]})
    if dec["decision"] == "REJECTED":
        return True, {**info_d, "status": "REJECTED",
                      "reason": f"founder menolak publikasi ({dec['by']}, {dec['date']})"}
    applies = dec.get("applies_to")
    if output_sha256 and applies not in (None, "", output_sha256):
        return True, {**info_d, "status": "PENDING_REVIEW",
                      "reason": "founder decision stale: terikat pada artifact lain, "
                      "keputusan harus dicatat ulang pada artifact saat ini"}
    info_d["status"] = "PASS"
    info_d["reason"] = (f"founder {dec['decision']} ({dec['by']}, {dec['date']})"
                        + (f" - known limitations: {', '.join(dec['known_limitations'])}"
                           if dec["known_limitations"] else ""))
    return False, info_d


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
    # Wave 2 (§4 release integrity): file QC lain yang terikat di binding
    # (maker/independent record, founder decision/exception, footage manifest)
    # harus masih ada dan hash-nya cocok; file yang muncul setelah QC tanpa
    # terikat juga membatalkan QC (stale PASS tidak boleh dipakai).
    for key in sorted(b):
        if not key.endswith("_sha256") or key in ("output_sha256", "srt_sha256", "manifest_sha256"):
            continue
        name = key[: -len("_sha256")]
        bound_path = b.get(name)
        if bound_path is None:
            continue
        cur = file_hash(Path(bound_path))
        if cur is None:
            reasons.append(f"file terikat QC tidak ada lagi: {bound_path} ({name}), QC harus diulang")
            binding_ok = False
        elif cur != b[key]:
            reasons.append(f"file terikat QC berubah sejak QC ({name}), QC harus diulang")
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
    # Wave 2 (W2-02): founder publication decision adalah section gate
    # tersendiri. Publish butuh keputusan founder yang tercatat dan terikat
    # pada artifact saat ini; keputusan hilang, ditolak, atau stale memblokir.
    # Original QC verdict TIDAK ditimpa oleh keputusan ini (disimpan terpisah).
    founder_blocked, founder_info = _founder_gate(ep, b.get("output_sha256"))
    # F-W2-04: decisions map = penerimaan exception creative (terikat hash
    # artifact) + qc_decisions.json; inline decision di laporan tidak berlaku.
    decisions = founder_decisions_for_gate(ep.dir, b.get("output_sha256"))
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
    reasons = reasons + greasons
    if founder_blocked:
        reasons.append(f"founder: {founder_info.get('reason')}")
    return {"blocked": blocked or not binding_ok or not report_ok or founder_blocked,
            "missing_qc": False,
            "layers": layers, "founder": founder_info,
            "binding_ok": binding_ok, "reasons": reasons,
            "report": str(qpath), "output": str(out)}


def load_oneshot_plans(work_dir: Path) -> dict[str, list[dict]]:
    """Shot plan satu-shot dari segments/seg_*.plan.json (format driver v3):
    {"v": 3, "shots": [[kind, source, src_in, dur, crop, "", ""], ...],
    "target": float}. Kembali {beat: [{kind, source, src_in, dur, crop}]}.
    File hilang/rusak -> ValueError (fail closed)."""
    segdir = Path(work_dir) / "segments"
    plans: dict[str, list[dict]] = {}
    if not segdir.is_dir():
        raise ValueError(f"folder segments tidak ada: {segdir}")
    for p in sorted(segdir.glob("seg_*.plan.json")):
        # seg_b01.plan.json -> beat "b01" (stem masih menyimpan ".plan").
        beat = p.name[len("seg_"):-len(".plan.json")]
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            raise ValueError(f"plan {p.name} rusak: {e}")
        shots = []
        for sh in data.get("shots") or []:
            if not isinstance(sh, (list, tuple)) or len(sh) < 5:
                raise ValueError(f"plan {p.name} punya shot bukan list 5+ elemen: {sh!r}")
            shots.append({"kind": str(sh[0]), "source": str(sh[1]),
                          "src_in": float(sh[2]), "dur": float(sh[3]),
                          "crop": str(sh[4] or "wide")})
        plans[beat] = shots
    if not plans:
        raise ValueError(f"tidak ada seg_*.plan.json di {segdir}")
    return plans


def seg_plans_hash(work_dir) -> str | None:
    """Aggregate SHA-256 deterministik seluruh seg_*.plan.json (F-W2-02):
    sha256 dari "nama:hash" tiap file, diurutkan nama file, digabung "\\n".
    Perubahan satu byte di satu plan mana pun mengubah aggregate. None bila
    folder segments tidak ada, tidak ada plan, atau ada file yang tidak
    bisa dibaca. Dipakai binding release integrity supaya perubahan plan
    setelah QC tidak bisa lolos pakai approval lama."""
    segdir = Path(work_dir) / "segments"
    if not segdir.is_dir():
        return None
    parts = []
    for p in sorted(segdir.glob("seg_*.plan.json")):
        h = file_hash(p)
        if h is None:
            return None
        parts.append(f"{p.name}:{h}")
    if not parts:
        return None
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def load_oneshot_config(path) -> dict:
    """Muat oneshot-config.yaml (template reusable Wave 2, kontrak 17 §9).
    Validasi field wajib (episode, production_mode == "one-shot",
    paths.work_dir, paths.output_dir, paths.episode_dir); path relatif
    di-resolve terhadap folder config (episode-relative), path absolut
    dipakai apa adanya. ValueError bila hilang/rusak/tidak valid (fail
    closed). Kembali dict dengan path sebagai Path. Driver lama
    (build_jahitan.py) masih hardcode dan belum memakai loader ini;
    loader ini dipakai gate + pengujian jalur reusable (F-W2-03)."""
    import yaml
    p = Path(path)
    if not p.exists():
        raise ValueError(f"oneshot config tidak ada: {p}")
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise ValueError(f"oneshot config rusak: {p.name}: {e}")
    if not isinstance(data, dict):
        raise ValueError(f"oneshot config bukan object YAML: {p.name}")
    for k in ("episode", "production_mode", "paths"):
        if k not in data:
            raise ValueError(f"oneshot config tidak punya field {k}: {p.name}")
    if data["production_mode"] != "one-shot":
        raise ValueError(f"oneshot config production_mode bukan one-shot: {data['production_mode']!r}")
    paths = data["paths"]
    if not isinstance(paths, dict):
        raise ValueError("oneshot config paths bukan object")
    base = p.parent
    out = {"episode": str(data["episode"]), "production_mode": "one-shot",
           "title": str(data.get("title") or ""), "paths": {}}
    for k in ("work_dir", "output_dir", "episode_dir"):
        if k not in paths:
            raise ValueError(f"oneshot config paths tidak punya {k}: {p.name}")
    for k, v in paths.items():
        pv = Path(str(v))
        out["paths"][k] = pv if pv.is_absolute() else (base / pv)
    return out


def validate_oneshot_assembly(work_dir, output_mp4, srt=None,
                             policy_overrides: dict | None = None,
                             record_dir=None, reviewer: str = "pipeline") -> dict:
    """Gate QC untuk assembly one-shot (W2-01, kontrak 17 §7): driver
    memanggil fungsi ini (atau `horror.py oneshot-gate`) sebelum publish.
    Memvalidasi, tanpa me-render ulang: timeline + durasi (policy +
    exception), footage manifest vs seg plan aktual (setiap shot plan harus
    punya baris manifest; setiap baris harus cocok dengan shot plan),
    window enforcement, filler detection, structured Maker + Independent
    Creative QC records, founder decision. Mengembalikan dict gate
    {blocked, reasons, layers, founder, findings, binding} - sama bentuknya
    dengan qc_gate() supaya satu decision matrix berlaku untuk kedua mode."""
    work = Path(work_dir)
    record = Path(record_dir) if record_dir is not None else work
    findings: dict[str, list[dict]] = {LAYER_TECHNICAL: [], LAYER_CREATIVE: []}
    reasons: list[str] = []
    out = Path(output_mp4)
    out_sha = file_hash(out)
    if out_sha is None:
        return {"blocked": True, "missing_qc": True, "layers": {}, "founder": {},
                "findings": findings, "binding_ok": False,
                "reasons": [f"output final tidak ada: {out}"], "report": None,
                "output": str(out)}
    # Timeline + durasi.
    total = None
    try:
        tline = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
        total = float(tline.get("total", 0.0))
    except (OSError, ValueError, TypeError) as e:
        findings[LAYER_TECHNICAL].append(make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
            f"timeline.json tidak bisa dibaca: {e} - durasi dan segmen tidak bisa divalidasi",
            reviewer))
    _exc = None
    try:
        _exc = load_founder_exception(record)
    except ValueError as e:
        findings[LAYER_TECHNICAL].append(make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "major",
            f"Founder exception rusak: {e}", reviewer))
    if total:
        _dst, _dnote = check_duration(total, duration_policy(policy_overrides),
                                      _exc, out_sha)
        if _dst == "platform_exceeded":
            findings[LAYER_TECHNICAL].append(make_finding(
                LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
                f"Durasi total: {_dnote}", reviewer))
        elif _dst == "guideline_exceeded":
            findings[LAYER_TECHNICAL].append(make_finding(
                LAYER_TECHNICAL, "00:00 (seluruh file)", "major",
                f"Durasi total: {_dnote}", reviewer))
    # Seg plans vs manifest.
    try:
        plans = load_oneshot_plans(work)
    except ValueError as e:
        findings[LAYER_TECHNICAL].append(make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
            f"Shot plan tidak bisa dibaca: {e}", reviewer))
        plans = {}
    rows = None
    try:
        rows = load_footage_manifest(record)
    except ValueError as e:
        findings[LAYER_TECHNICAL].append(make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
            f"Footage manifest tidak bisa dipakai: {e}", reviewer))
    if rows is None:
        findings[LAYER_TECHNICAL].append(make_finding(
            LAYER_TECHNICAL, "00:00 (seluruh file)", "major",
            f"Footage manifest belum ada ({FOOTAGE_MANIFEST_FILE}) - manifest wajib "
            "sebelum assembly final (kontrak 17)", reviewer))
    else:
        findings[LAYER_TECHNICAL] += validate_windows(rows, reviewer)
        findings[LAYER_TECHNICAL] += detect_filler(rows, reviewer)
        # Cross-check: setiap shot plan harus punya baris manifest; setiap
        # baris harus cocok dengan satu shot plan (source + window).
        by_beat: dict[str, list[dict]] = {}
        for r in rows:
            by_beat.setdefault(str(r.get("beat") or ""), []).append(r)
        for beat, shots in plans.items():
            for sh in shots:
                if sh["kind"] not in ("clip",):
                    continue
                matched = False
                for r in by_beat.get(beat, []):
                    if str(r.get("source_video") or "") != sh["source"]:
                        continue
                    try:
                        ai, ao = float(r.get("asm_in", -1)), float(r.get("asm_out", -1))
                    except (TypeError, ValueError):
                        continue
                    if abs(ai - sh["src_in"]) <= WINDOW_EPS and \
                       abs(ao - (sh["src_in"] + sh["dur"])) <= WINDOW_EPS:
                        matched = True
                        break
                if not matched:
                    findings[LAYER_TECHNICAL].append(make_finding(
                        LAYER_TECHNICAL, beat, "critical",
                        f"Shot plan {beat} ({sh['source']}, {sh['src_in']:.2f}-"
                        f"{sh['src_in'] + sh['dur']:.2f}) tidak punya baris manifest yang cocok "
                        "(missing provenance - blocking finding)", reviewer))
        plan_keys = set(plans)
        for r in rows:
            if str(r.get("beat") or "") not in plan_keys:
                findings[LAYER_TECHNICAL].append(make_finding(
                    LAYER_TECHNICAL, str(r.get("beat") or ""), "major",
                    f"Baris manifest {r.get('beat')} tidak cocok dengan shot plan mana pun "
                    "(baris tanpa footage)", reviewer))
    # F-W2-02: perubahan seg plan setelah QC tidak boleh lolos pakai
    # approval lama. Bila ada stored gate report (oneshot_gate.json) dengan
    # seg_plans_sha256 dan aggregate saat ini berbeda -> critical finding.
    # Bila perubahan disengaja: perbarui manifest hingga cocok lalu jalankan
    # gate ulang (QC baru mengikat aggregate baru). Bila plan dikembalikan
    # ke versi QC: hapus oneshot_gate.json lama lalu jalankan gate ulang.
    _seg_hash = seg_plans_hash(work)
    _prev_gate = work / "oneshot_gate.json"
    if _prev_gate.exists():
        try:
            _prev = json.loads(_prev_gate.read_text(encoding="utf-8"))
            _prev_seg = (_prev.get("binding") or {}).get("seg_plans_sha256")
        except (json.JSONDecodeError, OSError):
            _prev_seg = None
        if _prev_seg is not None and _seg_hash is not None and _prev_seg != _seg_hash:
            findings[LAYER_TECHNICAL].append(make_finding(
                LAYER_TECHNICAL, "00:00 (seluruh file)", "critical",
                "seg_*.plan.json berubah setelah QC (aggregate hash tidak cocok dengan "
                "stored oneshot_gate.json) - approval lama tidak berlaku; perbarui "
                "manifest hingga cocok lalu jalankan gate ulang, atau hapus "
                "oneshot_gate.json lama bila plan dikembalikan ke versi QC",
                reviewer))
    # Creative QC records + founder decision.
    cq, _cnotes = creative_qc_findings(record, out_sha, reviewer)
    findings[LAYER_CREATIVE] += cq
    _rec_ep = SimpleNamespace(dir=record)
    # F-W2-04: decisions map = penerimaan exception creative (terikat hash
    # artifact) + qc_decisions.json; inline decision di record tidak berlaku.
    decisions = founder_decisions_for_gate(record, out_sha)
    layers = {layer: layer_status(layer, findings[layer], True, decisions)
              for layer in (LAYER_TECHNICAL, LAYER_CREATIVE)}
    _fb, _finfo = _founder_gate(_rec_ep, out_sha)
    blocked, greasons = gate_status(layers)
    reasons = greasons
    if _fb:
        blocked = True
        reasons = reasons + [f"founder: {_finfo.get('reason')}"]
    # Binding: output + SRT + timeline + manifest + record QC + founder.
    _extra = {}
    for name, fname in (("maker_qc", CREATIVE_QC_FILES["maker"]),
                        ("independent_qc", CREATIVE_QC_FILES["independent"]),
                        ("founder_decision", FOUNDER_DECISION_FILE),
                        ("founder_exception", FOUNDER_EXCEPTION_FILE),
                        ("footage_manifest", FOOTAGE_MANIFEST_FILE)):
        p = record / fname
        if p.exists():
            _extra[name] = p
    tline_p = work / "timeline.json"
    if tline_p.exists():
        _extra["timeline"] = tline_p
    binding = qc_binding(out, Path(srt) if srt else None, None, extra=_extra)
    # F-W2-02: aggregate hash seg plans ikut terikat di binding (bukan
    # file_hash folder, yang selalu None) supaya verify_oneshot_gate bisa
    # mendeteksi perubahan plan setelah QC.
    if _seg_hash is not None:
        binding["seg_plans"] = str(work / "segments")
        binding["seg_plans_sha256"] = _seg_hash
    return {"blocked": blocked, "missing_qc": False, "layers": layers,
            "founder": _finfo, "findings": findings,
            "binding_ok": True, "reasons": reasons,
            "report": None, "output": str(out), "binding": binding}


def verify_oneshot_gate(work_dir, gate_path=None) -> dict:
    """Verifikasi stored one-shot gate report (oneshot_gate.json) terhadap
    file saat ini (F-W2-02): publish/audit memakai fungsi ini untuk
    memastikan approval lama tidak dipakai setelah file berubah, tanpa
    menjalankan validasi penuh ulang. Mengembalikan {blocked, reasons,
    binding_ok}. Fail closed: laporan tidak ada/rusak, binding tanpa
    seg_plans_sha256 (laporan lama pra-hardening), atau satu hash tidak
    cocok -> BLOCKED."""
    work = Path(work_dir)
    gp = Path(gate_path) if gate_path is not None else work / "oneshot_gate.json"
    if not gp.exists():
        return {"blocked": True, "binding_ok": False,
                "reasons": [f"tidak ada stored gate report: {gp.name} - jalankan gate dulu"]}
    try:
        stored = json.loads(gp.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return {"blocked": True, "binding_ok": False,
                "reasons": [f"stored gate report rusak: {e} - jalankan gate ulang"]}
    if not isinstance(stored, dict):
        return {"blocked": True, "binding_ok": False,
                "reasons": ["stored gate report bukan object JSON - jalankan gate ulang"]}
    if stored.get("blocked"):
        return {"blocked": True, "binding_ok": False,
                "reasons": ["stored gate report menyatakan DIBLOKIR (bukan approval)"]}
    b = stored.get("binding") or {}
    reasons = []
    out = stored.get("output")
    if out:
        cur = file_hash(Path(out))
        if cur is None:
            reasons.append(f"output final tidak ada lagi: {out} - QC harus diulang")
        elif b.get("output_sha256") != cur:
            reasons.append("output final berubah setelah QC (hash tidak cocok) - QC harus diulang")
    srt = b.get("srt")
    if srt and b.get("srt_sha256") is not None:
        cur = file_hash(Path(srt))
        if cur is None:
            reasons.append(f"subtitle terikat QC tidak ada lagi: {srt} - QC harus diulang")
        elif cur != b["srt_sha256"]:
            reasons.append("subtitle berubah setelah QC (hash tidak cocok) - QC harus diulang")
    bound_seg = b.get("seg_plans_sha256")
    if bound_seg is None:
        reasons.append("stored gate tidak mengikat seg plans (laporan lama pra-hardening) - "
                       "jalankan gate ulang supaya plan terikat")
    else:
        cur_seg = seg_plans_hash(work)
        if cur_seg is None:
            reasons.append("seg plans tidak ada lagi (segments/ hilang) - QC harus diulang")
        elif cur_seg != bound_seg:
            reasons.append("seg_*.plan.json berubah setelah QC (aggregate hash tidak cocok) - "
                           "QC harus diulang")
    for key in sorted(b):
        if not key.endswith("_sha256") or key in ("output_sha256", "srt_sha256",
                                                  "manifest_sha256", "seg_plans_sha256"):
            continue
        name = key[: -len("_sha256")]
        bound_path = b.get(name)
        if bound_path is None:
            continue
        cur = file_hash(Path(bound_path))
        if cur is None:
            reasons.append(f"file terikat QC tidak ada lagi: {bound_path} ({name}) - QC harus diulang")
        elif cur != b[key]:
            reasons.append(f"file terikat QC berubah sejak QC ({name}) - QC harus diulang")
    return {"blocked": bool(reasons), "binding_ok": not reasons, "reasons": reasons}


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
    # Wave 2 (W2-05): policy + exception dimuat sekali untuk semua part.
    _pol = episode_duration_policy(ep)
    _exc = None
    try:
        _exc = load_founder_exception(ep.dir)
    except ValueError as e:
        qc.add(T, "00:00 (seluruh file)", "major", f"Founder exception rusak: {e}")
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
        # Wave 2 (W2-05): durasi part terhadap configurable policy, bukan
        # hardcode PART_MAX_S. Guideline -> major (bisa di-exception);
        # platform limit -> critical (tidak bisa di-exception).
        _dst, _dnote = check_duration(dur, _pol, _exc, file_hash(f))
        if _dst == "platform_exceeded":
            qc.add(T, ts, "critical", f"Part {p['n']}: {_dnote}")
            iss.append(f"durasi {fmt_ts(dur)} > platform limit")
        elif _dst == "guideline_exceeded":
            qc.add(T, ts, "major", f"Part {p['n']}: {_dnote}")
            iss.append(f"durasi {fmt_ts(dur)} > guideline")
        elif _dst == "guideline_accepted":
            qc.ok(f"Part {p['n']}: {_dnote}")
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
    if manifest is None:
        manifest = _latest_manifest(ep)  # best effort; tanpa manifest, binding tak lengkap
    binding = parts_binding(outdir, m.get("parts") or [], manifest,
                            extra=_binding_extra(ep.dir))
    # Wave 2: Creative QC records, manifest (window + filler), founder
    # decision - durasi total dilewati di sini (durasi dicek per part).
    binding, statuses, blocked, greasons, _finfo = _wave2_checks(
        ep, qc, m, outdir, manifest, reviewer, total=0.0, binding=binding)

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
    rep += ["", "## Founder publication decision", "",
            f"- Status: **{_finfo.get('status')}**",
            f"- {_finfo.get('reason')}"]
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
        "founder": _finfo,
        "gate": {"blocked": blocked, "reasons": greasons},
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok(f"Review: {_rel(path)} · {sheet.name if sheet else '-'} · "
       f"Technical {statuses[LAYER_TECHNICAL]}, Creative {statuses[LAYER_CREATIVE]}, "
       f"Market {statuses[LAYER_MARKET]} · gate {'DIBLOKIR' if blocked else 'LOLOS'}")
    return path


def _binding_extra(ep_dir) -> dict:
    """File QC yang ikut terikat di binding (Wave 2 §4): record Maker dan
    Independent, founder decision/exception, footage manifest - hanya yang
    ada di dir episode saat review dijalankan."""
    extra = {}
    for name, fname in (("maker_qc", CREATIVE_QC_FILES["maker"]),
                        ("independent_qc", CREATIVE_QC_FILES["independent"]),
                        ("founder_decision", FOUNDER_DECISION_FILE),
                        ("founder_exception", FOUNDER_EXCEPTION_FILE),
                        ("footage_manifest", FOOTAGE_MANIFEST_FILE)):
        p = Path(ep_dir) / fname
        if p.exists():
            extra[name] = p
    return extra


def _wave2_checks(ep: Episode, qc: _QC, m: dict, out: Path, manifest,
                  reviewer: str, exception="__load__", total=None,
                  binding: dict | None = None) -> tuple[dict, dict, bool, list, dict]:
    """Checks Wave 2 bersama untuk review() dan review_parts(): binding
    (dihitung dulu supaya record QC + exception terikat pada hash output
    yang sama), structured Creative QC records, footage manifest
    (window + filler), duration policy, founder decision. Kembali
    (binding, statuses, blocked, greasons, founder_info). `statuses`
    dihitung di sini dari temuan yang sudah lengkap; pemanggil hanya
    menulis laporan. `exception`: dict yang sudah dimuat pemanggil, None
    (tanpa exception), atau "__load__" (muat dari dir episode).
    `total`: durasi total yang divalidasi; None berarti pakai m["total"],
    0 berarti lewati cek durasi total (dipakai review_parts yang mengecek
    durasi per part). `binding`: bila diberikan (review_parts memakai
    parts_binding), dipakai apa adanya; bila None, dihitung qc_binding."""
    T = LAYER_TECHNICAL
    ALL = "00:00 (seluruh file)"
    if binding is None:
        _extra = _binding_extra(ep.dir)
        binding = qc_binding(out, Path(m["srt"]) if m.get("srt") else None, manifest,
                             extra=_extra)
    cq, cnotes = creative_qc_findings(ep.dir, binding["output_sha256"], reviewer)
    qc.findings[LAYER_CREATIVE] += cq
    for n in cnotes:
        qc.ok(n)
    qc.findings[LAYER_TECHNICAL] += manifest_findings(ep.dir, reviewer)
    if exception == "__load__":
        try:
            exception = load_founder_exception(ep.dir)
        except ValueError as e:
            qc.add(T, ALL, "major", f"Founder exception rusak: {e}")
            exception = None
    _total = m.get("total", 0.0) if total is None else total
    if _total:
        _dst, _dnote = check_duration(_total, episode_duration_policy(ep),
                                      exception, binding["output_sha256"])
        if _dst == "platform_exceeded":
            qc.add(T, ALL, "critical", f"Durasi total: {_dnote}")
        elif _dst == "guideline_exceeded":
            qc.add(T, ALL, "major", f"Durasi total: {_dnote}")
        elif _dst == "guideline_accepted":
            qc.ok(f"Durasi total: {_dnote}")
        else:
            qc.ok(f"Durasi total {fmt_ts(_total)} dalam guideline")
    _fblocked, _finfo = _founder_gate(ep, binding["output_sha256"])
    # F-W2-04: decisions map = penerimaan exception creative (terikat hash
    # artifact) + qc_decisions.json; inline decision di record tidak berlaku.
    decisions = founder_decisions_for_gate(ep.dir, binding["output_sha256"])
    for layer, fs in qc.findings.items():
        for f in fs:
            if f["id"] in decisions and not f.get("decision"):
                f["decision"] = decisions[f["id"]].get("decision", "")
                f["decided_by"] = decisions[f["id"]].get("by", "")
    statuses = qc.statuses(decisions, market_qc(ep))
    blocked, greasons = gate_status(statuses)
    if _fblocked:
        blocked = True
        greasons.append(f"founder: {_finfo.get('reason')}")
    return binding, statuses, blocked, greasons, _finfo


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
    # Wave 2 (W2-05): exception dimuat sekali di sini supaya dipakai cek
    # durasi per part dan cek durasi total (_wave2_checks).
    _exc = None
    try:
        _exc = load_founder_exception(ep.dir)
    except ValueError as e:
        qc.add(T, ALL, "major", f"Founder exception rusak: {e}")
    _out_hash = file_hash(out)
    for w in W_:
        ok_ = WPM_LOW <= w["wpm"] <= WPM_HIGH
        if ok_:
            qc.ok(f"Tempo part {w['n']}: {w['wpm']:.0f} wpm ({w['words']} kata / "
                  f"{fmt_ts(w['dur'])}; batas {WPM_LOW}–{WPM_HIGH})")
        else:
            qc.add(T, f"{fmt_ts(w['a'])} (Part {w['n']})", "major",
                   f"Tempo part {w['n']}: {w['wpm']:.0f} wpm ({w['words']} kata / "
                   f"{fmt_ts(w['dur'])}; batas {WPM_LOW}–{WPM_HIGH})")
        # Wave 2 (W2-05): durasi part terhadap configurable policy, bukan
        # hardcode PART_MAX_S. Guideline -> major (bisa di-exception);
        # platform limit -> critical (tidak bisa di-exception).
        _dst, _dnote = check_duration(w["dur"], episode_duration_policy(ep),
                                      _exc, _out_hash)
        if _dst == "platform_exceeded":
            qc.add(T, f"{fmt_ts(w['a'])} (Part {w['n']})", "critical",
                   f"Part {w['n']} {fmt_ts(w['dur'])}: {_dnote}")
        elif _dst == "guideline_exceeded":
            qc.add(T, f"{fmt_ts(w['a'])} (Part {w['n']})", "major",
                   f"Part {w['n']} {fmt_ts(w['dur'])}: {_dnote}")
        elif _dst == "guideline_accepted":
            qc.ok(f"Part {w['n']} {fmt_ts(w['dur'])}: {_dnote}")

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
    binding, statuses, blocked, greasons, _finfo = _wave2_checks(
        ep, qc, m, out, manifest, reviewer, exception=_exc)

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
    r += ["", "## Founder publication decision", "",
          f"- Status: **{_finfo.get('status')}**",
          f"- {_finfo.get('reason')}"]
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
        "founder": _finfo,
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


def cmd_oneshot_gate(args) -> None:
    """`horror.py oneshot-gate <work_dir> <output> [--srt ...] [--record-dir ...]
    [--guideline ...] [--platform-limit ...] [--reviewer ...]`: gate QC untuk
    assembly one-shot (W2-01). Exit non-zero (PipelineError) bila publish
    diblokir. Tulis ringkasan gate ke <work_dir>/oneshot_gate.json supaya
    driver dan audit punya jejak yang sama bentuknya dengan review_report.json.
    Dengan --verify-only (F-W2-02): hanya verifikasi stored oneshot_gate.json
    terhadap file saat ini, tanpa validasi penuh ulang; dipakai publish/audit
    untuk memastikan approval lama tidak dipakai setelah file berubah."""
    if getattr(args, "verify_only", False):
        res = verify_oneshot_gate(args.work_dir)
        info(f"Verifikasi stored one-shot gate {args.work_dir}")
        if res["blocked"]:
            raise PipelineError("Stored gate TIDAK BERLAKU:\n" + "\n".join(f"- {r}" for r in res["reasons"]))
        ok("Stored one-shot gate masih berlaku - tidak ada file berubah sejak QC")
        return
    overrides = {}
    if getattr(args, "guideline", None) is not None:
        overrides["guideline_s"] = float(args.guideline)
    if getattr(args, "platform_limit", None) is not None:
        overrides["platform_limit_s"] = float(args.platform_limit)
    srt = getattr(args, "srt", None)
    if srt is None:
        cand = Path(args.output).with_suffix(".srt")
        srt = str(cand) if cand.exists() else None
    res = validate_oneshot_assembly(args.work_dir, args.output, srt=srt,
                                   policy_overrides=overrides or None,
                                   record_dir=getattr(args, "record_dir", None),
                                   reviewer=getattr(args, "reviewer", None) or "pipeline")
    info(f"One-shot gate {args.output}")
    info(f"Technical {res['layers'].get(LAYER_TECHNICAL)} · Creative {res['layers'].get(LAYER_CREATIVE)} · "
         f"Founder {res['founder'].get('status')} · binding {'OK' if res['binding_ok'] else 'TIDAK COCOK'}")
    (Path(args.work_dir) / "oneshot_gate.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if res["blocked"]:
        raise PipelineError("Publish DIBLOKIR:\n" + "\n".join(f"- {r}" for r in res["reasons"]))
    ok("One-shot gate LOLOS - boleh publish")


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
