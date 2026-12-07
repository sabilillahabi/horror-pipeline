"""`prompts` and `check` commands."""
from __future__ import annotations

from .common import ROOT, Episode, info, ok, outline_issues, step, warn

POSITION_PHRASES = {
    "left": "on the left side of the frame",
    "right": "on the right side of the frame",
    "center": "in the center of the frame",
    "centre": "in the center of the frame",
    "middle": "in the center of the frame",
    "foreground": "in the foreground",
    "background": "in the background",
    "front": "in the foreground",
    "back": "in the background",
    "far": "far in the distance",
}


# Added to every Flow prompt (story.yaml `composition_block` overrides it; "" turns it off): one 16:9 image
# must work both as the landscape frame and as the ~1/3-wide 9:16 window cut from its centre.
COMPOSITION_DEFAULT = ("Main subject centered in the middle third of the frame, important details away from the "
                       "left and right edges, atmospheric empty space on both sides, headroom above.")
NEAR_CENTER = {"center-left": "just left of center", "centre-left": "just left of center",
               "center-right": "just right of center", "centre-right": "just right of center"}


def composition(ep: Episode) -> str:
    v = ep.story.get("composition_block")
    return COMPOSITION_DEFAULT if v is None else " ".join(str(v).split())


def far_apart(beat) -> bool:
    """Two+ characters placed at opposite edges (plain left + right): the 9:16 window can't hold both."""
    sides = {t for _, p, _ in beat.chars for t in p.lower().replace(",", " ").split() if t in ("left", "right")}
    return len(beat.chars) >= 2 and sides == {"left", "right"}


def position_phrase(pos: str) -> str:
    key = pos.strip().lower()
    for k, v in NEAR_CENTER.items():
        if key.startswith(k):
            rest = position_phrase(key[len(k):])
            return f"{v}" + (f", {rest}" if rest else "")
    tokens = [t for t in pos.replace(",", " ").replace("-", " ").lower().split() if t]
    if not tokens:
        return ""
    phrases = [POSITION_PHRASES.get(t, t) for t in tokens]
    return ", ".join(phrases)


def view_phrase(view: str) -> str:
    v = " ".join(view.split())
    return f"seen {v}" if v.lower().startswith("from ") else v


def build_prompt(ep: Episode, beat) -> str:
    parts = []
    for name, pos, view in beat.chars:
        c = ep.characters.get(name.lower())
        block = c.block if c else ""
        name = c.name if c else name
        if not block:
            block = name
        elif name.lower() not in block.lower():
            block = f"{name}, {block}"
        where = ", ".join(x for x in (position_phrase(pos), view_phrase(view)) if x)
        text = f"{where[0].upper()}{where[1:]}: {block}" if where else block
        parts.append(text.rstrip(". ") + ".")
    scene = " ".join(beat.scene.split())
    if scene and scene[-1] not in ".!?":
        scene += "."
    if scene:
        parts.append(scene)
    if len(beat.chars) >= 2:
        parts.append("The characters stand close together near the center of the frame.")
    comp = composition(ep)
    if comp:
        parts.append(comp)
    style = " ".join(str(ep.story.get("style_block", "") or "").split())
    if style:
        parts.append(style)
    suffix = " ".join(str(ep.story.get("prompt_suffix", "") or "").split())
    if suffix:
        parts.append(suffix)
    return " ".join(p.replace("..", ".") for p in parts)


def _ref_label(ep: Episode, name: str) -> tuple[str, bool]:
    p = ep.reference_image(name)
    rel = p.relative_to(ep.story_dir).as_posix() if p.is_relative_to(ep.story_dir) else str(p)
    return rel, p.exists()


