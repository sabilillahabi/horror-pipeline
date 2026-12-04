#!/usr/bin/env python3
"""Cutout extractor for Option 2b Wayang Kulit 2.5D assets.

Converts Google Flow assets generated on a flat solid white (#FFFFFF) backdrop
into clean transparent PNGs with white-fringe color decontamination so dark
buffalo-leather edges and tiny lacy `tatah` perforations sit cleanly over dark
midnight mist and backlit kelir layers without white halos.

Modes:
  - all   : removes outer white backdrop AND interior white tatah cutout holes
            (default for all Wayang Kulit silhouettes, characters, foliage).
  - flood : only removes connected white pixels from image borders (used for
            props that keep pale/white interior details like `prop_dupa_tangan`).

Usage:
  python3 stories/lakon-tanpa-penonton/stage25d/cutout.py
  python3 stories/lakon-tanpa-penonton/stage25d/cutout.py --lo 195 --hi 242
"""
from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path

from PIL import Image

STAGE_DIR = Path(__file__).resolve().parent
RAW_BG_DIR = STAGE_DIR / "raw" / "bg"
RAW_CUTOUT_DIR = STAGE_DIR / "raw" / "cutouts"
LAYERS_DIR = STAGE_DIR / "layers"

# Characters and props with smooth pale painted skin/ash use edge flood-fill so interior pale skin stays 100% solid.
# Dark filigree silhouettes (sil_*, fg_*, crowd_*) use `all` so interior lacy cutouts punch cleanly to transparent.
FLOOD_PREFIXES = ("char_", "prop_")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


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


def extract_cutout(src: Path, dst: Path, mode: str = "all", lo: int = 195, hi: int = 242,
                   max_sat: int = 36, trim: bool = False) -> None:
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
            if mask is not None and not mask[row_off + x]:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            sat = max(r, g, b) - min(r, g, b)
            if sat <= max_sat and lum >= lo:
                if lum >= hi:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    # Smooth anti-aliased ramp + white-fringe color decontamination
                    af = (hi - lum) / span
                    # Un-blend from white (255,255,255) so dark leather edges never show a white halo
                    inv = 1.0 - af
                    nr = max(0, min(255, int(round((r - inv * 255.0) / max(af, 0.08)))))
                    ng = max(0, min(255, int(round((g - inv * 255.0) / max(af, 0.08)))))
                    nb = max(0, min(255, int(round((b - inv * 255.0) / max(af, 0.08)))))
                    na = max(0, min(255, int(round(a * af))))
                    px[x, y] = (nr, ng, nb, na)

    if trim:
        bbox = im.getbbox()
        if bbox:
            pad = 8
            box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                   min(w, bbox[2] + pad), min(h, bbox[3] + pad))
            im = im.crop(box)

    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "PNG")


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract transparent Wayang Kulit cutouts from white-backdrop Flow images.")
    ap.add_argument("--lo", type=int, default=195, help="Luminance below which pixels stay 100%% opaque (default 195)")
    ap.add_argument("--hi", type=int, default=242, help="Luminance above which neutral pixels become 100%% transparent (default 242)")
    ap.add_argument("--max-sat", type=int, default=36, help="Max RGB channel spread considered neutral white (default 36)")
    ap.add_argument("--trim", action="store_true", help="Tight-crop extracted cutouts (off by default to keep framing)")
    args = ap.parse_args()

    LAYERS_DIR.mkdir(parents=True, exist_ok=True)
    bg_out = LAYERS_DIR / "bg"
    cu_out = LAYERS_DIR / "cutouts"
    bg_out.mkdir(parents=True, exist_ok=True)
    cu_out.mkdir(parents=True, exist_ok=True)

    bg_count = 0
    if RAW_BG_DIR.exists():
        for src in sorted(RAW_BG_DIR.iterdir()):
            if src.is_file() and src.suffix.lower() in IMAGE_EXTS:
                dst = bg_out / f"{src.stem}.png"
                Image.open(src).convert("RGB").save(dst, "PNG")
                print(f"[bg]     {src.name} -> {dst.relative_to(STAGE_DIR)}")
                bg_count += 1

    cu_count = 0
    if RAW_CUTOUT_DIR.exists():
        for src in sorted(RAW_CUTOUT_DIR.iterdir()):
            if src.is_file() and src.suffix.lower() in IMAGE_EXTS:
                mode = "flood" if src.stem.startswith(FLOOD_PREFIXES) else "all"
                dst = cu_out / f"{src.stem}.png"
                extract_cutout(src, dst, mode=mode, lo=args.lo, hi=args.hi,
                               max_sat=args.max_sat, trim=args.trim)
                print(f"[cutout] {src.name} ({mode}) -> {dst.relative_to(STAGE_DIR)}")
                cu_count += 1

    print(f"Selesai: {bg_count} background, {cu_count} cutout transparan di {LAYERS_DIR}")
    if bg_count == 0 and cu_count == 0:
        print(f"Taruh hasil Flow dulu di:\n  {RAW_BG_DIR}\n  {RAW_CUTOUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
