"""Multi-layer joint animation engine (Pillow + FFmpeg 30fps) and cutout extractor.

Enables beats in `script.yaml` to define independent `layers:` with `pivot: [x, y]`
and action-specific `motion` presets (`static`, `vertical_brush`, `slow_turn`,
`stoop_down`, `gentle_sway`, `flicker`, `drift`, `breathe`), keeping the camera
calm/static (or subtle depth-weighted parallax) while only targeted limbs/parts move.

Legacy episodes without `layers:` (e.g. Juru Kunci ep01-ep03) are untouched.
"""
from __future__ import annotations

import math
import os
import random
import subprocess
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .common import (IMAGE_EXTS, Episode, PipelineError, atomic_out, info, ok, require_ffmpeg,
                     sha, step, warn)

LAYERS_VERSION = 1

MOTION_TYPES = (
    "static",
    "vertical_brush",
    "slow_turn",
    "stoop_down",
    "gentle_sway",
    "flicker",
    "drift",
    "breathe",
)
PROCEDURAL_ROLES = ("mist", "smoke")


# ================================================================== cutout
def _is_white_bg(r: int, g: int, b: int, lo: int, max_sat: int) -> bool:
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = max(r, g, b) - min(r, g, b)
    return lum >= lo and sat <= max_sat


def _flood_mask(px, w: int, h: int, lo: int, max_sat: int) -> bytearray:
    visited = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            r, g, b, _ = px[x, y]
            if _is_white_bg(r, g, b, lo, max_sat):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            r, g, b, _ = px[x, y]
            if _is_white_bg(r, g, b, lo, max_sat):
                idx = y * w + x
                if not visited[idx]:
                    visited[idx] = 1
                    q.append((x, y))
    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not visited[idx]:
                    r, g, b, _ = px[nx, ny]
                    if _is_white_bg(r, g, b, lo, max_sat):
                        visited[idx] = 1
                        q.append((nx, ny))
    return visited


