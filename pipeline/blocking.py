"""`blocking`: 3D-blocking episode assembly in the repo (P0-8, C01 slice 2+3).

Port of the external `assembly/assemble_ep01_remake.py` (SUPERSEDED — see
`references/14-3d-blocking.md` §5), with its two disclosed defects fixed:

1. No `tpad` freeze. A beat whose slot exceeds its 10 s clip is covered by
   Ken Burns shots from the clip's last painted frame (split/cover), never
   a frozen last frame and never the raw blocking still: a Workbench still
   is grey untextured geometry, showing it would leak the blocking pass
   into the video (caught 8 Des 2026 in the 16:9 sample, b002/b003/b008
   tails). A beat with no cover material is a BUILD ERROR listing the
   beat, not a silent freeze. There is no `tpad` in this module at all.
2. No identical replay. A reuse beat uses its source clip with the
   `script.yaml` `crop` transform and the TAIL time window (the source
   beat's own segment uses the head window). When the reuse slot covers
   the whole clip, the tail starts at the same frame as the source head —
   a verbatim replay — so a scripted wide crop is re-framed as a
   close-up of the same moment instead (a scripted non-wide crop already
   differs). The plan forbids two segments sharing an identical shot
   spec, and `check_replay` verifies it on the rendered segments.

Reused wherever the work is the same: timeline slots
(`timeline.build_timeline`), measured subtitle cues
(`vertical.cues_report`, P0-2/A06), the two-pass loudness chain
(`vertical.part_audio` + `fix_true_peak`, P0-3/A08), crossfade join
(`render.xfade_join`), Ken Burns cover renders (`render.render_clip`),
watermark (`channel.watermark`) and text cards (`visuals.text_card`).

Media lives OUTSIDE the repo (`references/14` §6): clips, stills and work
directories are referenced by path in `<episode>/blocking.yaml`, never
imported. The episode's own `script.yaml` stays the source of beats.

Usage:
  python horror.py blocking juru-kunci ep01 --part 1
  python horror.py blocking juru-kunci ep01 --part all
  python horror.py blocking juru-kunci ep01 --part full16x9
  python horror.py blocking juru-kunci ep01 --plan-only
  python horror.py blocking juru-kunci ep01 --part 1 --verify-only
"""
from __future__ import annotations

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from dataclasses import dataclass
from pathlib import Path

import yaml
from PIL import Image

from .common import (Episode, PipelineError, atomic_out, info, ok, probe_duration,
                     run, sha, step, warn)
from .encode import AUDIO, FASTSTART, clip_args
from .timeline import Segment, build_timeline

W, H = 1080, 1920
W16, H16 = 1920, 1080
FPS = 30
# Blurred-pillarbox treatment for the 16:9 long (references/14 §8, Bil
# 8 Des 2026): the 9:16 frame centred, sides filled with a blurred +
# darkened copy of the same frame. PILLARBOX_VERSION is part of the
# segment cache key, bump it when the treatment changes.
PILLARBOX_BLUR = 40       # gblur sigma on the fill background
PILLARBOX_DARKEN = 0.18   # brightness reduction of the fill (0-1)
PILLARBOX_SAT = 0.9       # saturation of the fill
PILLARBOX_VERSION = 1
COVER_MAX = 8.0       # longest single Ken Burns cover shot (longer overflow splits)
STILL_RUN_MAX = 2.0   # freeze gate: any still run this long (or longer) FAILS
STILL_DIFF = 1.0      # mean abs gray diff per 0.5 s sample below this = "still"
REPLAY_DIFF = 2.0     # mean frame distance below this (+ max < 5) = identical replay
COVER_DIRECTIONS = ("zoom_in", "pan_right")
CROP_BOX = {          # reuse transforms on the source clip (9:16 windows, scaled up)
    "wide": None,                                   # full frame (+ tail time window)
    "closeup_face": (675, 1200, "(iw-675)/2", "0"),  # upper 9:16 window (face)
    "detail": (540, 960, "(iw-540)/2", "(ih-960)/2"),  # centre detail window
}


@dataclass
class Shot:
    kind: str            # "clip" | "cover" | "black" | "card"
    src: Path | None = None
    offset: float = 0.0  # start offset inside the source clip (clip shots)
    dur: float = 0.0
    crop: str = "wide"   # clip shots: script.yaml `crop`
    beat_key: str = ""
    direction: str = "zoom_in"  # cover shots only
    note: str = ""       # card shots: the card text (disambiguates identical cards)

    def spec(self) -> tuple:
        return (self.kind, str(self.src) if self.src else None,
                round(self.offset, 3), round(self.dur, 3), self.crop,
                self.direction if self.kind == "cover" else "",
                self.note if self.kind == "card" else "")


# ------------------------------------------------------------------ manifest
def load_manifest(ep: Episode) -> dict:
    """`<episode>/blocking.yaml`: clips_dir, stills_dir, work_dir, mix, clips."""
    p = ep.dir / "blocking.yaml"
    if not p.exists():
        raise PipelineError(f"blocking.yaml tidak ada: {p}\n  Buat dari FINALS map "
                            "assembly eksternal (lihat references/14 §5).")
    try:
        m = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise PipelineError(f"blocking.yaml tidak bisa dibaca: {e}")
    for k in ("clips_dir", "stills_dir", "work_dir", "clips"):
        if k not in m:
            raise PipelineError(f"blocking.yaml: kunci '{k}' wajib ada")
    m["clips_dir"] = Path(m["clips_dir"])
    m["stills_dir"] = Path(m["stills_dir"])
    m["work_dir"] = Path(m["work_dir"])
    if m.get("mix"):
        m["mix"] = Path(m["mix"])
    if not m["clips_dir"].is_dir():
        raise PipelineError(f"clips_dir tidak ada: {m['clips_dir']}")
    if not m["stills_dir"].is_dir():
        raise PipelineError(f"stills_dir tidak ada: {m['stills_dir']}")
    return m


