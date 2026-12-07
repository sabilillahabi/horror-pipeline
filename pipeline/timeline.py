"""Timeline (segment timings), padded narration track and SRT generation."""
from __future__ import annotations

import re
import wave
from dataclasses import dataclass
from pathlib import Path

from .common import (SAMPLE_RATE, Beat, Episode, PipelineError, fmt_ts, probe_duration,
                     quantize, roman)


@dataclass
class Segment:
    kind: str                 # recap | card | beat | intro | outro
    slot: float               # seconds this segment occupies on the timeline
    audio: Path | None = None
    audio_dur: float = 0.0
    beat: Beat | None = None
    text: str = ""            # spoken text (for subtitles)
    card: dict | None = None  # chapter card info
    start: float = 0.0
    chapter: int | None = None
    lead: float = 0.0         # silence before the audio starts within the slot


STRUCTURE_DEFAULTS = {"intro": True, "chapter_cards": True, "cold_open": 0.0}


def structure(ep: Episode) -> dict:
    """Episode layout: built-in defaults ← channels/<slug>.yaml `structure:` ← story.yaml `structure:`."""
    out = dict(STRUCTURE_DEFAULTS)
    slug = ep.story.get("channel")
    if slug:
        from .channel import Channel
        out.update(Channel(str(slug)).cfg.get("structure") or {})
    out.update(ep.story.get("structure") or {})
    return out


def build_timeline(ep: Episode, beats: list[Beat] | None = None, recap: bool = True,
                   cards: bool = True, final_hold: float | None = None,
                   require_audio: bool = True) -> list[Segment]:
    r = ep.render
    fps = int(r["fps"])
    segs: list[Segment] = []
    missing = []
    cards = cards and structure(ep)["chapter_cards"]

    def audio_of(key: str, text: str):
        if not text:
            return None, 0.0
        p = ep.audio_path(key)
        if not p.exists():
            missing.append(key)
            return None, 0.0
        return p, probe_duration(p)

    full = beats is None
    if full and recap and ep.recap:
        p, d = audio_of("recap", ep.recap)
        segs.append(Segment("recap", quantize(d + r["recap_pause"], fps), p, d, text=ep.recap))

    beat_list = ep.beats if full else beats
    last_in_chapter = {}
    for b in ep.beats:          # the cliffhanger (not a trailing long_only card) gets the part-end pause
        if not b.long_only or b.chapter not in last_in_chapter:
            last_in_chapter[b.chapter] = b.key
    current_ch = None
    for i, b in enumerate(beat_list):
        if full and cards and b.chapter != current_ch:
            ch = ep.chapters[b.chapter]
            segs.append(Segment("card", quantize(r["chapter_card"], fps), chapter=b.chapter, card={
                "top": f"EPISODE {ep.number}  ·  BAB {roman(b.chapter + 1)}",
                "title": ch["title"],
            }))
        current_ch = b.chapter
        p, d = audio_of(b.key, b.text)
        pause = pause_for(ep, b, last_in_chapter.get(b.chapter) == b.key)
        if not full and final_hold is not None and i == len(beat_list) - 1:
            pause = max(pause, final_hold)
        slot = max(d + pause, b.min_duration or 0.0, 0.5)
        if b.visual == "black":  # black screen: max_black, or just the line if it is longer
            slot = min(slot, max(float(r["max_black"]), d + 0.15))
        segs.append(Segment("beat", quantize(slot, fps), p, d, beat=b, text=b.text,
                            chapter=b.chapter))

    if missing and require_audio:
        shown = ", ".join(missing[:8]) + (" ..." if len(missing) > 8 else "")
        raise PipelineError(f"Audio belum ada untuk: {shown}\n  Jalankan dulu: tts {ep.slug} {ep.ep}")
    t = 0.0
    for s in segs:
        s.start = t
        t += s.slot
    return segs


