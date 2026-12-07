"""`whisper`: Whisper transcription + narration-integrity check (P0-1, V3).

Shared Whisper step for the V3 backlog: P0-1 (this module) verifies every
narration WAV against the approved script before lock, and P0-2 reuses
`word_times_for_beat` for subtitle timing from measured word times.

Why this exists (assessment §3.4, C08): Gemini TTS produced a false start in
`b026b.wav` ("Di sekelilingnya ada puluhan makam tua. Batu n-" then the line
restarts) and no existing check could see it - `review.py` has no transcript
comparison and `gemini_tts.split_points()` checks only duration ratios.
`tts.locked: true` then froze the defective take in place.

Rules (plan §A A07 + audit correction 2, Jepeng 7 Des 2026):
- Every narration WAV is transcribed (Whisper) and compared with its script
  line BEFORE lock. Flagged: false start, repeated phrase inside one take,
  word-count ratio outside 0.6-1.6, missing/extra words vs the script.
- The ratio is NOT the only indicator: content is validated too. An
  ambiguous Whisper transcript is flagged for human review, never auto-passed.
- A flagged WAV FAILS the build (non-zero exit), not a warning, and must
  never be locked: `tts.locked` must not skip a flagged WAV (see
  `gemini_tts._run` + `flagged_keys` below).
- Two-stage transcription (measured on the F2 fixtures, 7 Des 2026): tiny is
  the screener, small the content arbiter. Tiny hears the b026b false start
  (repeated opening fragment) that small smooths away into one clean line,
  so tiny alone decides repetition / false start. But tiny mangles Javanese
  lines (b011/b025/b057) and slurred Indonesian (b037), so a content or
  ambiguity flag from tiny is confirmed with small before it fails the build;
  if small hears the script correctly, the flag is cleared with a recorded
  `tiny_flag_cleared` note. Small transcriptions run only for flagged WAVs,
  so the extra cost is small.
- The script legitimately repeats a phrase across DIFFERENT beats (e.g.
  "di sekelilingnya" in b003 and b026b) - that is not a defect. Only
  repetition INSIDE one WAV is checked. The check is per WAV, never
  cross-beat.

Statuses per WAV:
- PASS: no finding.
- FAIL: false start, repeated phrase, ratio out of band, or missing/extra
  words above CONTENT_FAIL_WORDS / CONTENT_FAIL_FRAC while the character
  similarity to the script is below CHAR_SIM_CONTENT (the take's content is
  genuinely wrong). Blocks the build.
- NEEDS_REVIEW: ambiguous transcript (empty, or unalignable to the script:
  under 50% anchored words AND word counts differ AND character similarity
  under CHAR_SIM_ALIGN). Blocks the build until a human decides. Never
  auto-passed.
- Small missing/extra drift at high character similarity is reported as a
  NOTE, not a block: Whisper (tiny) mis-hears and splits Indonesian words
  regularly ("tujuh" -> "tu juh", "beringin" -> "beri ngin"), so a few
  word-level diffs on an otherwise identical line are most likely
  transcription noise, not a bad take. The words are listed in the report so
  a human can spot-check them.

Human decision (recorded, not silent): a beat reviewed by a human and found
clean despite a flag carries `narration_ok: true` (optionally with
`narration_note: "..."`) in script.yaml. `verify_wav` then reports PASS with
`accepted: true` and the note. There is no other override path.

Whisper itself: the CLI from the workspace venv
(`~/workspace/claude-project/.venv/bin/whisper`, override with
`HORROR_WHISPER_BIN`). Transcripts are cached under `ep.cache/whisper/`
keyed by (wav mtime + size + model), so re-runs are cheap. Per-WAV checks
use model "tiny" (fast, proven on b026b); mix alignment uses "small".
"""
from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import wave
from pathlib import Path

from .common import Episode, PipelineError, fmt_ts, info, ok, step

# --- thresholds (V3 §A A07; audit correction 2) --------------------------------
RATIO_LOW, RATIO_HIGH = 0.6, 1.6
# Missing/extra words above this count (and above this fraction of the script)
# mean the take's content is wrong, not a Whisper mis-hear.
CONTENT_FAIL_WORDS = 3
CONTENT_FAIL_FRAC = 0.15
# Repeated n-gram of this length or more inside one take = repetition defect.
REPEAT_MIN_N = 3
# Whisper model per job. Per-WAV checks use "tiny": on the F4 fixture it hears
# the b026b false start (repeated opening fragment) while "small" smooths the
# fragment away into one clean line and MISSES the defect (measured 7 Des 2026:
# tiny b026b -> repetition FAIL; small b026b -> PASS, char_sim 0.992). Tiny is
# also ~5x faster in batch (54 s vs 4m37 s for 5 files).
MODEL_WAV, MODEL_MIX = "tiny", "small"
# Fraction of script words that must be anchored for a transcript to be alignable.
ANCHOR_MIN_FRAC = 0.5
# Character-level similarity (joined heard text vs script) at or above which a
# transcript counts as the same content despite word-level mis-hears (tiny
# splits compounds: "tujuh" -> "tu juh", "beringin" -> "beri ngin").
# Calibrated on the F2 fixtures: clean tiny transcripts score 0.82-0.93.
CHAR_SIM_ALIGN = 0.6
# At or above this similarity, word-level missing/extra counts are treated as
# Whisper mis-hear noise (notes), not content errors: the take says the right
# thing, the transcriber just spells it differently.
CHAR_SIM_CONTENT = 0.8

VENV_WHISPER = Path.home() / "workspace" / "claude-project" / ".venv" / "bin" / "whisper"