def resolve_clip(manifest: dict, key: str) -> Path:
    """Clip file for a beat key (its own clip, or its `image_from` source)."""
    name = (manifest["clips"] or {}).get(key)
    if not name:
        raise PipelineError(f"blocking.yaml: klip untuk beat '{key}' tidak tercatat")
    p = manifest["clips_dir"] / name
    if not p.exists():
        raise PipelineError(f"klip tidak ada: {p} (beat '{key}')")
    return p


def resolve_cover_frame(manifest: dict, beat, clip: Path, clip_dur: float) -> Path:
    """Cover image for an overflow chunk: the last painted frame of the
    beat's clip, extracted to the work dir. NEVER the raw blocking still:
    a Workbench still is grey untextured geometry and would leak the
    blocking pass into the video (16:9 sample, 8 Des 2026). Cached on the
    clip's mtime; a missing/unreadable clip is already a build error
    upstream (resolve_clip/probe_duration)."""
    outdir = manifest["work_dir"] / "cover_frames"
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"cover_{beat.key}.png"
    if out.exists() and out.stat().st_mtime >= clip.stat().st_mtime:
        return out
    run(["ffmpeg", "-y", "-ss", f"{max(0.0, clip_dur - 0.1):.3f}",
         "-i", str(clip), "-frames:v", "1", str(out)],
        f"cover frame {beat.key} (last frame of {clip.name})")
    if not out.exists():
        raise PipelineError(f"cover frame gagal dibuat untuk beat '{beat.key}' "
                            f"(dari {clip})")
    return out


# ------------------------------------------------------------------ shot plan
def plan_shots(ep: Episode, segs: list[Segment], manifest: dict,
               allow_cover: bool = False, cover_justification: str = "") -> dict[str, list[Shot]]:
    """One shot list per beat. Every second of every slot is covered by a
    MOVING shot (clip, Ken Burns cover, card fade, or black with a line).
    Raises on: missing clip, missing cover still, or two beats whose shot
    lists are identical (that would be an identical replay).
    Wave 2 (W2-04): covers are FAIL-CLOSED by default. A beat whose clip is
    shorter than its slot raises PipelineError instead of silently padding
    with a Ken Burns cover - the maker must either use a longer clip or
    pass allow_cover=True WITH a creative justification (CLI
    --allow-cover + --cover-justification), which is recorded on the cover
    shot's note so the manifest review can see why the cover exists."""
    crossfade = float(ep.render.get("crossfade", 0.5))
    durs: dict[str, float] = {}
    plan: dict[str, list[Shot]] = {}
    seen: dict[tuple, str] = {}
    for s in segs:
        if s.kind != "beat" or s.beat is None:
            continue
        b = s.beat
        target = s.slot + crossfade
        shots: list[Shot] = []
        if b.visual == "black":
            shots = [Shot("black", dur=target, beat_key=b.key)]
        elif b.visual == "text_card":
            shots = [Shot("card", dur=target, beat_key=b.key,
                          note=b.card_text or b.text)]
        else:
            src_key = b.image_from or b.key
            clip = resolve_clip(manifest, src_key)
            if str(clip) not in durs:
                durs[str(clip)] = probe_duration(clip)
            clip_dur = durs[str(clip)]
            if b.image_from:
                # Reuse: tail window of the source clip (the source beat's own
                # segment uses the head window) + the script.yaml crop.
                # Degenerate tail: when the reuse slot covers the whole clip
                # (take == clip_dur) the tail starts at 0 — the same frame
                # the source head starts at — so the reuse would replay the
                # source beat's footage verbatim for the shared duration
                # (E2E run 2: b005/b068, b032/b035). The source head is
                # always wide, so if the scripted crop is also wide, reframe
                # the same moment as a close-up instead. A scripted non-wide
                # crop already differs from the head and needs no switch.
                take = min(target, clip_dur)
                tail_start = max(0.0, clip_dur - take)
                crop = b.crop or "wide"
                note = ""
                if tail_start < 0.5 and crop == "wide":
                    crop = "closeup_face"
                    note = (f"crop wide->closeup_face: tail mulai {tail_start:.1f}s, "
                            f"sama dengan head {src_key} — hindari replay identik")
                shots.append(Shot("clip", clip, tail_start, take,
                                  crop=crop, beat_key=b.key, note=note))
            else:
                take = min(target, clip_dur)
                shots.append(Shot("clip", clip, 0.0, take,
                                  crop="wide", beat_key=b.key))
            rest = target - take
            if rest > 0.001 and not allow_cover:
                raise PipelineError(
                    f"beat '{b.key}': klip {clip.name} ({clip_dur:.1f}s) lebih pendek "
                    f"dari slot {target:.1f}s - kekurangan {rest:.1f}s. Cover Ken Burns "
                    "TIDAK diisi otomatis (fail-closed, Wave 2 W2-04): pakai klip yang "
                    "lebih panjang, atau jalankan dengan --allow-cover dan tulis "
                    "--cover-justification (alasan kreatif kenapa cover ini perlu).")
            n = 0
            while rest > 0.001:
                chunk = min(rest, COVER_MAX)
                cover = resolve_cover_frame(manifest, b, clip, clip_dur)
                shots.append(Shot("cover", cover, 0.0, chunk, beat_key=b.key,
                                  direction=COVER_DIRECTIONS[n % len(COVER_DIRECTIONS)],
                                  note=(f"cover justification: {cover_justification}"
                                        if n == 0 and cover_justification else "")))
                rest -= chunk
                n += 1
        # Identical-replay guard (audit AC 5): only picture shots count. Two
        # black beats are both just darkness (the narration differs), so a
        # black-only list has nothing to compare; card text disambiguates
        # cards, clip/cover shots are compared exactly.
        pic_sig = tuple(sh.spec() for sh in shots
                        if sh.kind in ("clip", "cover", "card"))
        if pic_sig:
            if pic_sig in seen:
                raise PipelineError(
                    f"shot plan identik: beat '{b.key}' dan '{seen[pic_sig]}' memakai "
                    "shot yang sama persis — itu replay identik (audit AC 5). Ubah crop "
                    "atau catat reuse_reason di script.yaml.")
            seen[pic_sig] = b.key
        got = sum(sh.dur for sh in shots)
        if abs(got - target) > 0.01:
            raise PipelineError(f"shot plan '{b.key}': {got:.2f}s != target {target:.2f}s")
        plan[b.key] = shots
    return plan