def cmd_prompts(ep: Episode, args) -> None:
    step(f"Menyusun prompt Flow untuk {ep.slug} {ep.ep}")
    out = ep.output / "flow_prompts.md"
    story_title = ep.story.get("title", ep.slug)
    body, reused, nonimg = [], [], []
    ref_use: dict[str, list[str]] = {}
    n = 0
    for b in ep.beats:
        if b.visual != "image":
            nonimg.append(b)
            continue
        if b.image_from:
            reused.append(b)
            continue
        if args.missing_only and ep.find_image(b.key):
            continue
        n += 1
        refs = []
        for name in dict.fromkeys(nm for nm, _, _ in b.chars):  # unique, keep order
            rel, exists = _ref_label(ep, name)
            ref_use.setdefault(rel, []).append(b.key)
            refs.append(f"`{rel}`" + ("" if exists else " ⚠ (belum ada)"))
        status = " ✅ sudah ada" if ep.find_image(b.key) else ""
        body += [
            f"## {n}. {b.key}{status}",
            f"Simpan sebagai: `images/{b.key}.png` · Bab {b.chapter + 1} · {b.speaker}",
            f"Lampirkan referensi: {', '.join(refs) if refs else '— (tanpa karakter)'}",
            "",
            "```text",
            build_prompt(ep, b),
            "```",
        ]
        if b.text:
            body.append(f"> {b.text[:160]}{'…' if len(b.text) > 160 else ''}")
        body.append("")

    head = [
        f"# Flow prompts — {story_title} · Episode {ep.number}: {ep.title}",
        "",
        "Rasio: **16:9 (landscape)**. Simpan tiap hasil ke folder `images/` dengan nama file yang tertera.",
        "",
        "## Ringkasan",
        "",
        f"- Gambar baru untuk dibuat: **{n}**",
        f"- Memakai ulang gambar lain (reuse + crop): {len(reused)}",
        f"- Tanpa gambar (text_card / black): {len(nonimg)}",
        "",
        "Referensi karakter yang dilampirkan:",
        "",
    ]
    if ref_use:
        for rel, keys in sorted(ref_use.items(), key=lambda kv: -len(kv[1])):
            exists = (ep.story_dir / rel).exists()
            head.append(f"- `{rel}` — {len(keys)} prompt{'' if exists else '  ⚠ file belum ada'}")
    else:
        head.append("- (tidak ada)")
    head += ["", "---", ""]
    tail = []
    if reused:
        tail += ["---", "## Tidak perlu generate (reuse gambar beat lain)", ""]
        tail += [f"- {b.key} → pakai `{b.image_from}` (crop: {b.crop})" for b in reused]
        tail.append("")
    if nonimg:
        tail += ["## Tanpa gambar", ""]
        tail += [f"- {b.key} → {b.visual}" + (f": “{b.card_text}”" if b.card_text else "") for b in nonimg]
        tail.append("")
    out.write_text("\n".join(head + body + tail), encoding="utf-8")
    ok(f"{n} prompt ditulis ke {out.relative_to(ROOT)}")
    total_new = sum(1 for b in ep.beats if ep.needs_own_image(b))
    total_reuse = sum(1 for b in ep.beats if b.image_from)
    info(f"Gambar baru (Flow) episode ini: {total_new} · target {IMG_MIN}–{IMG_MAX} (sudut unik per beat, hindari reuse)")
    if total_reuse > 0:
        warn(f"{total_reuse} beat masih memakai `reuse`: ganti dengan sudut gambar baru agar tidak terasa slideshow")
    for rel, keys in ref_use.items():
        if not (ep.story_dir / rel).exists():
            warn(f"Referensi belum ada: {rel} (dipakai {len(keys)} prompt)")


IMG_MIN, IMG_MAX = 60, 80   # new unique Flow images per episode (15-20 per part, zero reuse)