def extract_cutout(src: Path, dst: Path, mode: str = "flood", lo: int = 195, hi: int = 242,
                   max_sat: int = 36, pure_white_holes: bool = True) -> None:
    """Convert a white-backdrop Flow image into a clean RGBA PNG.

    Modes:
      - none  : background plate, saved as RGB PNG.
      - flood : removes outer white backdrop via border BFS + optional pure-white (#FFFFFF,
                lum>=248, sat<=8) interior filigree hole punch while keeping smooth pale
                bluish-grey painted skin 100% solid.
      - all   : removes both outer white backdrop and all interior neutral white filigree cutouts.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    if mode == "none":
        Image.open(src).convert("RGB").save(dst, "PNG")
        return

    im = Image.open(src).convert("RGBA")
    w, h = im.size
    px = im.load()
    mask = _flood_mask(px, w, h, lo, max_sat) if mode == "flood" else None
    span = max(1.0, float(hi - lo))

    for y in range(h):
        row_off = y * w
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            sat = max(r, g, b) - min(r, g, b)
            in_region = (mask is None) or bool(mask[row_off + x])
            if not in_region:
                # In flood mode, still punch pure neutral white enclosed filigree holes (e.g. batik collar)
                # without touching pale bluish-grey painted skin (which has lower lum or higher blue sat).
                if pure_white_holes and lum >= 247 and sat <= 10:
                    px[x, y] = (0, 0, 0, 0)
                continue
            if sat <= max_sat and lum >= lo:
                if lum >= hi:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    af = (hi - lum) / span
                    inv = 1.0 - af
                    nr = max(0, min(255, int(round((r - inv * 255.0) / max(af, 0.08)))))
                    ng = max(0, min(255, int(round((g - inv * 255.0) / max(af, 0.08)))))
                    nb = max(0, min(255, int(round((b - inv * 255.0) / max(af, 0.08)))))
                    na = max(0, min(255, int(round(a * af))))
                    px[x, y] = (nr, ng, nb, na)

    tmp = atomic_out(dst)
    im.save(tmp, "PNG")
    os.replace(tmp, dst)


def default_cutout_mode(layer: dict) -> str:
    explicit = str(layer.get("cutout") or "").strip().lower()
    if explicit in ("none", "flood", "all"):
        return explicit
    role = str(layer.get("role") or "part").strip().lower()
    name = str(layer.get("file") or "").strip().lower()
    if role == "background" or name.startswith("bg_"):
        return "none"
    if role == "body" or name.startswith(("char_", "prop_")):
        return "flood"
    return "all"


def cmd_cutout(ep: Episode, args) -> int:
    """`horror.py cutout <story> <ep>`: extract raw_layers/ -> layers/ PNGs."""
    step(f"Cutout layer transparan untuk {ep.slug} {ep.ep}")
    lo = int(getattr(args, "lo", 195))
    hi = int(getattr(args, "hi", 242))
    force = bool(getattr(args, "force", False))

    # Map file stem -> cutout mode from script.yaml layers:
    declared: dict[str, str] = {}
    for b in ep.beats:
        for L in b.layers:
            fname = str(L.get("file") or "").strip()
            if fname:
                declared.setdefault(Path(fname).stem, default_cutout_mode(L))

    raw_dirs = [ep.dir / "raw_layers", ep.story_dir / "raw_layers"]
    found: dict[str, Path] = {}
    for d in raw_dirs:
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
                    found.setdefault(p.stem, p)

    if not found:
        warn(f"Belum ada file mentah di {ep.dir / 'raw_layers'} atau {ep.story_dir / 'raw_layers'}")
        return 1

    out_dir = ep.dir / "layers"
    out_dir.mkdir(parents=True, exist_ok=True)
    done, kept = 0, 0
    for stem, src in sorted(found.items()):
        mode = declared.get(stem)
        if mode is None:
            mode = "none" if stem.startswith("bg_") else ("flood" if stem.startswith(("char_", "prop_")) else "all")
        dst = out_dir / f"{stem}.png"
        if dst.exists() and not force and dst.stat().st_mtime >= src.stat().st_mtime:
            kept += 1
            continue
        extract_cutout(src, dst, mode=mode, lo=lo, hi=hi)
        print(f"  [{mode:<5}] {src.name} -> {dst.relative_to(ep.story_dir)}")
        done += 1
    ok(f"{done} layer diproses, {kept} sudah terbaru di {out_dir.relative_to(ep.story_dir)}")
    return 0


# ================================================================== motion math
def _smoothstep(p: float) -> float:
    t = max(0.0, min(1.0, p))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _norm_motion(raw) -> dict:
    if raw is None:
        return {"type": "static"}
    if isinstance(raw, str):
        return {"type": raw.strip().lower()}
    if isinstance(raw, dict):
        out = dict(raw)
        out["type"] = str(out.get("type") or "static").strip().lower()
        return out
    return {"type": "static"}


def eval_motion(motion_cfg: dict, t_sec: float, progress: float) -> dict:
    """Evaluate joint motion preset at (t_sec, progress in [0..1]).

    Returns {dx, dy, angle_deg, scale_mul, alpha_mul}.
    """
    m = _norm_motion(motion_cfg)
    mtype = m["type"]
    e = _smoothstep(progress)
    dx = dy = angle_deg = 0.0
    scale_mul = 1.0
    alpha_mul = 1.0

    # Optional alpha ramp supported on any motion preset (e.g. alpha: [0.3, 0.95])
    if isinstance(m.get("alpha"), (list, tuple)) and len(m["alpha"]) == 2:
        alpha_mul = _lerp(float(m["alpha"][0]), float(m["alpha"][1]), e)
    elif m.get("opacity") is not None:
        alpha_mul = float(m["opacity"])

    if mtype == "static":
        pass
    elif mtype == "vertical_brush":
        # Natural vertical brushing/reaching motion around joint pivot (e.g. combing hair, hovering hand over ash)
        mode = str(m.get("mode") or "cycle").lower()
        amp_y = float(m.get("amp_y", 0.045))
        amp_x = float(m.get("amp_x", 0.010))
        amp_deg = float(m.get("amp_deg", 5.5))
        if mode == "descend":
            # Smooth slow descent + subtle tremble at end (great for touching warm ash)
            dy = amp_y * e
            dx = amp_x * math.sin(e * math.pi)
            angle_deg = amp_deg * e
        else:
            freq = float(m.get("freq_hz", 0.42))
            phase = float(m.get("phase", 0.0))
            w = math.sin(t_sec * math.tau * freq + phase)
            dy = amp_y * w
            dx = amp_x * math.cos(t_sec * math.tau * freq + phase)
            angle_deg = amp_deg * w
    elif mtype == "slow_turn":
        angle_deg = float(m.get("angle_deg", -6.0)) * e
        dx = float(m.get("dx", 0.0)) * e
        dy = float(m.get("dy", 0.0)) * e
    elif mtype == "stoop_down":
        # Looming shadow stooping forward & slightly growing around its lower pivot
        angle_deg = float(m.get("angle_deg", -7.0)) * e
        dx = float(m.get("dx", -0.025)) * e
        dy = float(m.get("dy", 0.045)) * e
        scale_mul = _lerp(1.0, float(m.get("scale_end", 1.12)), e)
    elif mtype == "gentle_sway":
        freq = float(m.get("freq_hz", 0.26))
        phase = float(m.get("phase", 0.0))
        s = math.sin(t_sec * math.tau * freq + phase)
        angle_deg = float(m.get("amp_deg", 2.0)) * s
        dy = float(m.get("amp_y", 0.003)) * math.cos(t_sec * math.tau * freq + phase)
    elif mtype == "flicker":
        spd = float(m.get("speed", 1.0))
        inten = float(m.get("intensity", 0.25))
        fl = (math.sin(t_sec * 7.3 * spd) * 0.45
              + math.sin(t_sec * 13.7 * spd + 1.2) * 0.35
              + math.sin(t_sec * 23.1 * spd + 2.5) * 0.20)
        alpha_mul = max(0.0, min(1.0, alpha_mul + fl * inten))
    elif mtype == "drift":
        dx = float(m.get("dx", 0.0)) * e
        dy = float(m.get("dy", 0.0)) * e
    elif mtype == "breathe":
        freq = float(m.get("freq_hz", 0.32))
        s = math.sin(t_sec * math.tau * freq)
        dy = float(m.get("amp_y", 0.003)) * s
        scale_mul = 1.0 + float(m.get("scale_amp", 0.006)) * s

    return {
        "dx": dx,
        "dy": dy,
        "angle_deg": angle_deg,
        "scale_mul": scale_mul,
        "alpha_mul": max(0.0, min(1.0, alpha_mul)),
    }


# ================================================================== procedural fx
def _build_mist_tile(tw: int, th: int, seed: int = 13012026) -> Image.Image:
    rng = random.Random(seed)
    tile = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    for _ in range(28):
        cx = rng.randint(0, tw)
        cy = rng.randint(int(th * 0.15), int(th * 0.85))
        rx = rng.randint(int(tw * 0.14), int(tw * 0.30))
        ry = rng.randint(int(th * 0.10), int(th * 0.24))
        a = rng.randint(14, 30)
        puff = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(puff)
        for dx in (-tw, 0, tw):
            d.ellipse([cx + dx - rx, cy - ry, cx + dx + rx, cy + ry], fill=(138, 168, 194, a))
        puff = puff.filter(ImageFilter.GaussianBlur(radius=max(12, rx // 4)))
        tile = Image.alpha_composite(tile, puff)
    return tile


def _build_vignette(w: int, h: int, strength: float = 0.65) -> Image.Image:
    small = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    px = small.load()
    for y in range(128):
        for x in range(128):
            dx, dy = (x - 63.5) / 63.5, (y - 63.5) / 63.5
            r = min(1.0, (dx * dx + dy * dy) ** 0.5 / 1.22)
            a = int(255 * (r ** 2.3) * strength)
            px[x, y] = (5, 9, 14, a)
    return small.resize((w, h), Image.BICUBIC)


def _draw_smoke(canvas: Image.Image, w: int, h: int, pos: tuple[float, float],
                t_sec: float, intensity: float = 0.85) -> Image.Image:
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    ox, oy = w * pos[0], h * pos[1]
    for s in range(3):
        pts = []
        max_h = h * (0.26 + s * 0.05)
        for i in range(28):
            u = i / 27.0
            y = oy - u * max_h
            sway = math.sin(u * 6.0 - t_sec * (1.3 + s * 0.25) + s * 1.9) * (8 + u * 34)
            drift = (u * u) * (s - 1) * 24
            pts.append((ox + sway + drift, y))
        a = int(max(0, min(255, 68 * intensity * (1.0 - s * 0.22))))
        d.line(pts, fill=(176, 206, 228, a), width=max(3, 5 + s * 3))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=6))
    return Image.alpha_composite(canvas, overlay)


# ================================================================== compositing
def _paste_pivoted(canvas: Image.Image, img: Image.Image,
                   cx: float, cy: float,
                   scale_px_h: float,
                   pivot: tuple[float, float],
                   angle_deg: float,
                   alpha: float = 1.0,
                   flip_x: bool = False) -> None:
    """Composite `img` onto RGBA `canvas` rotated cleanly around `pivot` ([0..1, 0..1])."""
    if alpha <= 0.005:
        return
    iw, ih = img.size
    scale = scale_px_h / max(1, ih)
    dw = max(2, int(round(iw * scale)))
    dh = max(2, int(round(ih * scale)))
    work = img.resize((dw, dh), Image.BICUBIC)
    if flip_x:
        work = work.transpose(Image.FLIP_LEFT_RIGHT)
    if alpha < 0.995:
        r, g, b, a = work.split()
        a = a.point(lambda v: int(v * alpha))
        work = Image.merge("RGBA", (r, g, b, a))

    px, py = pivot[0] * dw, pivot[1] * dh
    if abs(angle_deg) > 0.01:
        # Rotate around center, then compensate so the exact pivot point stays locked at (cx, cy)
        rot = work.rotate(-angle_deg, resample=Image.BICUBIC, expand=True)
        rad = math.radians(angle_deg)
        vx, vy = (dw / 2.0) - px, (dh / 2.0) - py
        rvx = vx * math.cos(rad) - vy * math.sin(rad)
        rvy = vx * math.sin(rad) + vy * math.cos(rad)
        dest_x = int(round(cx + rvx - rot.width / 2.0))
        dest_y = int(round(cy + rvy - rot.height / 2.0))
        canvas.alpha_composite(rot, (dest_x, dest_y))
    else:
        dest_x = int(round(cx - px))
        dest_y = int(round(cy - py))
        canvas.alpha_composite(work, (dest_x, dest_y))


def layer_signature(ep: Episode, beat) -> dict:
    """Deterministic cache signature for a layered beat (hashes every referenced layer file + config)."""
    from .render import content_hash
    files = {}
    for L in beat.layers:
        fname = str(L.get("file") or "").strip()
        if fname:
            p = ep.layer_path(fname)
            files[fname] = content_hash(p) if p else None
    return {
        "v": LAYERS_VERSION,
        "camera": beat.camera,
        "layers": beat.layers,
        "files": files,
    }


def render_layered_clip(ep: Episode, beat, out: Path, dur: float, w: int, h: int, r: dict,
                        fade: float = 0.0, slot: float | None = None) -> None:
    """Render a multi-layer joint-animated beat directly into an H.264 MP4 clip at `r['fps']`."""
    require_ffmpeg()
    from .encode import clip_args

    fps = int(r.get("fps", 30))
    n_frames = max(1, round(dur * fps))
    slot_s = dur if slot is None else float(slot)
    cam = beat.camera or {"mode": "static"}
    cam_mode = str(cam.get("mode") or "static").strip().lower()
    cam_zoom = float(cam.get("zoom", 0.0)) if cam_mode == "parallax" else 0.0
    cam_pan_x = float(cam.get("pan_x", 0.0)) if cam_mode == "parallax" else 0.0
    cam_pan_y = float(cam.get("pan_y", 0.0)) if cam_mode == "parallax" else 0.0

    # Pre-load image assets once per beat
    loaded: list[tuple[dict, Image.Image | None]] = []
    has_mist = False
    for L in beat.layers:
        role = str(L.get("role") or "part").strip().lower()
        if role in PROCEDURAL_ROLES:
            if role == "mist":
                has_mist = True
            loaded.append((L, None))
            continue
        fname = str(L.get("file") or "").strip()
        p = ep.layer_path(fname)
        if p is None:
            raise PipelineError(
                f"Beat {beat.key}: layer '{fname}' belum ada di layers/. "
                f"Jalankan: python horror.py cutout {ep.slug} {ep.ep}"
            )
        im = Image.open(p).convert("RGBA")
        loaded.append((L, im))

    mist_tile = _build_mist_tile(int(w * 1.25), int(h * 0.45)) if has_mist else None
    vignette = _build_vignette(w, h, strength=0.62)

    tmp = atomic_out(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "pipe:0",
        "-frames:v", str(n_frames), "-r", str(fps), *clip_args(), "-pix_fmt", "yuv420p", "-an", str(tmp),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    err = ""
    try:
        for f in range(n_frames):
            t_sec = f / fps
            prog = min(1.0, t_sec / max(0.04, slot_s))
            e_cam = _smoothstep(prog)
            cz = 1.0 + cam_zoom * e_cam
            cpx = cam_pan_x * (e_cam - 0.5)
            cpy = cam_pan_y * (e_cam - 0.5)

            frame = Image.new("RGBA", (w, h), (8, 12, 17, 255))

            for L, im in loaded:
                role = str(L.get("role") or "part").strip().lower()
                depth = float(L.get("depth", 1.0))
                m_cfg = _norm_motion(L.get("motion"))
                mv = eval_motion(m_cfg, t_sec, prog)

                if role == "mist" and mist_tile is not None:
                    op = float(m_cfg.get("opacity", 0.28)) * mv["alpha_mul"]
                    if op > 0.005:
                        spd = float(m_cfg.get("speed", 0.8))
                        direction = float(m_cfg.get("dir", 1.0))
                        y_base = float(L.get("y", 0.68))
                        tw, th = mist_tile.size
                        shift = int((t_sec * 34.0 * spd * direction) % tw)
                        mt = mist_tile
                        if op < 0.995:
                            mr, mg, mb, ma = mt.split()
                            ma = ma.point(lambda v: int(v * op))
                            mt = Image.merge("RGBA", (mr, mg, mb, ma))
                        y0 = int(h * y_base - th / 2)
                        frame.alpha_composite(mt, (shift - tw, y0))
                        frame.alpha_composite(mt, (shift, y0))
                    continue

                if role == "smoke":
                    pos = L.get("pos") or [0.5, 0.65]
                    inten = float(m_cfg.get("intensity", 0.85)) * mv["alpha_mul"]
                    frame = _draw_smoke(frame, w, h, (float(pos[0]), float(pos[1])), t_sec, inten)
                    continue

                if im is None:
                    continue

                z_layer = 1.0 + (cz - 1.0) * depth
                if role == "background":
                    iw, ih = im.size
                    cover_s = max(w / iw, h / ih) * float(L.get("scale", 1.0)) * z_layer * mv["scale_mul"]
                    dw, dh = max(2, int(round(iw * cover_s))), max(2, int(round(ih * cover_s)))
                    bg_rs = im.resize((dw, dh), Image.BICUBIC)
                    bx = int(round((w - dw) / 2.0 - cpx * w * depth + mv["dx"] * w))
                    by = int(round((h - dh) / 2.0 - cpy * h * depth + mv["dy"] * h))
                    frame.alpha_composite(bg_rs, (bx, by))
                    continue

                pos = L.get("pos") or [0.5, 0.5]
                piv = L.get("pivot") or [0.5, 0.5]
                base_scale = float(L.get("scale", 0.7))
                flip_x = bool(L.get("flip_x", False))
                base_alpha = float(L.get("alpha", 1.0)) * mv["alpha_mul"]

                # Target position in frame pixels (pivot point lands here)
                cx = w * (0.5 + (float(pos[0]) - 0.5) * z_layer - cpx * depth + mv["dx"])
                cy = h * (0.5 + (float(pos[1]) - 0.5) * z_layer - cpy * depth + mv["dy"])

                if role == "foreground":
                    # Fit foreground framing across max(w, h)
                    iw, ih = im.size
                    fit_h = max(h, w * ih / max(1, iw)) * base_scale * z_layer * mv["scale_mul"]
                else:
                    fit_h = h * base_scale * z_layer * mv["scale_mul"]

                _paste_pivoted(
                    frame, im, cx, cy, fit_h,
                    pivot=(float(piv[0]), float(piv[1])),
                    angle_deg=float(L.get("angle_deg", 0.0)) + mv["angle_deg"],
                    alpha=base_alpha,
                    flip_x=flip_x,
                )

            frame = Image.alpha_composite(frame, vignette)
            if fade > 0:
                f_dur = min(fade, slot_s / 3.0)
                k_fade = 1.0
                if t_sec < f_dur:
                    k_fade = t_sec / max(1e-4, f_dur)
                elif t_sec > slot_s - f_dur:
                    k_fade = max(0.0, (slot_s - t_sec) / max(1e-4, f_dur))
                if k_fade < 0.999:
                    black = Image.new("RGB", (w, h), (0, 0, 0))
                    rgb = Image.blend(black, frame.convert("RGB"), k_fade)
                else:
                    rgb = frame.convert("RGB")
            else:
                rgb = frame.convert("RGB")
            proc.stdin.write(rgb.tobytes())
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()

    if rc != 0:
        raise PipelineError(f"render layer {beat.key} gagal (kode {rc}):\n{err[-800:]}")
    os.replace(tmp, out)
