#!/usr/bin/env python3
"""Render Option 2b 2.5D Wayang Kulit cutout video via Playwright Chromium + FFmpeg.

Reads:
  - stories/lakon-tanpa-penonton/episodes/ep01/script.yaml  (beats, text, pauses)
  - stories/lakon-tanpa-penonton/stage25d/stage.json        (2.5D layer choreography)
  - stories/lakon-tanpa-penonton/stage25d/layers/bg/*.png   (6 Flow background plates)
  - stories/lakon-tanpa-penonton/stage25d/layers/cutouts/*.png (11 transparent cutouts)
  - Optional: episodes/ep01/audio/gemini/<beat>.wav & output/mix_story.wav

Usage examples:
  # Smoke-test 2 pilot beats (b013 1.5s silence + b016 kelir silhouette) with labeled placeholders:
  python3 stories/lakon-tanpa-penonton/stage25d/render_stage.py --beats b013,b016 --demo-placeholders

  # Render full 9:16 vertical Short once Flow assets are extracted with cutout.py:
  python3 stories/lakon-tanpa-penonton/stage25d/render_stage.py

  # Render 16:9 landscape version from the exact same 2.5D layers:
  python3 stories/lakon-tanpa-penonton/stage25d/render_stage.py --aspect 16:9
"""
from __future__ import annotations

import argparse
import base64
import glob
import io
import json
import math
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

STAGE_DIR = Path(__file__).resolve().parent
STORY_DIR = STAGE_DIR.parent
EP_DIR = STORY_DIR / "episodes" / "ep01"
SCRIPT_PATH = EP_DIR / "script.yaml"
STAGE_JSON = STAGE_DIR / "stage.json"
ENGINE_HTML = STAGE_DIR / "stage_engine.html"
LAYERS_BG = STAGE_DIR / "layers" / "bg"
LAYERS_CU = STAGE_DIR / "layers" / "cutouts"
PLACEHOLDER_DIR = STAGE_DIR / "cache" / "placeholders"
OUT_DIR = EP_DIR / "output" / "stage25d"


def find_ffmpeg() -> str:
    p = shutil.which("ffmpeg")
    if p:
        return p
    cands = sorted(glob.glob("/opt/ms-playwright/ffmpeg-*/ffmpeg-linux"))
    if cands:
        return cands[-1]
    raise RuntimeError("ffmpeg tidak ditemukan di PATH maupun /opt/ms-playwright/.")