def format_issues(ep: Episode) -> list[str]:
    """Episode-format rules (parts, length, pace) — warnings, the build clamps what it can."""
    from .common import (DIALOGUE_MODES, MAX_SLOW_PER_PART, PARTS_MAX, PARTS_MIN,
                         WORDS_MAX, WORDS_MIN, is_slow_style)
    from .timeline import cliffhanger
    out = []
    if not getattr(ep, "uses_parts", False):
        out.append("script.yaml masih memakai `chapters:` — ganti jadi `parts:` (3–4 part, masing-masing ≤ 2:55)")
    n = len(ep.parts)
    if not PARTS_MIN <= n <= PARTS_MAX:
        out.append(f"{n} part (sebaiknya {PARTS_MIN}–{PARTS_MAX})")
    words = sum(len(b.text.split()) for b in ep.beats if not b.long_only)
    if not WORDS_MIN <= words <= WORDS_MAX:
        out.append(f"{words} kata (target {WORDS_MIN}–{WORDS_MAX} per episode)")
    r = ep.render
    for pi, part in enumerate(ep.parts):
        bs = ep.part_beats(pi)
        cb = cliffhanger(ep, pi)
        slow = [b.key for b in bs if is_slow_style(ep.beat_styles.get(b.key, ""))]
        if len(slow) > MAX_SLOW_PER_PART:
            out.append(f"Part {pi + 1}: {len(slow)} baris bergaya pelan di styles.yaml (maks {MAX_SLOW_PER_PART}): "
                       + ", ".join(slow))
        for b in bs:
            cap = float(r["cliff_pause"]) if cb is not None and b.key == cb.key else float(r["max_pause"])
            if b.pause_after is not None and b.pause_after > cap + 1e-6:
                out.append(f"{b.key}: pause_after {b.pause_after} > {cap} (dipotong otomatis)")
        for b in bs:
            if ep.needs_own_image(b) and far_apart(b):
                out.append(f"{b.key}: tokoh di kiri dan kanan berjauhan — di vertikal cuma pembicara yang kelihatan; "
                           "pakai position center-left / center-right")
        for b in bs:
            if b.visual in ("black", "text_card") and not b.long_only and b is not bs[0]:
                out.append(f"Part {pi + 1}: {b.key} = {b.visual} di tengah part (bikin swipe di Shorts/TikTok); "
                           "beri gambar baru, atau jadikan long_only kalau cuma untuk video panjang")
        reuse_keys = [b.key for b in bs if b.image_from]
        if reuse_keys:
            out.append(f"Part {pi + 1}: {len(reuse_keys)} beat memakai `reuse` ({', '.join(reuse_keys[:5])}); "
                       "hindari pengulangan gambar zoom/pan, generate sudut baru (01, 02)")
        # P1-2 (C07): consecutive same-source reuse is a FAIL in check, not a
        # warning — see _continuity_findings (unrecorded reuse without
        # reuse_reason is an error there). No run_len warning here: a recorded
        # reason passes silently, and an intra-beat wide/medium split is one
        # beat, one image, never consecutive reuse.
        # P1-3 (C05): direct dialogue without a recorded coverage decision warns.
        # A dialogue beat is spoken by a character (not the narrator) with text on
        # an image shot; `dialogue_mode` records how it is covered: vo (no lip
        # movement needed), direct (lip-sync, only if convincing), reaction (mouth
        # still, OTS / reaction shot / insert). Narrator beats, black and text_card
        # beats never need one. Aggregated like the missing-intent warning.
        no_mode, bad_mode = [], []
        for b in bs:
            if b.speaker.lower() == "narrator" or not b.text or b.visual != "image":
                continue
            if not b.dialogue_mode:
                no_mode.append(b.key)
            elif b.dialogue_mode not in DIALOGUE_MODES:
                bad_mode.append((b.key, b.dialogue_mode))
        if no_mode:
            shown = ", ".join(no_mode[:5]) + (f" (+{len(no_mode) - 5} lagi)" if len(no_mode) > 5 else "")
            out.append(f"Part {pi + 1}: {len(no_mode)} beat dialog tanpa dialogue_mode "
                       f"(vo|direct|reaction, C05): {shown}")
        for k, v in bad_mode:
            out.append(f"{k}: dialogue_mode '{v}' tidak dikenal {DIALOGUE_MODES}")
        if bs and bs[0].visual in ("black", "text_card"):
            out.append(f"Part {pi + 1} mulai dengan {bs[0].visual} ({bs[0].key}): di vertikal diganti gambar "
                       "terdekat; lebih baik mulai dengan hook bergambar")
    return out


MIN_SFX = 8   # one-shot SFX per episode (ep01/ep02 used ~15)


def sound_issues(ep: Episode) -> list[str]:
    """references/04: every episode needs sound.yaml with music, ambience and enough SFX."""
    import yaml
    p = ep.dir / "sound.yaml"
    if not p.exists():
        return ["sound.yaml belum ada (music + ambience + SFX, references/04) — build akan menolak"]
    cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    errs = []
    if not cfg.get("music"):
        errs.append("sound.yaml: tidak ada music")
    if not cfg.get("ambience"):
        errs.append("sound.yaml: tidak ada ambience")
    sfx = cfg.get("sfx") or {}
    if len(sfx) < MIN_SFX:
        errs.append(f"sound.yaml: cuma {len(sfx)} SFX (min {MIN_SFX} per episode; ep01/ep02 ±15)")
    snd = ep.dir.parent.parent.parent.parent / "assets" / "sound"
    names = {(cfg.get("music") or {}).get("file")} | {a.get("file") for a in cfg.get("ambience") or []} \
        | {v.get("file") for v in sfx.values() if isinstance(v, dict)}
    if snd.is_dir():
        missing = sorted(n for n in names if n and not (snd / f"{n}.mp3").exists())
        if missing:
            errs.append("sound.yaml: file suara belum ada di assets/sound: " + ", ".join(missing))
    print(f"  Suara : music {'ada' if cfg.get('music') else '-'} · {len(cfg.get('ambience') or [])} ambience · {len(sfx)} SFX")
    return errs