def plan_summary(plan: dict[str, list[Shot]]) -> dict:
    """Counts for the report: beats, overflow beats, cover seconds, reuse beats."""
    n_over = n_cover_shots = n_reuse = 0
    cover_s = 0.0
    for shots in plan.values():
        if any(sh.kind == "cover" for sh in shots):
            n_over += 1
            n_cover_shots += sum(1 for sh in shots if sh.kind == "cover")
            cover_s += sum(sh.dur for sh in shots if sh.kind == "cover")
        if any(sh.kind == "clip" and sh.crop != "wide" for sh in shots):
            n_reuse += 1
    return {"beats": len(plan), "overflow_beats": n_over,
            "cover_shots": n_cover_shots, "cover_seconds": round(cover_s, 2),
            "reuse_beats_cropped": n_reuse}


# ------------------------------------------------------------------ segment build
def _clip_filter(shot: Shot) -> str:
    """ffmpeg video filter for one clip shot (crop transform + fps + format).
    `setsar=1`: source clips carry frame SAR 1935:1936 (Flow/upscale
    artefact); a segment mixing that with 1:1 cover shots fails the
    concat filter, so every clip shot is normalised to SAR 1:1 here."""
    box = CROP_BOX.get(shot.crop or "wide")
    if box is None:
        return "fps=30,format=yuv420p,setsar=1"
    w, h, x, y = box
    return (f"crop={w}:{h}:x={x}:y={y},scale={W}:{H},"
            "fps=30,format=yuv420p,setsar=1")


def _shot_file(segdir: Path, shot: Shot, r: dict, ep: Episode) -> Path:
    """Render one shot to a cached intermediate (hash of the shot spec +
    source file signature, so the cache is keyed on content, not name)."""
    from .common import file_sig
    from .render import render_clip, save_still

    sig_inputs = [str(shot.src), file_sig(shot.src), shot.kind, shot.offset,
                  shot.dur, shot.crop, shot.direction, shot.note]
    if shot.kind == "clip":
        # v2: _clip_filter now forces SAR 1:1 (source clips carry 1935:1936).
        sig_inputs.append("sar1")
    sig = sha(sig_inputs)
    out = segdir / "shots" / f"{sig}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = clip_args(threads=2) + ["-r", str(FPS), "-an"]
    if shot.kind == "clip":
        run(["ffmpeg", "-y", "-ss", f"{shot.offset:.3f}", "-i", str(shot.src),
             "-vf", _clip_filter(shot), "-t", f"{shot.dur:.3f}", *enc, str(out)],
            f"shot {shot.beat_key} ({shot.crop} @{shot.offset:.1f}s)")
    elif shot.kind == "cover":
        # Cover frames are PNGs extracted from clips; they may carry an
        # alpha channel, and the JPEG still cache needs plain RGB.
        img = Image.open(shot.src)
        if img.mode != "RGB":
            img = img.convert("RGB")
        still = save_still(img, segdir / "stills_scaled" /
                           f"{shot.src.stem}.jpg", W, H)
        render_clip(still, out, shot.dur, shot.direction, r, W, H)
    elif shot.kind == "black":
        run(["ffmpeg", "-y", "-f", "lavfi", "-i",
             f"color=c=black:s={W}x{H}:r={FPS}:d={shot.dur:.3f}",
             "-t", f"{shot.dur:.3f}", *enc, str(out)], f"shot {shot.beat_key} (black)")
    elif shot.kind == "card":
        from . import visuals as V
        from .render import TEXT_CARD_FADE
        png = segdir / f"card_{shot.beat_key}.png"
        if not png.exists():
            beat = ep.by_key[shot.beat_key]
            V.text_card(ep.story, beat.card_text or beat.text, W, H).save(png)
        fo = max(0.0, shot.dur - TEXT_CARD_FADE)
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(png), "-vf",
             f"fade=t=in:st=0:d={TEXT_CARD_FADE},"
             f"fade=t=out:st={fo:.3f}:d={TEXT_CARD_FADE},format=yuv420p",
             "-t", f"{shot.dur:.3f}", *enc, str(out)], f"shot {shot.beat_key} (card)")
    else:  # pragma: no cover - plan_shots only builds the four kinds above
        raise PipelineError(f"shot kind tidak dikenal: {shot.kind}")
    return out