def pause_for(ep: Episode, b: Beat, part_end: bool) -> float:
    """Pace rule: pause_after ≤ max_pause (0.6 s); a part's last beat (its cliffhanger) gets cliff_pause
    (1.0 s), which is also its cap. A `long_only` closing card after the cliffhanger keeps the cliffhanger's
    pause on the cliffhanger itself."""
    r = ep.render
    cap = float(r["cliff_pause"]) if part_end else float(r["max_pause"])
    if b.pause_after is not None:
        return min(float(b.pause_after), cap)
    part_default = ep.parts[b.chapter].get("pause_after") if b.chapter < len(ep.parts) else None
    default = float(part_default) if part_default is not None else float(r["pause_after"])
    return float(r["cliff_pause"]) if part_end else min(default, cap)


def cliffhanger(ep: Episode, part: int) -> Beat | None:
    """The beat a part ends on: its last beat that is not long_only."""
    bs = [b for b in ep.part_beats(part) if not b.long_only]
    return bs[-1] if bs else None


def total_duration(segs: list[Segment]) -> float:
    return sum(s.slot for s in segs)


# ---------------------------------------------------------------- narration track
def write_narration(segs: list[Segment], out: Path) -> None:
    """Concatenate per-segment audio padded with silence to each slot (sample exact)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        for s in segs:
            n_slot = int(round(s.slot * SAMPLE_RATE))
            data = b"\x00\x00" * int(round(s.lead * SAMPLE_RATE))
            if s.audio:
                with wave.open(str(s.audio), "rb") as a:
                    if (a.getnchannels(), a.getsampwidth(), a.getframerate()) != (1, 2, SAMPLE_RATE):
                        raise PipelineError(f"Format audio tak terduga: {s.audio} (jalankan tts --force)")
                    data += a.readframes(max(0, min(a.getnframes(), n_slot - len(data) // 2)))
            w.writeframes(data + b"\x00\x00" * (n_slot - len(data) // 2))


# ---------------------------------------------------------------- subtitles
def chunk_text(text: str, max_chars: int = 84) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    pieces = []
    for sent in re.split(r"(?<=[.!?…])\s+", text):
        if len(sent) <= max_chars:
            pieces.append(sent)
            continue
        for part in re.split(r"(?<=[,;:—])\s+", sent):
            if len(part) <= max_chars:
                pieces.append(part)
                continue
            cur = ""
            for word in part.split(" "):
                if cur and len(cur) + 1 + len(word) > max_chars:
                    pieces.append(cur)
                    cur = word
                else:
                    cur = f"{cur} {word}".strip()
            if cur:
                pieces.append(cur)
    merged: list[str] = []
    for p in pieces:
        if merged and len(merged[-1]) + 1 + len(p) <= max_chars * 0.75:
            merged[-1] = f"{merged[-1]} {p}"
        else:
            merged.append(p)
    return merged


def wrap_lines(text: str, width: int = 42) -> str:
    if len(text) <= width:
        return text
    words = text.split(" ")
    best, best_diff = text, 10**9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if diff < best_diff:
            best, best_diff = f"{a}\n{b}", diff
    return best


def _is_text_card(s: Segment) -> bool:
    return s.beat is not None and s.beat.visual == "text_card"


def _srt_chunker(script_words: list[str], max_chars: int):
    """Chunker for the shared measured-cue builder: SRT text grouping
    (`chunk_text`) as word-index ranges + the chunk strings themselves."""
    from .subtitles import ranges_for_chunks
    chunks = chunk_text(" ".join(script_words), max_chars)
    return ranges_for_chunks(script_words, chunks), chunks


def _proportional(segs: list[Segment], max_chars: int = 84):
    """The old proportional spread, kept only as the per-beat fallback when
    no Whisper transcript is available (every beat is then a fallback).
    Delegates to the shared builder with words=None."""
    from .subtitles import measured_cues
    chunker = lambda sw: _srt_chunker(sw, max_chars)
    return measured_cues(segs, None, chunker)


def subtitle_cues_report(segs: list[Segment], ep: Episode | None = None,
                         max_chars: int = 84):
    """Main-track cues + report. With `ep`, times come from measured
    Whisper word times per beat (P0-2/A06); without one, every beat falls
    back to proportional spread. `text_card` beats are excluded (R-C04);
    see `accessibility_cues_report` for their track."""
    from .subtitles import measured_cues, words_for_segments
    main = [s for s in segs if not _is_text_card(s)]
    if ep is None:
        return _proportional(main, max_chars)
    words = words_for_segments(ep, main)
    chunker = lambda sw: _srt_chunker(sw, max_chars)
    return measured_cues(main, words, chunker)


def subtitle_cues(segs: list[Segment], ep: Episode | None = None,
                  max_chars: int = 84) -> list[tuple[float, float, str]]:
    return subtitle_cues_report(segs, ep, max_chars)[0]


def accessibility_cues_report(segs: list[Segment], ep: Episode | None = None,
                              max_chars: int = 84):
    """Accessibility track (R-C04): narration of `text_card` beats only,
    timed the same way as the main track. Empty when the episode has no
    text cards."""
    from .subtitles import measured_cues, words_for_segments
    cards = [s for s in segs if _is_text_card(s)]
    if not cards:
        return [], {"timed": [], "fallback": [], "total": 0,
                    "pct": 100.0, "corrections": {}}
    if ep is None:
        return _proportional(cards, max_chars)
    words = words_for_segments(ep, cards)
    chunker = lambda sw: _srt_chunker(sw, max_chars)
    return measured_cues(cards, words, chunker)


def accessibility_cues(segs: list[Segment], ep: Episode | None = None,
                       max_chars: int = 84) -> list[tuple[float, float, str]]:
    return accessibility_cues_report(segs, ep, max_chars)[0]


def write_srt(segs: list[Segment], out: Path, ep: Episode | None = None) -> None:
    from .subtitles import log_report, write_report_sidecar
    cues, report = subtitle_cues_report(segs, ep)
    lines = []
    for i, (a, b, text) in enumerate(cues, 1):
        lines += [str(i), f"{fmt_ts(a, True)} --> {fmt_ts(b, True)}", wrap_lines(text), ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    log_report(report, out.name)
    write_report_sidecar(out, report)
    acc_cues, acc_report = accessibility_cues_report(segs, ep)
    if acc_cues:
        acc_out = out.with_name(out.stem + ".accessibility.srt")
        lines = []
        for i, (a, b, text) in enumerate(acc_cues, 1):
            lines += [str(i), f"{fmt_ts(a, True)} --> {fmt_ts(b, True)}", wrap_lines(text), ""]
        acc_out.write_text("\n".join(lines), encoding="utf-8")
        log_report(acc_report, acc_out.name)
        write_report_sidecar(acc_out, acc_report)


def write_description(ep: Episode, segs: list[Segment], out: Path) -> None:
    """YouTube description draft with chapter timestamps (first must be 00:00)."""
    lines = [f"{ep.story.get('title', ep.slug)} — Episode {ep.number}: {ep.title}", ""]
    stamps = []
    if any(s.kind == "recap" for s in segs):
        stamps.append((0.0, "Sebelumnya..."))
    # chapter starts come from the data (first beat of each chapter), with or without title cards
    seen = set()
    for s in segs:
        if s.kind in ("card", "beat") and s.chapter is not None and s.chapter not in seen:
            seen.add(s.chapter)
            label = "Part" if getattr(ep, "uses_parts", False) else "Bab"
            stamps.append((s.start, f"{label} {s.chapter + 1}: {ep.chapters[s.chapter]['title']}"))
    if stamps:
        stamps[0] = (0.0, stamps[0][1])
        lines += [f"{fmt_ts(t)} {name}" for t, name in stamps]
    tag = ep.story.get("hashtag")
    if tag:
        lines += ["", " ".join(t if t.startswith("#") else f"#{t}" for t in str(tag).split())]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