def pose_issues(ep: Episode) -> list[str]:
    """Poses (references/12-A): errors returned, short-pose warnings printed."""
    from .common import MAX_POSES, MIN_POSE_SEC, probe_duration
    errs = []
    posed = [b for b in ep.beats if b.poses]
    if not posed:
        return errs
    print(f"  Pose  : {len(posed)} beat berpose · {sum(len(b.poses) for b in posed)} gambar pose")
    wpm = 115.0
    for b in posed:
        if b.visual != "image":
            errs.append(f"{b.key}: poses hanya untuk beat bergambar (visual: {b.visual})")
            continue
        if len(b.poses) > MAX_POSES:
            errs.append(f"{b.key}: {len(b.poses)} pose (maks {MAX_POSES} gambar per beat termasuk gambar dasar)")
        for k in b.poses:
            if not ep.find_image(k):
                errs.append(f"{b.key}: gambar pose images/{k}.png belum ada")
        a = ep.audio_path(b.key)
        dur = probe_duration(a) if b.text and a.exists() else len(b.text.split()) / wpm * 60
        dur = max(dur, b.min_duration or 0.0)
        n = min(len(b.poses), MAX_POSES)
        if n and dur / n < MIN_POSE_SEC:
            warn(f"{b.key}: {n} pose dalam ±{dur:.1f} s (< {MIN_POSE_SEC} s per pose) — "
                 f"hanya {max(1, int(dur // MIN_POSE_SEC))} pose yang tampil")
    return errs


# Continuity manifest (A09 / references/15-shared-schema.md §2). Errors fail `check`;
# findings are warnings. Open reference gaps (C02/P1-6): characters defined in
# story.yaml whose reference image file is still missing. Each entry is recorded
# with the exact reason it is still open and where its Flow generation plan lives.
# ONLY a gap recorded here warns; any other character without a reference image
# file is an error. When a gap's image lands in stories/juru-kunci/characters/,
# remove its entry here: the check stops warning automatically once the file
# exists, but a stale entry would hide that the gap is closed.
# Flow plans: ~/workspace/ai-circle/p0-progress/p1-6-flow-plan.md
OPEN_REFERENCE_GAPS = {
    "warga": {
        "reason": "no reference image was ever generated; ep01/ep02 beats use "
                  "the character_block text only",
        "plan": "p1-6-flow-plan.md (warga)",
    },
    "penunggu": {
        "reason": "no reference image was ever generated; declared in story.yaml "
                  "but not yet used in any beat of ep01-ep04",
        "plan": "p1-6-flow-plan.md (penunggu)",
    },
    "lurah": {
        "reason": "new character in ep04 with no reference field in story.yaml; "
                  "its 9 beats use the character_block text only",
        "plan": "p1-6-flow-plan.md (lurah)",
    },
}


