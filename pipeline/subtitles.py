"""`subtitles`: subtitle cues from measured Whisper word times (P0-2, A06).

One shared function replaces the proportional character-count spread that
used to live in three places (`timeline.subtitle_cues`, `vertical.cues`,
`shorts`): every cue's start and end come from measured Whisper word times
for its beat, with RMS confirmation for words that follow a pause.

Why per-WAV word times (measured 7 Des 2026, b061): Whisper on the long
mix places a word up to ~0.4 s early after a silence gap (mix-small said
"berarti" at 639.94; the mix RMS onset is ~640.34), while Whisper tiny on
the clean narration WAV says the same word at 640.37 - within 0.03 s of
the RMS onset. The mix error lives in the long-form transcription, not in
the words: the mix is built by placing the WAVs sample-exact at slot
starts (`write_narration`), so per-WAV times ARE the times on the final
mix. Per-WAV transcripts are also already cached by P0-1 (`verify-tts`),
so cue generation costs ~0 extra compute, and the same function works at
`tts` time (no mix exists yet) as at build time. The function itself stays
source-agnostic: it takes word times as input, so a caller can also feed
it a mix transcript (the ep01 regression test does exactly that).

Rules (plan §A A06 + audit correction 6, Jepeng 7 Des 2026):
- Cue subtitle from measured word times on the final mix, per beat with
  audio. Proportional spread is only a per-beat fallback, and every
  fallback beat is listed in the report (which call sites write next to
  the subtitle file, for review to pick up).
- RMS confirmation for words after a pause: Whisper-after-pause error is
  up to ~0.6 s (Kemenyan Menyala figure); on clean narration gaps the
  bias is ~0.0 s (ep04 calibration). A cue start that follows a >0.5 s
  silence gap is confirmed against the audio RMS and moved to the real
  speech onset (minus a 0.05 s lead-in), never more than 0.6 s later
  than Whisper claims. The search never reaches back inside the previous
  word, so a correction cannot land before the previous word ends.
- Acceptance (§G P0-2): max cue-start offset vs RMS-confirmed speech
  onset <= 0.15 s on the regression fixtures (ep04 vertical: max 0.05 s;
  remake Part 3 residual was 0.26 s - the new criterion must beat it).
- R-C04 (V3, C04 clause 2): beats whose line also appears as a
  `text_card` are EXCLUDED from the main subtitle track; their narration
  goes on a separate accessibility track (`accessibility_cues`).
- Audit correction 6: timing is verified per final output, including
  verticals with different hooks/edits. Each output's cues are built
  from its own segments (part-relative starts for vertical parts), never
  assumed equal to the long form.
"""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

from .common import Episode, PipelineError, info, warn
from . import whisper as W

# --- timing constants (calibrated on the ep04 + ep01-remake fixtures) ---------
LEAD_S = 0.05            # cue starts this far before the confirmed onset
TAIL_S = 0.08            # cue ends this far after the last word ends
GAP_S = 0.5              # RMS confirmation only for a word after a gap this long
RMS_THRESH_DB = -40.0    # clean narration WAVs have digital-silence gaps
RMS_FLOOR_MARGIN_DB = 12.0  # relative threshold when the gap is not silent
RMS_SEARCH_BACK_S = 0.8  # how far before the claimed start to look for onset
RMS_SEARCH_FWD_S = 0.7    # how far after it (covers the 0.6 s max correction)
RMS_MAX_CORRECTION_S = 0.6  # never move a cue start more than this later
RMS_WIN_S = 0.01         # RMS window
RMS_SUSTAIN_N = 3        # onset needs this many consecutive windows above threshold
START_SEP_S = 0.10       # min separation between consecutive cue starts
END_GAP_S = 0.03         # cue end must be <= next cue start - this
MIN_DUR_S = 0.06         # min cue duration
BIAS_COMP_S = 0.10       # fixed after-gap comp for BGM part audios (retime method)