def pick_video_codec(ffmpeg_bin: str) -> tuple[list[str], str]:
    """Use libx264 MP4 when full ffmpeg is available; fall back cleanly to VP9 WebM on minimal builds."""
    out = subprocess.run([ffmpeg_bin, "-hide_banner", "-encoders"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout
    if "libx264" in out:
        return (["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-pix_fmt", "yuv420p", "-movflags", "+faststart"], ".mp4")
    if "libvpx-vp9" in out:
        return (["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "6",
                 "-crf", "28", "-b:v", "0", "-pix_fmt", "yuv420p"], ".webm")
    raise RuntimeError("Tidak ada encoder video yang didukung (libx264 / libvpx-vp9).")


def parse_script_beats(path: Path) -> list[dict]:
    """Read beat id, text, pause_after, min_duration without requiring PyYAML."""
    raw = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(raw) or {}
        out = []
        for part in data.get("parts") or []:
            p_def = float(part.get("pause_after", 0.30))
            for b in part.get("beats") or []:
                out.append({
                    "id": str(b["id"]),
                    "text": str(b.get("text") or "").strip(),
                    "pause_after": float(b["pause_after"]) if b.get("pause_after") is not None else p_def,
                    "min_duration": float(b["min_duration"]) if b.get("min_duration") is not None else 0.0,
                })
        return out
    except ImportError:
        pass

    blocks = re.split(r"\n\s+- id:\s*", raw)[1:]
    out = []
    for blk in blocks:
        bid = blk.splitlines()[0].strip()

        def grab(key: str):
            m = re.search(rf"^\s+{key}:\s*(.+)$", blk, re.M)
            if not m:
                return None
            v = m.group(1).strip()
            if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
                return v[1:-1]
            return v

        text = grab("text") or ""
        pa = grab("pause_after")
        md = grab("min_duration")
        out.append({
            "id": bid,
            "text": text,
            "pause_after": float(pa) if pa is not None else 0.30,
            "min_duration": float(md) if md is not None else 0.0,
        })
    return out


def wav_duration(path: Path) -> float | None:
    if not path.exists():
        return None
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def beat_duration(b: dict, wpm: float) -> tuple[float, float]:
    """Returns (speech_dur, total_slot_dur)."""
    wav = EP_DIR / "audio" / "gemini" / f"{b['id']}.wav"
    d = wav_duration(wav)
    if d is None:
        words = len(b["text"].split())
        d = (words / wpm) * 60.0 if words > 0 else 0.0
    slot = max(d + b["pause_after"], b["min_duration"], 0.5)
    return d, slot


def subtitle_cues(text: str, speech_dur: float, max_words: int = 6) -> list[tuple[float, float, str]]:
    """Split beat text into balanced 1-2 line vertical Shorts subtitle cues (no 1-word orphan chunks)."""
    text = " ".join(text.split())
    if not text or speech_dur <= 0:
        return []
    chunks: list[str] = []
    for sent in re.split(r"(?<=[.!?])\s+", text):
        words = sent.split()
        if len(words) <= max_words:
            chunks.append(sent)
            continue
        for clause in re.split(r"(?<=[,;:])\s+", sent):
            cw = clause.split()
            n_parts = max(1, math.ceil(len(cw) / max_words))
            base, extra = divmod(len(cw), n_parts)
            pos = 0
            for idx in range(n_parts):
                take = base + (1 if idx < extra else 0)
                chunks.append(" ".join(cw[pos:pos + take]))
                pos += take
    total_chars = sum(len(c) for c in chunks) or 1
    cues: list[tuple[float, float, str]] = []
    t = 0.0
    for c in chunks:
        d = speech_dur * (len(c) / total_chars)
        cues.append((t, t + d, c))
        t += d
    return cues


def active_subtitle(cues: list[tuple[float, float, str]], local_t: float) -> str:
    for a, b, txt in cues:
        if a <= local_t <= b + 0.04:
            return txt
    return ""


def _make_placeholder_bg(name: str, dst: Path) -> None:
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), (10, 16, 23))
    d = ImageDraw.Draw(im)
    if "kelir" in name:
        # Cold pale slate-blue glowing backlit linen
        for r in range(360, 10, -8):
            f = 1.0 - (r / 360.0)
            col = (int(22 + f * 155), int(34 + f * 175), int(48 + f * 185))
            d.ellipse([W // 2 - r * 1.15, H // 2 - r * 0.85, W // 2 + r * 1.15, H // 2 + r * 0.85], fill=col)
    elif "pagi" in name:
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=(int(54 - t * 34), int(68 - t * 40), int(82 - t * 44)))
    else:
        for y in range(H):
            t = y / H
            d.line([(0, y), (W, y)], fill=(int(18 - t * 10), int(28 - t * 14), int(40 - t * 18)))
        d.ellipse([W // 2 - 55, 65, W // 2 + 55, 175], fill=(175, 200, 218))
    im = im.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(im)
    d.text((24, 20), f"[DEMO PLACEHOLDER BG: {name}]", fill=(140, 175, 200))
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "PNG")


def _make_placeholder_cutout(name: str, dst: Path) -> None:
    if name.startswith("fg_") or name.startswith("crowd_"):
        W, H = 1280, 720
    else:
        W, H = 768, 1024
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dark = (14, 19, 24, 245)
    moss = (22, 36, 30, 245)
    if name.startswith("fg_"):
        d.polygon([(0, 0), (260, 0), (190, 220), (110, H), (0, H)], fill=moss)
        d.polygon([(W, 0), (W - 260, 0), (W - 190, 240), (W - 110, H), (W, H)], fill=moss)
    elif name.startswith("crowd_"):
        for x in range(40, W - 40, 110):
            d.ellipse([x - 28, H - 240, x + 28, H - 175], fill=dark)
            d.rounded_rectangle([x - 46, H - 180, x + 46, H], 22, fill=dark)
    elif "closeup" in name:
        # Gaunt carved face with two hollow unblinking perforated eyes!
        d.ellipse([184, 150, 584, 720], fill=(22, 29, 36, 250))
        d.rectangle([200, 90, 568, 250], fill=(12, 16, 20, 255))  # black peci
        # Punch clean hollow unblinking eyes (alpha=0) so pale backlight gleams through!
        d.ellipse([255, 360, 355, 425], fill=(0, 0, 0, 0))
        d.ellipse([415, 360, 515, 425], fill=(0, 0, 0, 0))
        # Subtle lacy cheek cutouts
        for y in range(480, 620, 26):
            d.ellipse([240, y, 254, y + 12], fill=(0, 0, 0, 0))
            d.ellipse([514, y, 528, y + 12], fill=(0, 0, 0, 0))
    elif "wayang_bagas" in name:
        # Hooded silhouette with distinct jagged tear on left sleeve (alpha=0 cutout!)
        d.polygon([(384, 110), (470, 200), (455, 310), (313, 310), (298, 200)], fill=dark)  # hood
        d.polygon([(260, 310), (508, 310), (545, 760), (223, 760)], fill=dark)  # jacket torso + sleeves
        d.rectangle([295, 760, 365, 970], fill=dark)
        d.rectangle([403, 760, 473, 970], fill=dark)
        # Jagged perforated tear on left sleeve letting kelir light pierce straight through!
        d.polygon([(250, 470), (310, 495), (272, 525), (318, 555), (242, 575)], fill=(0, 0, 0, 0))
        # Traditional tatah filigree perforations along torso
        for y in range(360, 700, 44):
            d.ellipse([376, y, 392, y + 14], fill=(0, 0, 0, 0))
    else:
        # Generic carved puppet silhouette placeholder
        d.ellipse([314, 150, 454, 300], fill=dark)
        d.polygon([(260, 310), (508, 310), (520, 740), (248, 740)], fill=dark)
        d.rectangle([300, 740, 368, 960], fill=dark)
        d.rectangle([400, 740, 468, 960], fill=dark)
        for y in range(360, 680, 48):
            d.ellipse([374, y, 394, y + 14], fill=(0, 0, 0, 0))
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "PNG")


def resolve_assets(stage_cfg: dict, beat_ids: list[str], allow_placeholders: bool) -> dict[str, str]:
    needed_bg, needed_cu = set(), set()
    for bid in beat_ids:
        b = stage_cfg["beats"][bid]
        if b.get("bg"):
            needed_bg.add(b["bg"])
        for L in b.get("layers") or []:
            needed_cu.add(L["asset"])

    missing = []
    data_urls: dict[str, str] = {}

    def pack(path: Path) -> str:
        raw = path.read_bytes()
        return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")

    for name in sorted(needed_bg):
        p = LAYERS_BG / f"{name}.png"
        if not p.exists():
            if allow_placeholders:
                p = PLACEHOLDER_DIR / "bg" / f"{name}.png"
                _make_placeholder_bg(name, p)
            else:
                missing.append(f"bg/{name}.png")
                continue
        data_urls[name] = pack(p)

    for name in sorted(needed_cu):
        p = LAYERS_CU / f"{name}.png"
        if not p.exists():
            if allow_placeholders:
                p = PLACEHOLDER_DIR / "cutouts" / f"{name}.png"
                _make_placeholder_cutout(name, p)
            else:
                missing.append(f"cutouts/{name}.png")
                continue
        data_urls[name] = pack(p)

    if missing:
        raise RuntimeError(
            "Aset layer belum lengkap di stage25d/layers/:\n  - "
            + "\n  - ".join(missing)
            + "\nGenerate dulu sesuai stage25d/flow_cutout_prompts.md lalu jalankan cutout.py, "
              "atau pakai --demo-placeholders untuk tes mesin."
        )
    return data_urls


def main() -> int:
    ap = argparse.ArgumentParser(description="Render 2.5D Wayang Kulit cutout video via Playwright + FFmpeg.")
    ap.add_argument("--beats", help="Filter beat tertentu, mis. b013,b016 (default: semua 24 beat)")
    ap.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16", help="Rasio output (default: 9:16)")
    ap.add_argument("--fps", type=int, default=30, help="Frame rate (default: 30)")
    ap.add_argument("--no-subs", action="store_true", help="Jangan burn-in subtitle")
    ap.add_argument("--demo-placeholders", action="store_true",
                    help="Buat siluet placeholder berlabel jika aset Flow belum ada (untuk tes mesin)")
    ap.add_argument("--out", help="Path file MP4 output kustom")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    stage_cfg = json.loads(STAGE_JSON.read_text(encoding="utf-8"))
    all_beats = parse_script_beats(SCRIPT_PATH)
    if args.beats:
        wanted = {x.strip() for x in args.beats.split(",") if x.strip()}
        beats = [b for b in all_beats if b["id"] in wanted]
    else:
        beats = all_beats
    if not beats:
        raise RuntimeError("Tidak ada beat yang cocok.")

    W, H = (1080, 1920) if args.aspect == "9:16" else (1920, 1080)
    wpm = float(stage_cfg.get("default_wpm", 115))
    asset_urls = resolve_assets(stage_cfg, [b["id"] for b in beats], args.demo_placeholders)
    ffmpeg_bin = find_ffmpeg()
    vcodec_args, default_ext = pick_video_codec(ffmpeg_bin)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "_" + "-".join(b["id"] for b in beats) if args.beats else "_full"
    tag = "_demo" if args.demo_placeholders else ""
    out_mp4 = Path(args.out) if args.out else OUT_DIR / f"lakon_25d_{args.aspect.replace(':', 'x')}{suffix}{tag}{default_ext}"

    # Build timeline plan
    plan = []
    t_cursor = 0.0
    for b in beats:
        sp_dur, slot = beat_duration(b, wpm)
        n_frames = max(1, int(round(slot * args.fps)))
        plan.append({**b, "speech_dur": sp_dur, "slot": slot, "start": t_cursor, "frames": n_frames})
        t_cursor += slot
    total_frames = sum(p["frames"] for p in plan)
    print(f"Render 2.5D Wayang Stage: {len(plan)} beat, {t_cursor:.1f}s ({total_frames} frame @ {args.fps}fps, {W}x{H})")

    # Check if full episode mixed audio exists
    mix_wav = EP_DIR / "output" / "mix_story.wav"
    use_audio = (not args.beats) and mix_wav.exists()

    cmd = [
        ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(args.fps), "-i", "pipe:0",
    ]
    if use_audio:
        acodec = ["-c:a", "aac", "-b:a", "192k"] if default_ext == ".mp4" else ["-c:a", "libopus", "-b:a", "128k"]
        cmd += ["-i", str(mix_wav), "-map", "0:v:0", "-map", "1:a:0", *acodec, "-shortest"]
    cmd += [*vcodec_args, str(out_mp4)]

    stills_dir = OUT_DIR / "qa_stills"
    stills_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    err_text = ""

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.goto(ENGINE_HTML.as_uri())
            page.evaluate("async ([cfg, assets, w, h]) => await window.initStage(cfg, assets, w, h)",
                          [stage_cfg, asset_urls, W, H])

            done = 0
            fade_s = 0.25
            for idx, item in enumerate(plan):
                nf = item["frames"]
                mid_f = nf // 2
                cues = [] if args.no_subs else subtitle_cues(item["text"], item["speech_dur"], max_words=6)
                for f in range(nf):
                    local_t = f / args.fps
                    global_t = item["start"] + local_t
                    prog = f / max(1, nf - 1)
                    # Hard cut into silence beat b013 and out of b013 -> zero soft fade diluting the shock!
                    is_hard = item["id"] in ("b013", "b014")
                    fade = 1.0
                    if not is_hard:
                        if idx > 0 and local_t < fade_s:
                            fade = local_t / fade_s
                        elif idx < len(plan) - 1 and (item["slot"] - local_t) < fade_s:
                            fade = max(0.0, (item["slot"] - local_t) / fade_s)
                    sub = active_subtitle(cues, local_t)
                    data_url = page.evaluate(
                        """([bid, pr, ts, sub, fa]) => {
                            window.renderBeatFrame(bid, pr, ts, sub, fa, true);
                            return document.getElementById('stage').toDataURL('image/jpeg', 0.92);
                        }""",
                        [item["id"], prog, global_t, sub, fade],
                    )
                    jpg = base64.b64decode(data_url.split(",", 1)[1])
                    if f == mid_f:
                        (stills_dir / f"{item['id']}.jpg").write_bytes(jpg)
                    proc.stdin.write(jpg)
                    done += 1
                    if done % 60 == 0 or done == total_frames:
                        el = time.time() - t0
                        print(f"  frame {done}/{total_frames} ({item['id']}, {done / max(el, 0.01):.1f} fps)", flush=True)
            browser.close()
    finally:
        proc.stdin.close()
        err_text = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()

    if rc != 0:
        raise RuntimeError(f"ffmpeg gagal (kode {rc}):\n{err_text.strip()}")
    dt = time.time() - t0
    mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"SELESAI: {out_mp4} ({mb:.2f} MB, waktu render {dt:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