def build_segment(ep: Episode, key: str, shots: list[Shot], target: float,
                  segdir: Path, r: dict, force: bool = False) -> Path:
    """One beat segment, exactly `target` seconds, 1080x1920 30fps, no audio.
    Cached on (plan + duration): a segment is reused only when its recorded
    shot plan still matches and its duration is right."""
    segdir.mkdir(parents=True, exist_ok=True)
    out = segdir / f"seg_{key}.mp4"
    plan_file = segdir / f"seg_{key}.plan.json"
    # v3: concat chain now forces SAR 1:1 per input (v2 segments died in
    # the concat filter: clip SAR 1935:1936 vs cover SAR 1:1). The version
    # bump rebuilds v2 segments.
    plan_now = {"v": 3, "shots": [list(sh.spec()) for sh in shots],
                "target": round(target, 3)}
    if not force and out.exists() and plan_file.exists():
        try:
            if json.loads(plan_file.read_text(encoding="utf-8")) == plan_now \
                    and abs(probe_duration(out) - target) < 0.05:
                return out
        except (json.JSONDecodeError, OSError, ValueError):
            pass
    files = [_shot_file(segdir, sh, r, ep) for sh in shots]
    if len(files) == 1:
        tmp = atomic_out(out)
        run(["ffmpeg", "-y", "-i", str(files[0]), "-c", "copy", str(tmp)],
            f"seg {key}")
        os.replace(tmp, out)
    else:
        # Re-encode through the concat filter + a colour normaliser. Do NOT
        # stream-copy concat: the shots come from different sources — clip
        # trims are limited-range tv, Ken Burns covers are full-range pc
        # (bt470bg) from a JPEG still — and stream copy preserves the mixed
        # frame properties inside one segment file. The join's filter graph
        # then reconfigures mid-stream and drops frames: E2E run 3 stopped
        # at 16.73 s of 193.33 s (46 frames dropped after the first cover
        # boundary). Normalising every frame to bt601/tv here makes a
        # segment file uniform, like the old script's single-pass segments.
        # irange is left per-frame: tv frames pass through unchanged
        # (verified: mean diff ~0.2-0.3, re-encode noise only), pc frames
        # are rescaled to tv (diff ~11, the intended remap). bt470bg and
        # bt601 share the same matrix, so iall=bt601 is exact for both.
        ins, parts = [], []
        for i, f in enumerate(files):
            ins += ["-i", str(f)]
            parts.append(f"[{i}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1[v{i}]")
        parts.append("".join(f"[v{i}]" for i in range(len(files)))
                     + f"concat=n={len(files)}:v=1:a=0,"
                       "colorspace=iall=bt601-6-625:all=bt601-6-625:range=tv,"
                       "format=yuv420p[out]")
        tmp = atomic_out(out)
        enc = clip_args(threads=2) + ["-r", str(FPS), "-an"]
        run(["ffmpeg", "-y", *ins, "-filter_complex", ";".join(parts),
             "-map", "[out]", "-t", f"{target:.3f}", *enc, str(tmp)],
            f"seg {key} (concat {len(files)} shot, normalisasi warna)")
        os.replace(tmp, out)
    plan_file.write_text(json.dumps(plan_now, indent=1), encoding="utf-8")
    d = probe_duration(out)
    if abs(d - target) > 0.06:
        raise PipelineError(f"seg {key}: dur {d:.3f} != target {target:.3f}")
    return out


def build_segments(ep: Episode, segs: list[Segment], plan: dict[str, list[Shot]],
                   segdir: Path, r: dict, force: bool = False) -> dict[str, Path]:
    """Build every beat segment (parallel, 3 workers — same as the external
    script). Returns {beat key: segment file}."""
    crossfade = float(ep.render.get("crossfade", 0.5))
    jobs = [(s.beat.key, plan[s.beat.key], s.slot + crossfade)
            for s in segs if s.kind == "beat" and s.beat is not None]
    out: dict[str, Path] = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for key, p in zip([j[0] for j in jobs],
                          ex.map(lambda j: build_segment(ep, j[0], j[1], j[2],
                                                        segdir, r, force), jobs)):
            out[key] = p
    return out


# ------------------------------------------------------------------ 16:9 long
def pillarbox_filter() -> str:
    """Blurred-pillarbox filter for one vertical segment (references/14 §8).
    The 9:16 frame is centred (608x1080); the sides are the same frame
    scaled to cover 1920x1080, blurred and darkened. Center-crop is
    REJECTED as the default: it would cut the vertical framing the
    blocking was composed for (headroom, feet)."""
    fg_w = round(H16 * W / H)          # 608: the vertical frame at 1080 high
    x = (W16 - fg_w) // 2              # 656: centred
    return (f"split[a][b];"
            f"[a]scale={W16}:{H16}:force_original_aspect_ratio=increase,"
            f"crop={W16}:{H16},gblur=sigma={PILLARBOX_BLUR},"
            f"eq=brightness=-{PILLARBOX_DARKEN}:saturation={PILLARBOX_SAT}[bg];"
            f"[b]scale={fg_w}:{H16}[fg];"
            f"[bg][fg]overlay={x}:0,format=yuv420p,setsar=1")


def to_16x9(seg: Path, outdir: Path) -> Path:
    """One vertical segment as a 1920x1080 blurred-pillarbox segment.
    Cached on (source signature + treatment version); the vertical
    segment itself is never modified. Duration is checked: a short
    output is a build error, never a silent truncation."""
    from .common import file_sig
    sig = sha([str(seg), file_sig(seg), "pillarbox", PILLARBOX_VERSION,
               PILLARBOX_BLUR, PILLARBOX_DARKEN, PILLARBOX_SAT])
    out = outdir / f"{sig}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    dur = probe_duration(seg)
    enc = clip_args(threads=2) + ["-r", str(FPS), "-an"]
    run(["ffmpeg", "-y", "-i", str(seg), "-vf", pillarbox_filter(),
         "-t", f"{dur:.3f}", *enc, str(out)], f"16:9 {seg.name}")
    d = probe_duration(out)
    if abs(d - dur) > 0.06:
        raise PipelineError(f"16:9 {seg.name}: dur {d:.3f} != {dur:.3f}")
    return out