# ------------------------------------------------------------------ RMS
def rms_windows(wav: Path, t_from: float, t_to: float) -> list[tuple[float, float]]:
    """Per-10ms RMS in dBFS over [t_from, t_to] of a 16-bit PCM WAV (any
    sample rate / channel count; downmixed to mono). Reads only the
    requested window, never the whole file."""
    with wave.open(str(wav), "rb") as w:
        nch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if sw != 2:
            raise PipelineError(f"RMS butuh WAV 16-bit, dapat {sw * 8}-bit: {wav.name}")
        i0 = max(0, int(t_from * fr))
        i1 = min(n, int(t_to * fr))
        if i1 <= i0:
            return []
        w.setpos(i0)
        raw = w.readframes(i1 - i0)
    vals = struct.unpack(f"<{len(raw) // 2}h", raw)
    if nch > 1:
        vals = [sum(vals[i:i + nch]) / nch for i in range(0, len(vals) - nch + 1, nch)]
    win = max(1, int(fr * RMS_WIN_S))
    out = []
    for k in range(0, len(vals) - win + 1, win):
        seg = vals[k:k + win]
        m = sum(v * v for v in seg) / len(seg)
        db = 10 * math.log10(m / (32768.0 ** 2)) if m > 0 else -99.0
        out.append((i0 / fr + k / fr, db))
    return out