def _continuity_findings(ep: Episode) -> tuple[list[str], list[str]]:
    """(errors, warnings) for the continuity manifest. See references/15-shared-schema.md §2."""
    from .common import (DAY_TIMES, EYELINES, INTENTS, POSTURES, PROP_STATES, REVEAL_TYPES,
                         SHOT_TYPES, TRANSITIONS)
    errs, warns = [], []
    prop_state: dict[str, str] = {}     # prop name -> last declared state
    posture_state: dict[str, str] = {}  # character -> last declared posture
    no_intent: list[str] = []
    for b in ep.beats:
        # (a) characters in scene: defined in story.yaml and have a reference image file
        for name, _, _ in b.chars:
            if name.lower() not in ep.characters:
                errs.append(f"{b.key}: karakter '{name}' tidak ada di story.yaml")
                continue
            rel, exists = _ref_label(ep, name)
            if not exists:
                gap = OPEN_REFERENCE_GAPS.get(name.lower())
                if gap is not None:
                    warns.append(f"{b.key}: karakter '{name}' belum punya reference image "
                                 f"({rel}) - gap terbuka C02: {gap['reason']}")
                else:
                    errs.append(f"{b.key}: karakter '{name}' tidak punya reference image ({rel})")
        # wardrobe: {character: description} or "default"
        w = b.wardrobe
        if isinstance(w, dict):
            for cname in w:
                if str(cname).lower() not in ep.characters:
                    errs.append(f"{b.key}: wardrobe untuk karakter '{cname}' yang tidak ada di story.yaml")
        elif w is not None and str(w).strip().lower() != "default":
            errs.append(f"{b.key}: wardrobe harus dict per karakter atau 'default', dapat: {w!r}")
        # props: state transitions need an action or `transition: implied`
        for p in b.props:
            pname = str(p.get("name") or "").strip()
            if not pname:
                errs.append(f"{b.key}: props tanpa 'name'")
                continue
            state = str(p.get("state") or "").strip().lower()
            if state and state not in PROP_STATES:
                errs.append(f"{b.key}: prop '{pname}' state '{state}' tidak dikenal {PROP_STATES}")
            owner = str(p.get("owner") or "").strip()
            if owner and owner.lower() not in ("none", "unknown") and owner.lower() not in ep.characters:
                errs.append(f"{b.key}: prop '{pname}' owner '{owner}' tidak ada di story.yaml")
            if state:
                prev = prop_state.get(pname)
                if prev is not None and prev != state and not b.action and b.transition != "implied":
                    errs.append(f"{b.key}: prop '{pname}' berubah state {prev} -> {state} tanpa action "
                                "atau transition: implied")
                prop_state[pname] = state
        # posture: value in enum; a change without action/transition: implied is a finding
        post = b.posture
        if isinstance(post, dict):
            items = list(post.items())
        elif isinstance(post, str) and post.strip():
            items = [(b.speaker, post)]
        else:
            items = []
        for cname, val in items:
            v = str(val or "").strip().lower()
            if str(cname).lower() not in ep.characters:
                errs.append(f"{b.key}: posture untuk karakter '{cname}' yang tidak ada di story.yaml")
                continue
            if v and v not in POSTURES:
                errs.append(f"{b.key}: posture '{v}' untuk '{cname}' tidak dikenal {POSTURES}")
                continue
            if v:
                prev = posture_state.get(str(cname).lower())
                if prev is not None and prev != v and not b.action and b.transition != "implied":
                    warns.append(f"{b.key}: posture '{cname}' berubah {prev} -> {v} tanpa action "
                                 "atau transition: implied")
                posture_state[str(cname).lower()] = v
        # location_time: time must be a known value
        lt = b.location_time
        if lt.get("time") and str(lt["time"]).strip().lower() not in DAY_TIMES:
            errs.append(f"{b.key}: location_time time '{lt['time']}' tidak dikenal {DAY_TIMES}")
        # transition / shot_type / eyeline / intent: enum check; intent is mandatory per shot
        if b.transition and b.transition not in TRANSITIONS:
            errs.append(f"{b.key}: transition '{b.transition}' tidak dikenal {TRANSITIONS}")
        if b.shot_type and b.shot_type not in SHOT_TYPES:
            errs.append(f"{b.key}: shot_type '{b.shot_type}' tidak dikenal {SHOT_TYPES}")
        if b.eyeline and b.eyeline not in EYELINES:
            errs.append(f"{b.key}: eyeline '{b.eyeline}' tidak dikenal {EYELINES}")
        if b.intent and b.intent not in INTENTS:
            errs.append(f"{b.key}: intent '{b.intent}' tidak dikenal {INTENTS}")
        if b.visual == "image" and not b.intent:
            no_intent.append(b.key)
        # reveal: a reveal_type other than none needs reveal_timing
        if b.reveal_type and b.reveal_type not in REVEAL_TYPES:
            errs.append(f"{b.key}: reveal_type '{b.reveal_type}' tidak dikenal {REVEAL_TYPES}")
        elif b.reveal_type and b.reveal_type != "none" and not b.reveal_timing:
            errs.append(f"{b.key}: reveal_type '{b.reveal_type}' tanpa reveal_timing")
    if no_intent:
        shown = ", ".join(no_intent[:5]) + (f" (+{len(no_intent) - 5} lagi)" if len(no_intent) > 5 else "")
        warns.append(f"{len(no_intent)} beat bergambar tanpa intent (wajib per skema §2.9): {shown}")
    # reuse: consecutive reuse and cross-location_time reuse need a recorded reason
    for pi, part in enumerate(ep.parts):
        prev_src = None
        for b in ep.part_beats(pi):
            src = b.image_from or b.key
            if b.image_from and src == prev_src and not b.reuse_reason:
                errs.append(f"{b.key}: reuse berurutan dari `{src}` tanpa reuse_reason tercatat")
            if b.image_from:
                src_beat = ep.by_key.get(src)
                if src_beat is not None:
                    lt_b, lt_s = b.location_time, src_beat.location_time
                    diff = ((lt_b.get("time") and lt_s.get("time")
                             and str(lt_b["time"]).lower() != str(lt_s["time"]).lower())
                            or (lt_b.get("location") and lt_s.get("location")
                                and str(lt_b["location"]).strip() != str(lt_s["location"]).strip()))
                    if diff and not b.reuse_reason:
                        errs.append(f"{b.key}: reuse `{src}` lintas location_time tanpa reuse_reason tercatat")
            prev_src = src
    return errs, warns