def whisper_bin() -> Path:
    """Whisper CLI: $HORROR_WHISPER_BIN, else the workspace venv binary."""
    p = Path(os.environ.get("HORROR_WHISPER_BIN") or VENV_WHISPER)
    if not p.exists():
        raise PipelineError(
            "Whisper tidak ditemukan. P0-1 butuh Whisper CLI di venv workspace:\n"
            f"  {VENV_WHISPER}\n"
            "atau set HORROR_WHISPER_BIN ke binary whisper yang ada.")
    return p


def norm_word(w: str) -> str:
    """Normalised word for comparison: lowercase, punctuation stripped."""
    return re.sub(r"[^\w']", "", w.lower().strip())


def _word_sim(a: str, b: str) -> float:
    """String similarity 0..1 for one alignment step (retime method).
    Exact match 1.0, substring 0.9 scaled by the length ratio (a short
    script word that merely occurs inside a long merged whisper word,
    e.g. "tiga" in "koputartiga", must not outscore the real 2-1 merge
    of both script words against that whisper word), else
    SequenceMatcher ratio."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if a in b or b in a:
        return 0.9 * min(len(a), len(b)) / max(len(a), len(b))
    if min(len(a), len(b)) <= 2:
        # A 1-2 letter word shares a letter with almost anything
        # ("di" vs "ada" scores 0.4 on SequenceMatcher ratio), so a
        # coincidental single-letter overlap must not outscore a real
        # substring match elsewhere. Exact or substring only.
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def _align_run(s_words, w_words):
    """DP-align a run of script words to whisper words. Allows 1-1,
    2-script-to-1-whisper (merge), 1-script-to-2-whisper (split) and
    SKIPPING a whisper word (spillover from the previous beat, a false
    start, a hallucinated extra word). A skip costs nothing: the DP
    maximises total similarity, so it skips a word only when matching
    it would block a better match. Returns a list of (script idxs,
    whisper idxs) pairs covering every script word, or None when the
    run cannot be covered (Whisper heard fewer words than the script
    has, e.g. a dropped word). Ported from the ep04 retime script
    (proven: all 279 cues aligned, max 0.05s offset), plus skips."""
    m, n = len(s_words), len(w_words)
    NEG = -1e9
    dp = [[NEG] * (n + 1) for _ in range(m + 1)]
    bt = [[None] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0
    for i in range(m + 1):
        for j in range(n + 1):
            if dp[i][j] == NEG:
                continue
            if i < m and j < n:
                sc = dp[i][j] + _word_sim(s_words[i], w_words[j])
                if sc > dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = sc
                    bt[i + 1][j + 1] = ("11", i, j)
            if i + 1 < m and j < n:
                sc = dp[i][j] + _word_sim(s_words[i] + s_words[i + 1], w_words[j])
                if sc > dp[i + 2][j + 1]:
                    dp[i + 2][j + 1] = sc
                    bt[i + 2][j + 1] = ("21", i, j)
            if i < m and j + 1 < n:
                sc = dp[i][j] + _word_sim(s_words[i], w_words[j] + w_words[j + 1])
                if sc > dp[i + 1][j + 2]:
                    dp[i + 1][j + 2] = sc
                    bt[i + 1][j + 2] = ("12", i, j)
            # skip one whisper word (spillover / false start / extra)
            if j < n and dp[i][j] > dp[i][j + 1]:
                dp[i][j + 1] = dp[i][j]
                bt[i][j + 1] = ("SK", i, j)
    if dp[m][n] == NEG:
        return None
    pairs = []
    i, j = m, n
    while (i, j) != (0, 0):
        kind, pi, pj = bt[i][j]
        if kind == "11":
            pairs.append(((pi,), (pj,)))
        elif kind == "21":
            pairs.append(((pi, pi + 1), (pj,)))
        elif kind == "12":
            pairs.append(((pi,), (pj, pj + 1)))
        # "SK" emits no pair: the whisper word is skipped
        i, j = pi, pj
    pairs.reverse()
    return pairs


def _pairs_sim(pairs, s_words, w_words):
    """Total similarity of DP pairs (for the weak-match guard). A 1-1
    pair scores _word_sim of the two words; a 1-2 pair scores the
    script word against the two whisper words joined; a 2-1 pair scores
    the two script words joined against the whisper word."""
    total = 0.0
    for s_idxs, w_idxs in pairs:
        if len(s_idxs) == 1 and len(w_idxs) == 1:
            total += _word_sim(s_words[s_idxs[0]], w_words[w_idxs[0]])
        elif len(s_idxs) == 1 and len(w_idxs) == 2:
            total += _word_sim(s_words[s_idxs[0]],
                               w_words[w_idxs[0]] + w_words[w_idxs[1]])
        else:
            total += _word_sim(s_words[s_idxs[0]] + s_words[s_idxs[1]],
                               w_words[w_idxs[0]])
    return total


def _assign_pairs(times, pairs, bw, script_words):
    """Fill `times` from DP pairs. 1-1 takes the whisper word's span;
    1-2 (split) spans both whisper words; 2-1 (merge) splits the one
    whisper span proportionally by character length."""
    for s_idxs, w_idxs in pairs:
        if len(s_idxs) == 1 and len(w_idxs) == 1:
            wi = w_idxs[0]
            times[s_idxs[0]] = (bw[wi][0], bw[wi][1])
        elif len(s_idxs) == 1 and len(w_idxs) == 2:
            w0, w1 = w_idxs
            times[s_idxs[0]] = (bw[w0][0], bw[w1][1])
        else:  # 2 script -> 1 whisper: split by char length
            wi = w_idxs[0]
            ws, we = bw[wi][0], bw[wi][1]
            l0 = max(1, len(script_words[s_idxs[0]]))
            l1 = max(1, len(script_words[s_idxs[1]]))
            mid = ws + (we - ws) * l0 / (l0 + l1)
            times[s_idxs[0]] = (ws, mid)
            times[s_idxs[1]] = (mid, we)


def anchor_indices(script_words, bw):
    """{script idx: whisper idx} exact-normalised SequenceMatcher anchors.
    Same scan as `word_times_for_beat` (script first: a TTS WAV often
    starts with a spillover of the previous beat's tail, and with
    a=script the beat's own first word wins the tie). Factored out so
    `align_segments` can claim the whisper words a segment's anchors
    matched, keeping the next segment from reusing them."""
    sw = [norm_word(w) for w in script_words]
    ww = [norm_word(t) for _, _, t in bw]
    sm = difflib.SequenceMatcher(None, sw, ww, autojunk=False)
    anchors = {}
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                anchors[i1 + k] = j1 + k
    return anchors


def word_times_for_beat(script_words, bw, start, audio_dur):
    """Per-script-word (start, end) times from Whisper words `bw` [(a, b, text)].
    Returns a list parallel to script_words, or None for a full proportional fallback.
    Ported from the ep01-remake assembly script (proven: 288 cues, 96/98 beats),
    extended with the ep04 retime DP (proven: 279 cues, max 0.05s offset).
    Method: (1) exact-normalised SequenceMatcher anchors; (2) if anchors cover
    >=50%, assign anchor times and DP-align each unanchored run between
    neighbouring anchors (a run often spans a real pause, where plain
    interpolation would land mid-silence); edge runs (before the first
    anchor / after the last) are interpolated from the nearest anchor
    by the beat's mean word duration, never DP-aligned, because the DP's
    window is unbounded on the open side and reaches back to a distant
    false start; (3) else positional pairing when the counts match
    (Whisper often mis-transcribes Indonesian words but keeps order and
    count); (4) else DP-align the whole beat, which handles Whisper
    splitting compounds ("tujuh" -> "tu juh") and mangling Javanese
    names; (5) else None."""
    sw = [norm_word(w) for w in script_words]
    ww = [norm_word(t) for _, _, t in bw]
    # NOTE: argument order matters. SequenceMatcher scans `a` first when
    # breaking ties between equal-length matches, and a TTS WAV often
    # starts with a spillover of the previous beat's tail (e.g. b163/b168
    # in ep04). With a=script, the beat's own first word wins the tie
    # over the spillover word; with a=whisper the spillover word (earlier
    # in the whisper list) would steal the anchor. Same order as the
    # ep04 retime script.
    anchors = anchor_indices(script_words, bw)
    if anchors:
        # Repair: an anchor stolen from the previous beat's tail. The
        # spill window reaches 3 s before the segment, so when the
        # previous beat ends with the same word the beat starts with
        # (ep04 P4 b204 "Sejak" <- b203's "...sejak kapan semua ini."),
        # the exact-match scan anchors the script word to the earlier
        # occurrence. If that anchor's whisper word ends before the
        # segment's core span (start - 0.5 s) while the same word
        # occurs again inside the span, reassign to the first later
        # occurrence, keeping anchors monotonic. A word spoken early
        # as genuine spillover is untouched: it has no later duplicate
        # to steal from (ep04 b177 "Kupanggil").
        ordered = sorted(anchors)
        for pos, j in enumerate(ordered):
            i = anchors[j]
            if bw[i][1] > start - 0.5:
                continue
            nxt = anchors[ordered[pos + 1]] if pos + 1 < len(ordered) else len(bw)
            prv = anchors[ordered[pos - 1]] if pos > 0 else -1
            for k in range(i + 1, nxt):
                if (ww[k] == sw[j] and bw[k][0] >= start - 0.5
                        and k > prv):
                    anchors[j] = k
                    break
    n = len(script_words)
    times = [None] * n
    if len(anchors) >= ANCHOR_MIN_FRAC * n and anchors:
        for j, i in anchors.items():
            times[j] = (bw[i][0], bw[i][1])
        # DP-align each unanchored run between neighbouring anchors.
        known = sorted(anchors)
        runs = []
        prev = -1
        for k in known + [n]:
            if k > prev + 1:
                runs.append((prev + 1, k))
            prev = k
        for a, b in runs:
            if a == 0 or b == n:
                # Edge run (before the first anchor / after the last):
                # try a BOUNDED DP first, fall back to interpolation.
                # The DP handles a script word Whisper split or merged
                # ("Kutanya" = "Aku tanya", ep04 b172: interpolation
                # alone misplaces it by 0.76 s). The window is (m+1)
                # mean word durations + 1 s of pause around the nearest
                # anchor: wide enough for a merged first word and for a
                # word spoken just before its slot, narrow enough that
                # the DP cannot reach a distant false start (ep01 b026b:
                # the false-start "ada" 3 s back). A narrower window
                # (m*step + 0.5) was tried and made things worse: it
                # broke b172's "Kutanya" and b201's neighbour cues while
                # not fixing b204's "Sejak" anchor steal.
                # If the DP cannot align, or its match is weak (avg sim
                # < 0.3, Whisper heard nothing like these words),
                # interpolate from the nearest anchor by the beat's mean
                # word duration (the assembly method).
                step = audio_dur / max(1, n)
                m = b - a
                pairs = None
                off = 0
                if a == 0:
                    q = b
                    qw = anchors[q]
                    lo = times[q][0] - (m + 1) * step - 1.0
                    wi0 = qw
                    while wi0 > 0 and bw[wi0 - 1][0] >= lo:
                        wi0 -= 1
                    w_run = ww[wi0:qw]
                    if w_run:
                        pairs = _align_run(sw[a:b], w_run)
                        off = wi0
                        # A06 residual (ep04 P4 b201): the DP can pair
                        # the first script word with the previous beat's
                        # tail word ("Pak" -> "nyambung.", 2.48 s early)
                        # when a weak overlap outscores the correct
                        # merge into the next word ("Palura"). If the
                        # first pair uses a whisper word ending before
                        # this segment starts while a later pair lands
                        # inside it, that first word belongs to the
                        # previous beat: drop it and re-run the DP so
                        # the merge can win. Only the leading edge run
                        # is affected.
                        if (pairs and 0 in pairs[0][1]
                                and bw[wi0][1] < start
                                and any(bw[off + w][0] >= start
                                        for _, w_idxs in pairs[1:]
                                        for w in w_idxs)):
                            w_run2 = w_run[1:]
                            pairs2 = (_align_run(sw[a:b], w_run2)
                                      if w_run2 else None)
                            if (pairs2 is not None and _pairs_sim(
                                    pairs2, sw[a:b], w_run2) >= 0.3 * m):
                                pairs, w_run, off = pairs2, w_run2, wi0 + 1
                else:
                    p = a - 1
                    pw = anchors[p]
                    hi = times[p][1] + (m + 1) * step + 1.0
                    wj1 = pw + 1
                    while wj1 < len(bw) and bw[wj1][0] <= hi:
                        wj1 += 1
                    w_run = ww[pw + 1:wj1]
                    if w_run:
                        pairs = _align_run(sw[a:b], w_run)
                        off = pw + 1
                if pairs is not None and _pairs_sim(
                        pairs, sw[a:b], w_run) >= 0.3 * m:
                    _assign_pairs(times,
                                  [(tuple(s + a for s in s_idxs),
                                    tuple(w + off for w in w_idxs))
                                   for s_idxs, w_idxs in pairs],
                                  bw, script_words)
                    continue
                if a == 0:
                    q = b
                    for k in range(a, b):
                        end_b = times[q][1] - step * (q - k)
                        start_b = max(end_b - step * 0.8, start)
                        if start_b >= end_b:
                            # the word was spoken before the segment
                            # starts (spillover): keep a valid span
                            start_b = end_b - 0.06
                            if start_b < start:
                                start_b = start
                                end_b = start_b + 0.06
                        times[k] = (start_b, end_b)
                else:
                    p = a - 1
                    for k in range(a, b):
                        start_a = times[p][0] + step * (k - p)
                        end_a = min(start_a + step * 0.8,
                                    start + audio_dur)
                        if end_a <= start_a:
                            end_a = start_a + 0.06
                        times[k] = (start_a, end_a)
                continue
            prev_wi = anchors[a - 1] if a > 0 else -1
            next_wi = anchors[b] if b < n else len(bw)
            w_run = ww[prev_wi + 1:next_wi]
            pairs = _align_run(sw[a:b], w_run)
            if pairs is None:
                # even split of the anchor gap (retime fallback)
                gap_start = bw[prev_wi][1] if prev_wi >= 0 else start
                gap_end = bw[next_wi][0] if next_wi < len(bw) else gap_start + 0.3 * (b - a)
                step = (gap_end - gap_start) / max(1, b - a)
                for k in range(a, b):
                    times[k] = (gap_start + step * (k - a),
                                gap_start + step * (k - a + 1))
                continue
            _assign_pairs(times, [(tuple(s + a for s in s_idxs),
                                   tuple(w + prev_wi + 1 for w in w_idxs))
                                  for s_idxs, w_idxs in pairs],
                          bw, script_words)
    elif len(bw) == n and n:
        for j in range(n):
            times[j] = (bw[j][0], bw[j][1])
    elif n and bw:
        pairs = _align_run(sw, ww)
        if pairs is None:
            return None
        _assign_pairs(times, pairs, bw, script_words)
        if n > 1 and times[0] is not None and times[1] is not None:
            # Repair: a first word matched to the previous beat's word.
            # Whisper often merges the first word into the next one
            # ("Hah? Nggak" heard as one "Gak", ep01 b055), so the DP
            # reaches back to a weak match in the previous beat (2.15 s
            # early) instead of sitting next to its neighbour. If the
            # first word lands before the segment start while the second
            # word is inside it, step the first word back from the
            # second by the beat's mean word duration.
            step_dur = audio_dur / max(1, n)
            if times[0][0] < start - 0.5 and times[1][0] >= start:
                end_b = times[1][1] - step_dur
                times[0] = (max(end_b - step_dur * 0.8, start), end_b)
    else:
        return None
    # any word still unassigned: interpolate between nearest neighbours
    known = [j for j in range(n) if times[j] is not None]
    if not known:
        return None
    for j in range(n):
        if times[j] is not None:
            continue
        prev = [k for k in known if k < j]
        nxt = [k for k in known if k > j]
        if prev and nxt:
            p, q = prev[-1], nxt[0]
            f = (j - p) / (q - p)
            a = times[p][0] + f * (times[q][0] - times[p][0])
            b = times[p][1] + f * (times[q][1] - times[p][1])
            times[j] = (a, b)
        elif prev:
            p = prev[-1]
            # after the last anchor: step by the beat's mean word duration
            step_dur = audio_dur / max(1, n)
            a = times[p][0] + step_dur * (j - p)
            times[j] = (a, min(a + step_dur * 0.8, start + audio_dur))
        else:
            q = nxt[0]
            step_dur = audio_dur / max(1, n)
            b = times[q][1] - step_dur * (q - j)
            times[j] = (max(b - step_dur * 0.8, start), b)
    return times


# ------------------------------------------------------------------ transcription
def _cache_path(cache_dir: Path, wav: Path, model: str) -> Path:
    st = wav.stat()
    return cache_dir / f"{wav.stem}-{model}-{st.st_size}-{st.st_mtime_ns}.json"


def transcribe(wav: Path, model: str, cache_dir: Path, language: str = "id") -> dict:
    """Transcribe one audio file with Whisper CLI (word timestamps, JSON).
    Returns {"words": [(start, end, text), ...], "text": str}. Cached by
    (wav mtime + size + model) so unchanged files are never re-transcribed."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = _cache_path(cache_dir, wav, model)
    if cached.exists():
        data = json.loads(cached.read_text(encoding="utf-8"))
        return {"words": [(float(a), float(b), str(t)) for a, b, t in data["words"]],
                "text": data["text"]}
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="whisper_", dir=str(cache_dir)))
    try:
        p = subprocess.run([str(whisper_bin()), str(wav), "--model", model, "--language", language,
                            "--word_timestamps", "True", "--output_format", "json",
                            "--output_dir", str(tmp), "--fp16", "False"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           encoding="utf-8", errors="replace")
        out = tmp / f"{wav.stem}.json"
        if p.returncode or not out.exists():
            raise PipelineError(f"Whisper gagal untuk {wav.name}:\n{p.stderr[-600:]}")
        data = json.loads(out.read_text(encoding="utf-8"))
        words = []
        for seg in data.get("segments", []):
            for w in seg.get("words", []):
                words.append((float(w["start"]), float(w["end"]), str(w["word"]).strip()))
        text = " ".join(t for _, _, t in words)
        cached.write_text(json.dumps({"words": words, "text": text}, ensure_ascii=False),
                          encoding="utf-8")
        return {"words": words, "text": text}
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def transcribe_many(wavs: list, model: str, cache_dir: Path, language: str = "id") -> dict:
    """Transcribe several files with ONE Whisper CLI call (the model loads
    once), so a full episode verifies in minutes instead of one model load
    per clip. Returns {stem: {"words": [...], "text": str}}. Files already
    cached are read from cache and never re-transcribed."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    out: dict = {}
    todo = []
    for wav in wavs:
        cached = _cache_path(cache_dir, wav, model)
        if cached.exists():
            data = json.loads(cached.read_text(encoding="utf-8"))
            out[wav.stem] = {"words": [(float(a), float(b), str(t)) for a, b, t in data["words"]],
                             "text": data["text"]}
        else:
            todo.append(wav)
    if not todo:
        return out
    import shutil
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="whisper_", dir=str(cache_dir)))
    try:
        p = subprocess.run([str(whisper_bin()), *[str(w) for w in todo], "--model", model,
                            "--language", language, "--word_timestamps", "True",
                            "--output_format", "json", "--output_dir", str(tmp),
                            "--fp16", "False"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                           encoding="utf-8", errors="replace")
        for wav in todo:
            out_json = tmp / f"{wav.stem}.json"
            if p.returncode or not out_json.exists():
                raise PipelineError(f"Whisper gagal untuk {wav.name}:\n{p.stderr[-600:]}")
            data = json.loads(out_json.read_text(encoding="utf-8"))
            words = []
            for seg in data.get("segments", []):
                for w in seg.get("words", []):
                    words.append((float(w["start"]), float(w["end"]), str(w["word"]).strip()))
            text = " ".join(t for _, _, t in words)
            _cache_path(cache_dir, wav, model).write_text(
                json.dumps({"words": words, "text": text}, ensure_ascii=False), encoding="utf-8")
            out[wav.stem] = {"words": words, "text": text}
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def wav_duration(wav: Path) -> float:
    with wave.open(str(wav), "rb") as w:
        return w.getnframes() / w.getframerate()


# ------------------------------------------------------------------ comparison
def _matching_windows(phrase: list[str], script_words: list[str]) -> list[tuple[float, int]]:
    """Script windows (same word-length as `phrase`) whose joined text
    resembles the phrase (>= CHAR_SIM_ALIGN), best first. Whisper
    misspellings still match ("bakal kong" ~ "mbah kakung")."""
    n = len(phrase)
    sw = [norm_word(w) for w in script_words]
    joined = "".join(phrase)
    if not joined:
        return []
    cands = []
    for i in range(len(sw) - n + 1):
        cand = "".join(sw[i:i + n])
        if not cand:
            continue
        sim = difflib.SequenceMatcher(None, joined, cand, autojunk=False).ratio()
        if sim >= CHAR_SIM_ALIGN:
            cands.append((sim, i))
    cands.sort(key=lambda c: (-c[0], c[1]))
    return cands


def _legitimate_repetition(phrase: list[str], count: int, script_words: list[str]) -> bool:
    """Can `count` heard occurrences of `phrase` each be assigned a DISTINCT
    (non-overlapping) matching script window? If yes, the script itself says
    the phrase that many times (b011: "Mbah Kakung" twice) and the repetition
    is legitimate. If the script has only one matching window (b026b: the
    opening phrase once), the extra heard occurrence has nowhere to go and
    the repetition is a defect. Overlapping windows do not count twice:
    "aku pergi ke pasar" and "pergi ke pasar membeli" are the same script
    span, not two occurrences - a plain count of matching windows would
    wrongly exempt the b026b and false-start fixtures."""
    import itertools

    n = len(phrase)
    starts = [s for _sim, s in _matching_windows(phrase, script_words)]
    if len(starts) < count:
        return False
    for combo in itertools.combinations(sorted(starts), count):
        if all(combo[i] + n <= combo[i + 1] for i in range(len(combo) - 1)):
            return True
    return False


def _repeated_phrase(words: list[str], script_words: list[str] | None = None) -> dict | None:
    """Longest repeated contiguous n-gram (n >= REPEAT_MIN_N) in one transcript
    that the script does NOT repeat as often. Returns {"phrase", "n", "count"}
    or None. A phrase the script itself repeats (b011 "Mbah Kakung" 2x) is
    legitimate and is not reported."""
    n = len(words)
    for size in range(min(6, n), REPEAT_MIN_N - 1, -1):
        seen: dict[tuple, int] = {}
        for i in range(n - size + 1):
            g = tuple(words[i:i + size])
            if not g or all(not x for x in g):
                continue
            seen[g] = seen.get(g, 0) + 1
        for g, c in seen.items():
            if c < 2:
                continue
            if script_words is not None \
                    and _legitimate_repetition(list(g), c, script_words):
                continue  # the script says it that many times too - legitimate
            return {"phrase": " ".join(g), "n": size, "count": c}
    return None


def _align_ops(script_words: list[str], heard_words: list[str]):
    """SequenceMatcher opcodes between heard words (first) and script words."""
    sw = [norm_word(w) for w in script_words]
    ww = [norm_word(w) for w in heard_words]
    sm = difflib.SequenceMatcher(None, ww, sw, autojunk=False)
    return sm.get_opcodes(), sw, ww


def _char_sim(a: str, b: str) -> float:
    """Character-level similarity of two texts (lowercased, punctuation
    stripped). Robust to Whisper splitting/merging words, which destroys
    word-level anchors while the content is the same."""
    na = re.sub(r"[^a-z0-9 ]", "", a.lower())
    nb = re.sub(r"[^a-z0-9 ]", "", b.lower())
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb, autojunk=False).ratio()


def compare_transcript(script_text: str, words: list) -> dict:
    """Compare a Whisper transcript (list of (start, end, text)) with the script
    line. Pure function - no I/O, unit-tested in tests/test_narration.py.
    Returns {"status", "findings": [{kind, detail}], "ratio", "char_sim",
    "heard_words", "script_words", "missing": [...], "extra": [...]}."""
    script_words = script_text.split()
    heard = [t for _, _, t in words]
    heard_norm = [norm_word(t) for t in heard if norm_word(t)]
    n_script, n_heard = len(script_words), len(heard_norm)
    ratio = (n_heard / n_script) if n_script else None
    char_sim = _char_sim(" ".join(heard), script_text)
    findings: list[dict] = []

    if n_heard == 0:
        findings.append({"kind": "ambiguous",
                         "detail": "Whisper tidak mendengar apa pun (transkrip kosong)"})
        return {"status": "NEEDS_REVIEW", "findings": findings, "ratio": ratio,
                "char_sim": char_sim, "heard_words": n_heard, "script_words": n_script,
                "missing": script_words, "extra": []}

    ops, sw, ww = _align_ops(script_words, heard)
    # Anchored script words: how much of the script Whisper actually heard.
    anchored = sum(j2 - j1 for tag, i1, i2, j1, j2 in ops if tag == "equal")
    alignable = (anchored >= ANCHOR_MIN_FRAC * n_script) or (n_heard == n_script) \
        or (char_sim >= CHAR_SIM_ALIGN)
    if not alignable:
        # The transcript cannot be lined up with the script at all, so a
        # word-level diff would be meaningless - a human has to look at it.
        # (A word-count ratio out of band is still hard evidence on its own.)
        findings.append({"kind": "ambiguous",
                         "detail": f"transkrip tidak selaras dengan naskah "
                                   f"({anchored}/{n_script} kata berjangkar, "
                                   f"kemiripan karakter {char_sim:.2f}) - review manusia"})
        if ratio is not None and not (RATIO_LOW <= ratio <= RATIO_HIGH):
            findings.append({"kind": "ratio",
                             "detail": f"rasio word-count {ratio:.2f} di luar "
                                       f"{RATIO_LOW}-{RATIO_HIGH} "
                                       f"({n_heard} kata terdengar vs {n_script} kata naskah)"})
            status = "FAIL"
        else:
            status = "NEEDS_REVIEW"
        return {"status": status, "findings": findings, "ratio": ratio,
                "char_sim": char_sim, "heard_words": n_heard, "script_words": n_script,
                "missing": [], "extra": []}
    # "replace" blocks count on both sides: the script words were not heard as
    # written, and the heard words are not in the script.
    missing = [script_words[j] for tag, i1, i2, j1, j2 in ops if tag in ("delete", "replace")
               for j in range(j1, j2)]
    extra = [heard[i] for tag, i1, i2, j1, j2 in ops if tag in ("insert", "replace")
             for i in range(i1, i2)]
    # False start: >=3 extra words before the first anchored script word.
    # (The b026b pattern: a cut-off opening fragment, then the line restarts.)
    first_anchor = next((i1 for tag, i1, i2, j1, j2 in ops if tag == "equal"), None)
    leading_extra = [heard[i] for tag, i1, i2, j1, j2 in ops if tag == "insert"
                     for i in range(i1, i2)
                     if first_anchor is None or i < first_anchor]
    if len(leading_extra) >= 3:
        findings.append({"kind": "false_start",
                         "detail": f"fragmen awal terpotong lalu baris diulang: "
                                   f"'{' '.join(leading_extra)}'"})
    rep = _repeated_phrase(heard_norm, script_words)
    if rep:
        findings.append({"kind": "repetition",
                         "detail": f"frasa berulang dalam satu take: '{rep['phrase']}' "
                                   f"({rep['count']}x)"})
    if ratio is not None and not (RATIO_LOW <= ratio <= RATIO_HIGH):
        findings.append({"kind": "ratio",
                         "detail": f"rasio word-count {ratio:.2f} di luar {RATIO_LOW}-{RATIO_HIGH} "
                                   f"({n_heard} kata terdengar vs {n_script} kata naskah)"})
    # Missing/extra words only FAIL when the content genuinely differs
    # (low character similarity). At high similarity the take says the right
    # thing and the word-level diffs are Whisper mis-hears - reported as notes.
    fail_limit = max(CONTENT_FAIL_WORDS, round(CONTENT_FAIL_FRAC * n_script))
    content_wrong = char_sim < CHAR_SIM_CONTENT
    if len(missing) > fail_limit and content_wrong:
        findings.append({"kind": "missing",
                         "detail": f"{len(missing)} kata naskah tidak terdengar: "
                                   f"{', '.join(missing[:8])}"})
    elif missing:
        findings.append({"kind": "missing_note",
                         "detail": f"{len(missing)} kata naskah tidak terdengar "
                                   f"(kemungkinan salah dengar Whisper): {', '.join(missing[:8])}"})
    if len(extra) > fail_limit and content_wrong:
        findings.append({"kind": "extra",
                         "detail": f"{len(extra)} kata ekstra tidak ada di naskah: "
                                   f"{', '.join(extra[:8])}"})
    elif extra:
        findings.append({"kind": "extra_note",
                         "detail": f"{len(extra)} kata ekstra tidak ada di naskah "
                                   f"(kemungkinan salah dengar Whisper): {', '.join(extra[:8])}"})

    blocking = [f for f in findings if f["kind"] in ("false_start", "repetition", "ratio",
                                                     "missing", "extra")]
    if blocking:
        status = "FAIL"
    elif any(f["kind"] == "ambiguous" for f in findings):
        status = "NEEDS_REVIEW"
    else:
        status = "PASS"
    return {"status": status, "findings": findings, "ratio": ratio,
            "char_sim": char_sim, "heard_words": n_heard, "script_words": n_script,
            "missing": missing, "extra": extra}


# ------------------------------------------------------------------ per-WAV check
def _needs_confirmation(res: dict) -> bool:
    """Does this tiny result need a Whisper-small confirmation pass?
    Tiny is the authority for STRUCTURAL defects (repetition / false start:
    small is known to smooth a cut-off fragment away into one clean line,
    so it cannot arbitrate those - evidence: small hears b026b as PASS).
    Content findings (missing/extra words, ratio) and ambiguous transcripts
    are arbitrated by small, which is far more accurate on word identity
    (notably Javanese lines tiny mangles: b011/b025/b057)."""
    if res["status"] == "PASS":
        return False
    kinds = {f["kind"] for f in res["findings"]}
    if kinds & {"repetition", "false_start"}:
        return False
    return True


def _merge_confirmation(tiny_res: dict, small_res: dict) -> dict:
    """Merge a small-model confirmation into a tiny result. Small arbitrates
    content/ambiguity; tiny's structural findings would already have decided
    the verdict before this is called (see _needs_confirmation)."""
    small_res["tiny_status"] = tiny_res["status"]
    small_res["tiny_findings"] = sorted({f["kind"] for f in tiny_res["findings"]})
    if small_res["status"] == "PASS":
        small_res["findings"] = [{
            "kind": "tiny_flag_cleared",
            "detail": ("tiny menandai " + ", ".join(small_res["tiny_findings"]) +
                       " tapi small mendengar naskah dengan benar - "
                       "kemungkinan salah dengar tiny, bukan cacat take")}]
    return small_res


def verify_wav(ep: Episode, key: str, script_text: str, model: str = MODEL_WAV,
               transcript: dict | None = None, confirm: bool = True) -> dict:
    """Transcribe one narration WAV and compare it with its script line.
    Pass a pre-transcribed `transcript` (from `transcribe_many`) to skip the
    Whisper call. Content/ambiguous flags are confirmed with Whisper small
    before they fail the build (see _needs_confirmation); pass confirm=False
    when the caller batches confirmations itself (verify_episode)."""
    wav = ep.audio_path(key)
    cache_dir = ep.cache / "whisper"
    if not wav.exists():
        return {"key": key, "status": "MISSING_AUDIO", "findings": [],
                "detail": f"{wav.name} tidak ada"}
    tr = transcript if transcript is not None else transcribe(wav, model, cache_dir)
    res = compare_transcript(script_text, tr["words"])
    res["key"] = key
    res["wav"] = str(wav)
    if confirm and _needs_confirmation(res):
        confirm_tr = transcribe(wav, MODEL_MIX, cache_dir)
        small_res = compare_transcript(script_text, confirm_tr["words"])
        small_res["key"] = key
        small_res["wav"] = str(wav)
        res = _merge_confirmation(res, small_res)
    beat = ep.resolve_ref(key)
    note = (beat.raw.get("narration_note") if beat else None)
    if beat and beat.raw.get("narration_ok") and res["status"] != "PASS":
        res["accepted"] = True
        res["accept_note"] = str(note or "diterima setelah review manusia (narration_ok)")
        res["status"] = "PASS"
    return res


def verify_episode(ep: Episode, model: str = MODEL_WAV, only: set | None = None) -> dict:
    """Verify every narration WAV with a script line. Transcribes the whole
    episode in ONE Whisper call (`transcribe_many`), then compares per beat.
    Returns a report dict. Beats without a WAV are listed under
    "missing_audio", not failed (TTS has not run for them yet)."""
    cache_dir = ep.cache / "whisper"
    pairs = []
    missing = []
    for b in ep.beats:
        if not b.text or (only is not None and b.key not in only):
            continue
        if not ep.audio_path(b.key).exists():
            missing.append(b.key)
            continue
        pairs.append(b)
    transcripts = transcribe_many([ep.audio_path(b.key) for b in pairs], model, cache_dir)
    results = [verify_wav(ep, b.key, b.text, model, transcripts.get(b.key), confirm=False)
               for b in pairs]
    # One batched small-model confirmation pass for content/ambiguous flags
    # (tiny is the authority for repetition/false start - see _needs_confirmation).
    need = [r for r in results if _needs_confirmation(r)]
    if need:
        by_key = {b.key: b for b in pairs}
        small_tr = transcribe_many([ep.audio_path(r["key"]) for r in need], MODEL_MIX, cache_dir)
        for i, r in enumerate(results):
            if not _needs_confirmation(r):
                continue
            b = by_key[r["key"]]
            small_res = compare_transcript(b.text, small_tr[r["key"]]["words"])
            small_res["key"] = r["key"]
            small_res["wav"] = r["wav"]
            results[i] = _merge_confirmation(r, small_res)
            # narration_ok override still applies after confirmation
            beat = ep.resolve_ref(r["key"])
            if beat and beat.raw.get("narration_ok") and results[i]["status"] != "PASS":
                results[i]["accepted"] = True
                results[i]["accept_note"] = str(
                    beat.raw.get("narration_note") or "diterima setelah review manusia (narration_ok)")
                results[i]["status"] = "PASS"
    failed = [r for r in results if r["status"] == "FAIL"]
    review = [r for r in results if r["status"] == "NEEDS_REVIEW"]
    passed = [r for r in results if r["status"] == "PASS"]
    return {"episode": f"{ep.slug} {ep.ep}", "model": model,
            "checked": len(results), "passed": len(passed),
            "failed": [r["key"] for r in failed],
            "needs_review": [r["key"] for r in review],
            "missing_audio": missing, "results": results}


def flagged_keys(ep: Episode) -> set:
    """Keys whose CURRENT wav was flagged FAIL/NEEDS_REVIEW by the last
    verification run (read from the cached narration_check.json). A flagged
    wav must never be skipped by `tts.locked`: the stored fingerprint
    (mtime + size) has to match the current file, or the flag is stale."""
    p = ep.audio / "narration_check.json"
    if not p.exists():
        return set()
    try:
        rep = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return set()
    out = set()
    for r in rep.get("results", []):
        if r.get("status") not in ("FAIL", "NEEDS_REVIEW") or r.get("accepted"):
            continue
        wav = Path(r.get("wav", ""))
        fp = r.get("fingerprint") or {}
        if wav.exists() and fp.get("mtime_ns") == wav.stat().st_mtime_ns \
                and fp.get("size") == wav.stat().st_size:
            out.add(r["key"])
    return out


# ------------------------------------------------------------------ mix alignment
def mix_alignment(ep: Episode, segs: list, words: list) -> dict:
    """Align a mix transcript to the script, per beat (review.py check).
    `segs` are segment dicts with kind/key/start/audio_dur (manifest rows) or
    timeline Segment objects; `words` is the Whisper word list of the mix.
    Returns {"timed": n, "fallback": [keys], "total": n, "pct": float}."""
    timed, fallback = [], []
    for s in segs:
        if isinstance(s, dict):
            kind, key, start, audio_dur = s["kind"], s["key"], s["start"], s["audio_dur"]
        else:
            kind, key, start, audio_dur = s.kind, s.beat.key, s.start, s.audio_dur
        if kind != "beat":
            continue
        beat = ep.resolve_ref(key)
        if beat is None or not beat.text:
            continue
        script_words = beat.text.split()
        lo, hi = start - 0.3, start + audio_dur + 0.15
        bw = [(a, b, t) for a, b, t in words if lo <= a <= hi]
        wtimes = word_times_for_beat(script_words, bw, start, audio_dur) if bw else None
        (timed if wtimes else fallback).append(key)
    total = len(timed) + len(fallback)
    return {"timed": len(timed), "fallback": fallback, "total": total,
            "pct": (100.0 * len(timed) / total) if total else 100.0}


def transcribe_mix(ep: Episode, mix: Path, model: str = MODEL_MIX) -> list:
    """Transcribe a mix/narration file once (cached) and return its word list."""
    tr = transcribe(mix, model, ep.cache / "whisper")
    return tr["words"]


def check_report_path(ep: Episode) -> Path:
    return ep.audio / "narration_check.json"


def write_report(ep: Episode, rep: dict) -> Path:
    """Write the verification report (with per-WAV fingerprints so a flag only
    sticks to the exact file that was checked)."""
    for r in rep.get("results", []):
        wav = Path(r.get("wav", ""))
        if wav.exists():
            st = wav.stat()
            r["fingerprint"] = {"mtime_ns": st.st_mtime_ns, "size": st.st_size}
    p = check_report_path(ep)
    p.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
    return p