def rms_onset(wav: Path, t_from: float, t_to: float) -> float | None:
    """First time in [t_from, t_to] where the RMS rises above the speech
    threshold and STAYS there for RMS_SUSTAIN_N windows, or None if
    nothing rises. The sustain rule rejects a 1-2 window blip (e.g. the
    tail of the previous word) that is not a real speech onset. The
    threshold is the absolute -40 dBFS floor, or the window floor + 12 dB
    when the gap is not digitally silent (e.g. a mix slice with a music
    bed)."""
    wins = rms_windows(wav, t_from, t_to)
    if len(wins) < RMS_SUSTAIN_N:
        return None
    dbs = sorted(db for _, db in wins)
    floor = dbs[len(dbs) // 10]  # 10th percentile: the gap floor, not the speech
    thresh = max(RMS_THRESH_DB, floor + RMS_FLOOR_MARGIN_DB)
    for k in range(len(wins) - RMS_SUSTAIN_N + 1):
        if all(db >= thresh for _, db in wins[k:k + RMS_SUSTAIN_N]):
            return round(wins[k][0], 3)
    return None


def confirm_start(wav: Path | None, claimed: float, prev_end: float,
                  seg_start: float) -> tuple[float, float]:
    """RMS-confirm one cue start. Returns (start, correction) where
    correction = start - (claimed - LEAD_S), i.e. how far the start moved
    from the plain Whisper time. No audio, or no silence gap before the
    word, means no confirmation: the plain Whisper time (minus lead)."""
    plain = claimed - LEAD_S
    if wav is None or not wav.exists():
        return plain, 0.0
    gap = claimed - max(prev_end, seg_start)
    if gap <= GAP_S:
        return plain, 0.0
    try:
        # never search inside the previous word: the new word cannot start
        # before the previous one ends (plus a small tail margin, since a
        # Whisper end time can sit slightly before the acoustic tail ends)
        onset = rms_onset(wav, max(claimed - RMS_SEARCH_BACK_S, prev_end + 0.05),
                          claimed + RMS_SEARCH_FWD_S)
    except (OSError, ValueError, wave.Error):
        return plain, 0.0
    if onset is None:
        return plain, 0.0
    corrected = onset - LEAD_S
    corrected = min(corrected, claimed + RMS_MAX_CORRECTION_S)
    return round(corrected, 3), round(corrected - plain, 3)


# ------------------------------------------------------------------ word times
def words_for_segments(ep: Episode, segs) -> dict:
    """Per-beat Whisper words in ABSOLUTE segment time: seg.start + seg.lead
    + wav time. Transcribes each beat WAV once (`transcribe_many`, tiny,
    P0-1 cache under ep.cache/whisper) so re-runs are cache hits. Returns
    {audio Path: [(start, end, text), ...]}. Beats without audio or text
    are absent; the caller falls back to proportional for those."""
    todo = {}
    for s in segs:
        if not s.text or not s.audio_dur or s.audio is None:
            continue
        todo.setdefault(s.audio, s)
    if not todo:
        return {}
    try:
        tr = W.transcribe_many(list(todo), W.MODEL_WAV, ep.cache / "whisper")
    except PipelineError as e:
        warn(f"Subtitle terukur dilewati (Whisper tidak tersedia): {e}")
        return {}
    out = {}
    for audio, s in todo.items():
        base = s.start + s.lead
        words = tr.get(audio.stem, {}).get("words", [])
        if words:
            out[audio] = [(a + base, b + base, t) for a, b, t in words]
    return out


def _window(words: list, lo: float, hi: float) -> list:
    return [(a, b, t) for a, b, t in words if lo <= a <= hi]


def beat_word_times(seg, words) -> list | None:
    """Measured (start, end) per script word for one segment, or None for a
    proportional fallback. `words` is None (no transcript: every beat falls
    back), a flat [(a, b, text)] list in segment time, or a {audio Path:
    [...]} dict (looked up by seg.audio)."""
    if not seg.text or not seg.audio_dur:
        return None
    if words is None:
        return None
    if isinstance(words, dict):
        bw = words.get(seg.audio) or []
        t0 = seg.start + seg.lead
        return W.word_times_for_beat(seg.text.split(), bw, t0, seg.audio_dur)
    t0 = seg.start + seg.lead
    bw = _window(words, t0 - 0.3, t0 + seg.audio_dur + 0.15)
    return W.word_times_for_beat(seg.text.split(), bw, t0, seg.audio_dur)


def ranges_for_chunks(words: list[str], chunks: list[str]) -> list[tuple[int, int]]:
    """Map chunk strings (contiguous word spans of the normalised text, as
    produced by `chunk_text`) back to word-index ranges [(i, j)]."""
    ranges = []
    idx = 0
    for c in chunks:
        n = len(c.split())
        ranges.append((idx, idx + n))
        idx += n
    if idx != len(words):
        raise PipelineError(
            f"chunk_text tidak mencakup semua kata ({idx} dari {len(words)})")
    return ranges


# ------------------------------------------------------------------ cue building
def ranges_to_cues(script_words: list[str], wtimes: list | None,
                   ranges: list[tuple[int, int]], texts: list[str] | None,
                   *, audio: Path | None = None, audio_origin: float = 0.0,
                   wav_for_time=None, seg_start: float,
                   audio_dur: float, slot_end: float,
                   confirm: str = "rms") -> list[tuple[float, float, str]]:
    """Convert word-index ranges to [(start, end, text)] with measured times.
    `wtimes` is None for a proportional fallback (spread by character
    length over audio_dur, the old behaviour). How a cue start is
    confirmed (`confirm`):
    - "rms": against the audio that contains the word (see `wav_for_time`
      / `audio`); the Whisper-after-pause error is measured, not assumed.
      For clean narration WAVs (per-WAV path).
    - "bias": a fixed +0.10 s after a >0.5 s silence gap, the ep04
      retime method for part audios, whose music bed makes RMS
      confirmation unreliable.
    - "none": plain Whisper times minus LEAD. For the final mix, whose
      small-model times are already accurate (the ep01 assembly method);
      RMS-confirming a BGM mix over-corrects (p90 0.6 s).
    `wav_for_time(t)` returns (wav Path, origin) for an absolute time t
    (a spillover word may live in the next beat's WAV). Without it,
    `audio`/`audio_origin` give one fixed file (origin 0.0 for a mix,
    seg_start for a per-beat WAV: the WAV's clock starts at the segment
    start, so absolute times must be shifted down before the RMS read)."""
    cues = []
    if wtimes is None:
        total = sum(len(" ".join(script_words[i:j])) for i, j in ranges) or 1
        t = seg_start
        for k, (i, j) in enumerate(ranges):
            txt = texts[k] if texts is not None else " ".join(script_words[i:j])
            d = audio_dur * len(txt) / total
            cues.append((round(max(0.0, t - LEAD_S), 3), round(t + d, 3), txt))
            t += d
        return cues
    prev_end = seg_start
    for k, (i, j) in enumerate(ranges):
        txt = texts[k] if texts is not None else " ".join(script_words[i:j])
        t0, _ = wtimes[i]
        t1 = wtimes[j - 1][1] + TAIL_S
        if confirm == "rms":
            if wav_for_time is not None:
                wav, origin = wav_for_time(t0)
            else:
                wav, origin = audio, audio_origin
            start, _ = confirm_start(wav, t0 - origin, prev_end - origin,
                                      seg_start - origin)
            start += origin
        elif confirm == "bias":
            gap = t0 - max(prev_end, seg_start)
            start = t0 + (BIAS_COMP_S if gap > GAP_S else 0.0) - LEAD_S
        else:  # "none": plain Whisper times
            start = t0 - LEAD_S
        cues.append((round(start, 3), round(min(t1, slot_end), 3), txt))
        prev_end = wtimes[j - 1][1]
    return cues


def enforce_order(cues: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Force strictly increasing starts (min separation 0.10 s), ends capped
    at the next start - 0.03 s, min duration 0.06 s. Same rules as the
    ep04 retiming script."""
    cues = sorted(cues)
    out = []
    for a, b, t in cues:
        a = max(0.0, a)  # a cue cannot start before the file (part-relative starts begin at 0)
        if out and a < out[-1][0] + START_SEP_S:
            a = round(out[-1][0] + START_SEP_S, 3)
        out.append([a, b, t])
    for i in range(len(out) - 1):
        cap = out[i + 1][0] - END_GAP_S
        if out[i][1] > cap:
            out[i][1] = round(cap, 3)
    for c in out:
        if c[1] < c[0] + MIN_DUR_S:
            c[1] = round(c[0] + MIN_DUR_S, 3)
    return [(a, b, t) for a, b, t in out]


def align_segments(segs, words) -> dict:
    """Measured per-script-word times for every segment, aligned
    SEQUENTIALLY (the ep04 retime method, per segment).

    Segments are processed in time order; each aligns its script words
    against the Whisper words near its own span
    ([start - 0.5, start + audio_dur + SPILL_S], SPILL_S = 3 s). No
    words are consumed across segments: the window alone bounds each
    alignment (a consumption pointer cascades one bad segment's error
    into all later ones). The spill margin is what makes spillover
    work: a TTS WAV often starts with the previous beat's tail
    ("Menyebut namaku, Bayu." at the head of ep04 b163) or repeats the
    previous sentence, and those words sit just past the previous
    segment's end. The window is what keeps repeats apart: the same
    text spoken twice (ep01 b061's letter, re-read in Part 4) can only
    match the occurrence near its own segment, never the other one
    7 s away, and the anchor scan is script-first, so a repeated word
    anchors to its first occurrence in the window.
    Returns {seg key: wtimes list or None}. A segment with no
    transcript evidence at all (no words for its WAV, or no flat words
    inside its window) falls back to proportional: its script words
    must not steal whisper words from a neighbouring beat.
    `words` is a flat [(a, b, text)] list (mix / part audio) or an
    {audio Path: [...]} dict (per-WAV, see `words_for_segments`)."""
    usable = [s for s in segs if s.text and s.audio_dur]
    out = {_key(s): None for s in usable}
    if not usable or words is None:
        return out
    if isinstance(words, dict):
        flat = [w for ws in words.values() for w in ws]
    else:
        flat = list(words)
    flat.sort(key=lambda w: w[0])
    if not flat:
        return out
    for s in usable:
        t0 = s.start + s.lead
        lo = t0 - SPILL_S  # narration can start before its slot too
        # (ep04 b177 "Kupanggil" is spoken 1.4 s before its slot start)
        hi = t0 + s.audio_dur + SPILL_S
        cand = [w for w in flat if lo <= w[0] <= hi]
        if not cand:
            continue
        wt = W.word_times_for_beat(s.text.split(), cand, t0, s.audio_dur)
        if wt is not None:
            # Guard: the wide spill window must not let a segment with
            # no words of its own steal the previous segment's words.
            # At least one timed word must fall inside the core span
            # (a 0.5 s spill allowance either side); otherwise the
            # segment falls back to proportional.
            core_lo, core_hi = t0 - 0.5, t0 + s.audio_dur + 0.5
            if not any(core_lo <= a <= core_hi for a, _b in wt):
                wt = None
        out[_key(s)] = wt
    return out


# How far past a segment's narration end its words may still be found
# (spillover into the next WAV's head). 3 s covers the ep04 cases
# (b162 "Bayu." 1.8 s past its slot) without reaching a repeated
# reading 7 s later (ep01 b061's letter, re-read in Part 4).
SPILL_S = 3.0


def _key(s):
    return s.beat.key if s.beat is not None else (s.audio.stem if s.audio else "?")


def measured_cues(segs, words, chunker, *, audio=None, confirm="rms"):
    """Build [(start, end, text)] cues with measured Whisper times.

    - `segs`: timeline Segments with text + audio_dur (any kind; the
      caller filters text_card beats out of the main track).
    - `words`: flat [(a, b, text)] in segment time, or {audio Path: [...]}
      in absolute time (see `words_for_segments`).
    - `chunker`: fn(script_words) -> ([(i, j)] ranges, [text] per range).
      The chunker owns the text grouping (SRT char chunks, ASS 2-line DP,
      ...); this function owns the timing.
    - `audio`: {audio Path: wav Path} for RMS confirmation, or a single
      wav Path used for every segment (a mix, absolute timebase). None
      with a per-beat words dict confirms against the WAV that actually
      contains the word's time (a spillover word may live in the next
      beat's WAV); None with flat words skips confirmation.
    - `confirm`: "rms" (measure the onset; clean narration WAVs),
      "bias" (fixed +0.10 s after a >0.5 s gap; BGM part audios, the
      ep04 retime method), "none" (plain Whisper times; final mix, the
      ep01 assembly method). See `ranges_to_cues`.
    Word times come from a per-segment alignment with a spill window
    (see `align_segments`), not per-beat windows, so spillover words
    land on the script word they match regardless of beat boundaries.
    Returns (cues, report): report = {"timed": [beat keys],
    "fallback": [beat keys], "total": n, "pct": float,
    "corrections": {beat key: seconds}}."""
    cues = []
    timed, fallback, corrections = [], [], {}
    aligned = align_segments(segs, words)
    # WAV lookup by absolute time, for RMS confirmation: the WAV whose
    # [start + lead, start + lead + audio_dur] span contains the word.
    spans = []
    for s in segs:
        if s.text and s.audio_dur and s.audio is not None:
            wav = audio.get(s.audio) if isinstance(audio, dict) else s.audio
            spans.append((s.start + s.lead, s.start + s.lead + s.audio_dur,
                          wav))

    def wav_for_time(t):
        if isinstance(audio, Path):
            return audio, 0.0  # a mix: absolute timebase
        for lo, hi, wav in spans:
            if lo - 0.3 <= t < hi + 0.15 and wav is not None:
                return wav, lo
        return None, 0.0

    for s in segs:
        if not s.text or not s.audio_dur:
            continue
        key = _key(s)
        script_words = s.text.split()
        wtimes = aligned.get(key)
        ranges, texts = chunker(script_words)
        seg_cues = ranges_to_cues(script_words, wtimes, ranges, texts,
                                  wav_for_time=wav_for_time,
                                  seg_start=s.start + s.lead,
                                  audio_dur=s.audio_dur,
                                  slot_end=s.start + s.slot,
                                  confirm=confirm)
        if wtimes is not None:
            timed.append(key)
            # RMS corrections, per cue: how far its start moved from the
            # plain Whisper time. Record the largest move for the beat.
            best = 0.0
            for k, (i, _j) in enumerate(ranges):
                plain = wtimes[i][0] - LEAD_S
                corr = seg_cues[k][0] - plain
                if abs(corr) > abs(best):
                    best = corr
            if abs(best) > 0.005:
                corrections[key] = round(best, 3)
        else:
            fallback.append(key)
        cues.extend(seg_cues)
    cues = enforce_order(cues)
    total = len(timed) + len(fallback)
    report = {"timed": timed, "fallback": fallback, "total": total,
              "pct": (100.0 * len(timed) / total) if total else 100.0,
              "corrections": corrections}
    return cues, report


def write_report_sidecar(out: Path, report: dict) -> Path:
    """Machine-readable fallback record next to a subtitle file, for review
    to pick up (plan §G P0-2: proportional fallback must be listed)."""
    sidecar = out.with_name(out.stem + ".subtitles.json")
    sidecar.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return sidecar


def log_report(report: dict, label: str) -> None:
    """One-line summary of a cue build: how many beats were Whisper-timed,
    which fell back to proportional (these need review before publish)."""
    info(f"Subtitle {label}: {len(report['timed'])}/{report['total']} beat "
         f"Whisper-timed ({report['pct']:.0f}%)")
    if report["fallback"]:
        warn(f"Subtitle {label}: fallback proporsional (perlu review): "
             f"{', '.join(report['fallback'])}")
    if report["corrections"]:
        info(f"Subtitle {label}: koreksi RMS: "
             + ", ".join(f"{k} {v:+.2f}s" for k, v in report["corrections"].items()))