def continuity_issues(ep: Episode) -> list[str]:
    """Continuity-manifest errors: `check` fails on these (A09, plan §G P0-4)."""
    return _continuity_findings(ep)[0]


def continuity_warnings(ep: Episode) -> list[str]:
    """Continuity-manifest findings that do not fail `check` (known gaps, missing intent)."""
    return _continuity_findings(ep)[1]


def cmd_check(ep: Episode, args) -> int:
    step(f"Cek aset {ep.slug} {ep.ep}")
    need = [b for b in ep.beats if ep.needs_own_image(b)]
    missing = ep.missing_images()
    reused = [b for b in ep.beats if b.visual == "image" and b.image_from]
    print(f"  Beat  : {len(ep.beats)} total · {len(need)} gambar baru · {len(reused)} reuse · "
          f"{len(ep.beats) - len(need) - len(reused)} text_card/black")
    print(f"  Gambar: {len(need) - len(missing)}/{len(need)} ada")
    for b in missing:
        print(f"    ✗ images/{b.key}.png   ({b.scene[:70]})")
    rimg = ep.script.get("recap_image")
    if rimg and not ep.recap_image():
        print(f"    ✗ recap_image: {rimg}")
    expected = {b.key for b in need} | {k for b in ep.beats for k in b.poses}
    extra = sorted(p.name for p in ep.images.iterdir()
                   if p.is_file() and p.stem not in expected and not p.name.startswith("."))
    if extra:
        warn(f"File di images/ yang tidak dipakai: {', '.join(extra)}")

    keys = (["recap"] if ep.recap else []) + [b.key for b in ep.beats if b.text]
    have_audio = [k for k in keys if ep.audio_path(k).exists()]
    print(f"  Audio : {len(have_audio)}/{len(keys)} ada")
    names = dict.fromkeys(nm for b in need for nm, _, _ in b.chars)
    for name in names:
        rel, exists = _ref_label(ep, name)
        if not exists:
            warn(f"Referensi karakter belum ada: {rel}")
    from . import thumbs
    have_t = thumbs.existing(ep)
    print(f"  Thumb : {', '.join(f'thumbnail/{p.name}' for p in have_t.values()) or '-'}")
    for r in thumbs.SIZES:
        if r not in have_t:
            warn(f"Thumbnail {r} belum ada (download Flow 'thumb_ep{ep.number:02d}_{r}' lalu import-flow)"
                 + (" — pakai fallback `thumbnail:` di script.yaml" if r == "16x9" and ep.script.get("thumbnail") else ""))
    if len(need) > IMG_MAX:
        warn(f"{len(need)} gambar baru > {IMG_MAX} (target {IMG_MIN}–{IMG_MAX}); pakai reuse + crop")
    pose_err = pose_issues(ep) + sound_issues(ep)
    cont_err, cont_warn = _continuity_findings(ep)
    print(f"  Kontinuitas: {len(cont_err)} error · {len(cont_warn)} temuan")
    for x in format_issues(ep):
        warn(x)
    for x in cont_warn:
        warn(x)
    o_err, o_warn = outline_issues(ep.slug, ep.number)
    for x in o_warn:
        warn(x)
    for x in o_err:
        print(f"  ✗ {x}")
    for x in pose_err:
        print(f"  ✗ {x}")
    for x in cont_err:
        print(f"  ✗ {x}")
    if o_err or pose_err or cont_err:
        return 1
    if missing:
        print(f"\n  {len(missing)} gambar belum ada.")
        return 1
    ok("Semua gambar lengkap.")
    return 0