# ------------------------------------------------------------------ piece build
def _build_piece(ep: Episode, psegs: list[Segment], plan: dict[str, list[Shot]],
                 segfiles: dict[str, Path], mix: Path, name: str, label: str,
                 workdir: Path, outdir: Path, aspect: str = "9:16") -> dict:
    """One video (a part, the vertical full, or the 16:9 long). The two
    aspects share everything except the video stage: timeline slots,
    Whisper-timed subtitle cues, the episode mix, the two-pass loudness
    chain and the true-peak fix are the same code for both. Only the
    16:9 path converts segments (blurred pillarbox, above) and writes a
    1920x1080 ASS + landscape watermark. Mirrors the external script's
    build_piece and the serial `vertical._piece`."""
    from . import channel as C
    from .render import xfade_join
    from .subtitles import log_report, write_report_sidecar
    from .timeline import accessibility_cues_report
    from .vertical import (cues_report, fix_true_peak, part_audio, write_ass,
                           write_srt)

    wide = aspect == "16:9"
    vw, vh = (W16, H16) if wide else (W, H)
    a = psegs[0].start
    b = psegs[-1].start + psegs[-1].slot
    dur = b - a
    rel = []
    for s in psegs:
        c = copy(s)
        c.start = s.start - a
        rel.append(c)
    part_dir = workdir / name
    part_dir.mkdir(parents=True, exist_ok=True)
    if wide:
        wdir = part_dir / "wide"
        clips = [to_16x9(segfiles[s.beat.key], wdir) for s in rel]
    else:
        clips = [segfiles[s.beat.key] for s in rel]
    slots = [s.slot for s in rel]
    cue_list, report = cues_report(rel, ep)
    log_report(report, f"{name}.ass")
    ass = part_dir / f"v_{name}.ass"
    if wide:
        # Same font size as vertical (the chunker measures lines at that
        # size); only the canvas and margins change for 1920x1080.
        write_ass(ass, cue_list, label, dur, width=W16, height=H16,
                  sub_margin_v=120, sub_margin_l=200, sub_margin_r=200,
                  label_margin_v=60)
    else:
        write_ass(ass, cue_list, label, dur)
    write_srt(outdir / f"{name}.srt", cue_list)
    write_report_sidecar(outdir / f"{name}.srt", report)
    acc_cues, acc_report = accessibility_cues_report(rel, ep)
    if acc_cues:  # R-C04: text_card narration on a separate accessibility track
        write_srt(outdir / f"{name}.accessibility.srt", acc_cues)
        log_report(acc_report, f"{name}.accessibility.srt")
        write_report_sidecar(outdir / f"{name}.accessibility.srt", acc_report)
    r = {**ep.render, "width": vw, "height": vh, "_size": (vw, vh)}
    video = part_dir / f"vvideo_{name}.mp4"
    groups = part_dir / "groups"
    groups.mkdir(exist_ok=True)
    wm = C.watermark(C.for_episode(ep), not wide, part_dir, vw, vh)
    xfade_join(clips, slots, video, r, groups, final=True, force=True,
               post=f"ass={ass.name}", cwd=part_dir, overlay=wm)
    audio = part_dir / f"vaudio_{name}.wav"
    lufs = part_audio(mix, a, b, audio)
    out = outdir / f"{name}.mp4"
    tmp = atomic_out(out)
    run(["ffmpeg", "-y", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", *AUDIO, "-t", f"{dur:.3f}", *FASTSTART, str(tmp)], f"mux {out.name}")
    os.replace(tmp, out)
    final = fix_true_peak(out, video, audio, dur)
    words = sum(len(s.text.split()) for s in rel if s.text)
    return {"file": out.name, "aspect": aspect, "a": round(a, 3), "b": round(b, 3),
            "dur": round(dur, 3),
            "words": words, "wpm": round(words / (dur / 60), 1) if dur else 0,
            "first_beat": psegs[0].beat.key, "last_beat": psegs[-1].beat.key,
            "lufs": lufs, "loudness": final, "size_mb": round(out.stat().st_size / 1e6, 1),
            "cues": len(cue_list), "subtitle_timed_pct": report["pct"],
            "subtitle_fallback": report["fallback"],
            "spans": [(round(s.start, 3), round(s.start + s.slot, 3),
                       s.beat.visual if s.beat is not None else "") for s in rel]}


def build_piece(ep: Episode, psegs: list[Segment], plan: dict[str, list[Shot]],
                segfiles: dict[str, Path], mix: Path, name: str, label: str,
                workdir: Path, outdir: Path) -> dict:
    """One vertical video (a part, or the full episode). Crossfaded video +
    burned-in ASS subtitles + watermark, part audio from the episode mix,
    mux, `fix_true_peak`. Subtitles come from the P0-2 shared measured cues
    (`cues_report`), not the external script's own whisper_cues."""
    return _build_piece(ep, psegs, plan, segfiles, mix, name, label, workdir, outdir)


def build_piece_16x9(ep: Episode, psegs: list[Segment], plan: dict[str, list[Shot]],
                     segfiles: dict[str, Path], mix: Path, name: str, label: str,
                     workdir: Path, outdir: Path) -> dict:
    """The 16:9 long (references/14 §8, Bil 8 Des 2026): same beats, same
    mix, same Whisper-timed cues and loudness chain as the vertical full.
    Only the video stage differs: each vertical segment is pillarboxed to
    1920x1080 (blurred fill) before the same crossfade join."""
    return _build_piece(ep, psegs, plan, segfiles, mix, name, label, workdir, outdir,
                        aspect="16:9")


# ------------------------------------------------------------------ verification
def _gray_frames(video: Path, fps: float, w: int, h: int) -> list[bytes]:
    """Small grey frames (central 60% region) at `fps`, as raw bytes."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
           "-i", str(video), "-vf",
           f"fps={fps},crop=iw*0.6:ih*0.6:(iw-iw*0.6)/2:(ih-ih*0.6)/2,"
           f"scale={w}:{h},format=gray",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise PipelineError(f"ekstrak frame gagal ({video.name}):\n"
                            f"{p.stderr.decode('utf-8', 'replace')[-600:]}")
    n = w * h
    return [p.stdout[i:i + n] for i in range(0, len(p.stdout) - n + 1, n)]


def _mean_abs_diff(f1: bytes, f2: bytes) -> float:
    return sum(abs(a - b) for a, b in zip(f1, f2)) / max(1, len(f1))


def needs_freeze_check(shots: list[Shot]) -> bool:
    """Does this segment need the freeze gate? Only segments with picture
    content that must move (clip / Ken Burns cover). A black beat or a text
    card is static BY DESIGN — a black screen has no pixels to move and a
    card is a still image with fades — so there is nothing that can
    'freeze' there. Checking them would flag every intentional black/card
    beat (found in the first E2E run: b004/b020/b027/b070/b076 black,
    b009/b041/b042/b045/b061 cards). The serial review does the same
    classification (`review._intentional`)."""
    return any(sh.kind in ("clip", "cover") for sh in shots)


def filter_intentional_stills(freeze: dict, spans: list[tuple[float, float, str]],
                            crossfade: float = 0.5) -> dict:
    """Drop still runs that fall inside an intentionally-static beat (black
    or text_card): the run is the shot, not a freeze. A run is excused only
    when it lies (nearly) entirely inside one such span — the crossfade
    tail (0.5 s) may bleed a little past the span end. Returns a copy of
    the freeze dict with the filtered max run + the excused runs listed."""
    out = dict(freeze)
    excused, kept = [], []
    for start, dur in freeze.get("runs", []):
        end = start + dur
        ok_excuse = any(
            vis in ("black", "text_card")
            and start >= a - 0.1 and end <= b + crossfade
            for a, b, vis in spans)
        (excused if ok_excuse else kept).append((start, dur))
    out["runs"] = kept
    out["excused_runs"] = excused
    out["max_run_s"] = max((d for _, d in kept), default=0.0)
    out["ok"] = out["max_run_s"] < STILL_RUN_MAX
    return out


def detect_freeze(video: Path, sample_fps: float = 2.0) -> dict:
    """Dense frame-diff freeze check (references/14 §4 method, NOT the old
    >= 5 s `freezedetect` threshold): central region, 0.5 s sampling, a
    sample is 'still' when its mean abs diff to the previous sample is
    below STILL_DIFF. Any still run >= STILL_RUN_MAX seconds FAILS.
    Returns {samples, mean_diff, max_run_s, runs: [(start, dur)], ok}."""
    frames = _gray_frames(video, sample_fps, 96, 54)
    diffs = [_mean_abs_diff(frames[i - 1], frames[i]) for i in range(1, len(frames))]
    runs: list[list[float]] = []
    cur: list[float] = []
    for i, d in enumerate(diffs):
        t = (i + 1) / sample_fps
        if d < STILL_DIFF:
            cur.append(t)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    run_spans = [(r[0], round(len(r) / sample_fps, 2)) for r in runs]
    max_run = max((d for _, d in run_spans), default=0.0)
    return {"samples": len(frames), "mean_diff": round(sum(diffs) / len(diffs), 2) if diffs else 0.0,
            "max_run_s": max_run, "runs": run_spans, "ok": max_run < STILL_RUN_MAX}


def check_replay(segfiles: dict[str, Path], plan: dict[str, list[Shot]]) -> dict:
    """Rendered identical-replay check (audit AC 5, release-audit finding 6).
    Compares RENDERED segment content (1 fps grey frames, mean abs diff),
    never source paths: two beats from DIFFERENT clip files with identical
    pictures are still a replay, and two beats sharing one source clip with
    different windows/crops are not. Every pair of picture segments is
    compared — each segment's frames are extracted once and reused across
    pairs. Black/card-only segments are static BY DESIGN and excluded (two
    black screens would otherwise 'match' by content). FAIL when the whole
    shared span is near-identical (mean below REPLAY_DIFF and every sampled
    frame near-identical, max < 5) OR when a run of >= 4 consecutive sampled
    frames is near-identical — the same pictures in the same order for
    >= 4 s. The run rule closes the run-2 hole: b056/b058 shared 10 s of
    verbatim clip (diff 0.0) then different Ken Burns covers, so the
    whole-span max (8.2) let it pass. Returns {pairs: [...], ok}."""
    keys = [k for k, shots in plan.items()
            if k in segfiles and needs_freeze_check(shots)]
    frames = {k: _gray_frames(segfiles[k], 1.0, 64, 36) for k in keys}
    pairs: list[dict] = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            k1, k2 = keys[i], keys[j]
            f1, f2 = frames[k1], frames[k2]
            n = min(len(f1), len(f2))
            ds = [_mean_abs_diff(f1[k], f2[k]) for k in range(n)]
            mean = sum(ds) / len(ds) if ds else 999.0
            mx = max(ds) if ds else 999.0
            run = best = 0
            for d in ds:
                run = run + 1 if d < REPLAY_DIFF else 0
                best = max(best, run)
            pairs.append({"beats": [k1, k2], "frames": n,
                          "mean_diff": round(mean, 2), "max_diff": round(mx, 2),
                          "max_run": best,
                          "identical": bool((mean < REPLAY_DIFF and mx < 5.0)
                                            or best >= 4)})
    return {"pairs": pairs, "ok": not any(p["identical"] for p in pairs)}


def _read_subtitle_sidecar(outdir: Path, name: str) -> dict:
    """Read the REAL subtitle report sidecar for a built piece (release
    audit finding 1: --verify-only used to hardcode pct=100.0, so a piece
    with no subtitle evidence at all still PASSED the subtitle check).
    The sidecar is written by build_piece next to the SRT
    (`<name>.subtitles.json`, keys timed/fallback/total/pct/corrections).
    Fail closed: a missing or malformed sidecar is a PipelineError, never
    a PASS — missing evidence must not pass."""
    sidecar = outdir / f"{name}.subtitles.json"
    if not sidecar.exists():
        raise PipelineError(
            f"verify-only: sidecar subtitle tidak ada: {sidecar}\n"
            "  Build dulu (sidecar ditulis saat build_piece); verifikasi "
            "tanpa bukti subtitle tidak boleh PASS.")
    try:
        rep = json.loads(sidecar.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise PipelineError(f"verify-only: sidecar subtitle rusak: {sidecar}: {e}")
    if not isinstance(rep, dict):
        raise PipelineError(f"verify-only: sidecar subtitle bukan objek JSON: {sidecar}")
    pct = rep.get("pct")
    if not isinstance(pct, (int, float)) or isinstance(pct, bool) \
            or not 0.0 <= pct <= 100.0:
        raise PipelineError(
            f"verify-only: sidecar {sidecar} tidak punya pct 0-100: {pct!r}")
    if not isinstance(rep.get("fallback"), list):
        raise PipelineError(
            f"verify-only: sidecar {sidecar} tidak punya fallback (list)")
    total = rep.get("total")
    if not isinstance(total, int) or isinstance(total, bool) or total < 0:
        raise PipelineError(
            f"verify-only: sidecar {sidecar} tidak punya total (int >= 0)")
    if "timed" in rep and not isinstance(rep["timed"], list):
        raise PipelineError(
            f"verify-only: sidecar {sidecar} tidak punya timed (list)")
    return rep


def verify_piece(out: Path, expected_dur: float, cue_report: dict,
                 spans: list[tuple[float, float, str]] | None = None,
                 size: tuple[int, int] = (W, H),
                 policy: dict | None = None, exception: dict | None = None,
                 fps: int = FPS) -> dict:
    """Final-output verification for one blocking piece: geometry, duration,
    loudness on the FINAL file (A08), subtitle coverage (A06), freeze on
    the rendered video (AC 4). `spans` (part-relative (start, end, visual)
    per beat) excuses still runs inside intentionally-static black/card
    beats. `size` is the expected frame size: (1080, 1920) vertical,
    (1920, 1080) for the 16:9 long. Read-only: imports review, never edits it.
    `fps` is the expected frame rate (default 30 = modul FPS; Sumur renders
    24fps from 24fps source clips, so its driver passes fps=24).
    Wave 2 (W2-05): bila `policy` diberikan, durasi aktual piece juga dicek
    terhadap duration policy (guideline -> gagal bila lewat kecuali ada
    exception yang cocok; platform limit -> selalu gagal). Bila None, cek
    durasi policy dilewati (dipakai full/long yang bukan deliverable Shorts).

    Duration is read from the VIDEO stream, never the container: a file
    whose video track ends early still reports the full container duration
    (the audio track), and run 3 passed a 16.73 s video inside a 193.33 s
    container on exactly that mistake."""
    from .review import check_duration, file_hash, loudness

    info = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration,nb_frames",
         "-show_entries", "format=duration", "-of", "json", str(out)],
        capture_output=True, text=True)
    d = json.loads(info.stdout)
    v = [s for s in d["streams"] if s["codec_type"] == "video"][0]
    dur = float(v.get("duration") or d["format"]["duration"])
    n_frames = int(v.get("nb_frames") or 0)
    L = loudness(out)
    fr = detect_freeze(out)
    if spans:
        fr = filter_intentional_stills(fr, spans)
    vw, vh = size
    checks = {
        f"geometry_{vw}x{vh}_{fps}fps": (v["width"], v["height"]) == (vw, vh)
                                    and v["r_frame_rate"].startswith(str(fps)),
        "duration_matches": abs(dur - expected_dur) < 0.5,
        # The video track must actually contain the frames: a short video
        # track inside a long container (run 3: 502 frames in 193.33 s)
        # must fail even if the container duration matches.
        "video_frames_complete": (n_frames == 0
                                  or abs(n_frames / fps - expected_dur) < 0.5),
        "loudness_in_band": abs(L["I"] - (-14.0)) <= 1.0,
        "true_peak_ok": L["TP"] is not None and L["TP"] <= -1.5,
        "subtitle_timed_ge_95pct": cue_report.get("pct", 0.0) >= 95.0,
        "no_freeze": fr["ok"],
    }
    policy_note = None
    if policy is not None:
        _dst, _dnote = check_duration(dur, policy, exception, file_hash(out))
        checks["duration_within_policy"] = _dst in ("ok", "guideline_accepted")
        policy_note = _dnote if _dst != "ok" else None
    return {**{"file": out.name, "duration": round(dur, 2), "expected": round(expected_dur, 2),
            "video_frames": n_frames, "loudness": L, "freeze": fr, "subtitle": cue_report,
            "checks": checks, "ok": all(checks.values())},
            **({"duration_policy": policy_note} if policy_note else {})}


# ------------------------------------------------------------------ command
def cmd_blocking(ep: Episode, args) -> None:
    """`horror.py blocking <story> <ep> [--part N|all|full|full16x9] [--plan-only]
    [--verify-only] [--mix PATH] [--work-dir PATH] [--force] [--allow-cover]
    [--cover-justification TEXT]`."""
    from .vertical import part_ranges

    manifest = load_manifest(ep)
    workdir = Path(getattr(args, "work_dir", None) or manifest["work_dir"])
    outdir = workdir / "out"
    segdir = workdir / "segments"
    outdir.mkdir(parents=True, exist_ok=True)
    segdir.mkdir(parents=True, exist_ok=True)
    segs = build_timeline(ep)
    allow_cover = bool(getattr(args, "allow_cover", False))
    cover_just = str(getattr(args, "cover_justification", "") or "")
    if allow_cover and not cover_just.strip():
        raise PipelineError("--allow-cover wajib disertai --cover-justification "
                            "(alasan kreatif kenapa cover diperlukan).")
    plan = plan_shots(ep, segs, manifest, allow_cover=allow_cover,
                      cover_justification=cover_just)
    summ = plan_summary(plan)
    step(f"Blocking {ep.slug} {ep.ep}: {summ['beats']} beat · "
         f"{summ['overflow_beats']} beat overflow ({summ['cover_seconds']}s cover) · "
         f"{summ['reuse_beats_cropped']} reuse beat di-crop")
    if getattr(args, "plan_only", False):
        (workdir / "plan.json").write_text(json.dumps(
            {"summary": summ,
             "plan": {k: [list(sh.spec()) for sh in v] for k, v in plan.items()}},
            indent=1, ensure_ascii=False), encoding="utf-8")
        ok(f"Rencana shot ditulis ke {workdir / 'plan.json'} (tanpa render)")
        return
    ranges = part_ranges(ep, segs)
    part = str(getattr(args, "part", "1"))
    targets: list[tuple[str, str, list[Segment], str]] = []
    title = ep.story.get("title", ep.slug)
    if part == "all":
        targets = [(f"ep{ep.number:02d}_blocking_part{pr['n']}",
                    f"{title} · Eps {ep.number} · Part {pr['n']}/{len(ranges)}", pr["segs"], "9:16")
                   for pr in ranges]
        allsegs = [s for s in segs if s.kind == "beat"]
        targets.append((f"ep{ep.number:02d}_blocking_full", f"{title} · Eps {ep.number}", allsegs, "9:16"))
    elif part == "full":
        allsegs = [s for s in segs if s.kind == "beat"]
        targets = [(f"ep{ep.number:02d}_blocking_full", f"{title} · Eps {ep.number}", allsegs, "9:16")]
    elif part == "full16x9":
        # The 16:9 long (references/14 §8, Bil 8 Des 2026): same beats as
        # the vertical full, pillarboxed video stage, same mix/cues/loudness.
        allsegs = [s for s in segs if s.kind == "beat"]
        targets = [(f"ep{ep.number:02d}_blocking_full16x9", f"{title} · Eps {ep.number}", allsegs, "16:9")]
    else:
        pr = ranges[int(part) - 1]
        targets = [(f"ep{ep.number:02d}_blocking_part{pr['n']}",
                    f"{title} · Eps {ep.number} · Part {pr['n']}/{len(ranges)}", pr["segs"], "9:16")]
    mix = Path(getattr(args, "mix", None) or manifest.get("mix") or "")
    if not mix.exists():
        raise PipelineError(f"mix episode tidak ada: {mix}\n  Beri --mix atau isi 'mix:' "
                            "di blocking.yaml (file mix yang sudah ada, bukan render baru).")
    r = {**ep.render, "width": W, "height": H, "_size": (W, H)}
    need = [s for s in segs if s.kind == "beat"]
    # Wave 2 (W2-05): duration policy hanya untuk part vertikal (deliverable
    # Shorts). Full vertikal dan long 16:9 bukan deliverable Shorts - durasinya
    # diatur oleh part split, bukan guideline 175 detik.
    from .common import episode_duration_policy
    from .review import load_founder_exception
    _pol = episode_duration_policy(ep)
    try:
        _exc = load_founder_exception(ep.dir)
    except ValueError:
        _exc = None

    def _piece_policy(name: str) -> dict | None:
        return _pol if "_part" in name else None

    if getattr(args, "verify_only", False):
        report = {"pieces": [], "ok": True}
        for name, _label, psegs, aspect in targets:
            out = outdir / f"{name}.mp4"
            if not out.exists():
                raise PipelineError(f"verify-only: {out} tidak ada — build dulu")
            res = verify_piece(out, sum(s.slot for s in psegs),
                               _read_subtitle_sidecar(outdir, name),
                               size=(W16, H16) if aspect == "16:9" else (W, H),
                               policy=_piece_policy(name), exception=_exc)
            report["pieces"].append(res)
            report["ok"] = report["ok"] and res["ok"]
            # Final-audit closure item 3: verify-only TIDAK PERNAH menimpa
            # acceptance_report.json (laporan build). Buktinya ditulis ke file
            # terpisah per piece di samping laporan build, penamaan sidecar
            # yang sama seperti <name>.subtitles.json. Laporan gabungan hanya
            # dipakai _print_report di bawah, tidak ditulis ke disk.
            (workdir / f"{name}.verify-only.json").write_text(
                json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        _print_report(report)
        if not report["ok"]:
            raise PipelineError("Acceptance run GAGAL, lihat *.verify-only.json di workdir")
        return
    segfiles = build_segments(ep, need, plan, segdir, r,
                              force=bool(getattr(args, "force", False)))
    # Fail fast: freeze + replay on the segments, BEFORE the join.
    # Black / text_card segments are static by design (see needs_freeze_check).
    fr = {k: detect_freeze(f) for k, f in segfiles.items()
          if needs_freeze_check(plan[k])}
    bad_fr = {k: v for k, v in fr.items() if not v["ok"]}
    if bad_fr:
        raise PipelineError("Freeze terdeteksi di segmen (bukan cover yang bergerak): "
                            + ", ".join(f"{k} (still {v['max_run_s']}s)"
                                       for k, v in bad_fr.items()))
    rp = check_replay(segfiles, plan)
    if not rp["ok"]:
        bad = [p for p in rp["pairs"] if p["identical"]]
        raise PipelineError("Replay identik terdeteksi: "
                            + ", ".join(f"{p['beats'][0]} vs {p['beats'][1]}"
                                       for p in bad))
    info(f"Segmen: freeze OK ({len(fr)} segmen gambar dicek, max still-run "
         f"{max(v['max_run_s'] for v in fr.values())}s) · replay OK "
         f"({len(rp['pairs'])} pasangan dicek)")
    report = {"pieces": [], "segments_freeze": {k: v["max_run_s"] for k, v in fr.items()},
              "replay_pairs": rp["pairs"], "ok": True}
    for name, label, psegs, aspect in targets:
        if aspect == "16:9":
            res = build_piece_16x9(ep, psegs, plan, segfiles, mix, name, label, workdir, outdir)
        else:
            res = build_piece(ep, psegs, plan, segfiles, mix, name, label, workdir, outdir)
        ver = verify_piece(outdir / f"{name}.mp4", res["dur"],
                           {"pct": res["subtitle_timed_pct"],
                            "fallback": res["subtitle_fallback"],
                            "total": len(psegs)},
                           spans=res["spans"],
                           size=(W16, H16) if aspect == "16:9" else (W, H),
                           policy=_piece_policy(name), exception=_exc)
        res["verification"] = ver
        report["pieces"].append(res)
        report["ok"] = report["ok"] and ver["ok"]
        ok(f"{name}: {res['dur']:.2f}s · {res['words']} kata · "
           f"{res['lufs']} · TP {ver['loudness']['TP']:.1f} dBTP · "
           f"subtitle {res['subtitle_timed_pct']:.0f}% timed")
    (workdir / "acceptance_report.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    _print_report(report)
    if not report["ok"]:
        raise PipelineError("Acceptance run GAGAL — lihat acceptance_report.json")


def _print_report(report: dict) -> None:
    for p in report["pieces"]:
        ver = p.get("verification", {})
        for k, v in ver.get("checks", {}).items():
            info(f"  {'✔' if v else '✗'} {p['file']}: {k}")
