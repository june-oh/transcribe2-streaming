"""Streaming metrics for results/<split>/runs/*.jsonl -> results/<split>/summary.csv.

Accuracy
  cer            CER of the final committed text (no Latin glosses, no spaces/punctuation), as on the main page
Latency (s, computation-aware unless marked; reference word times from ref_align.py)
  delay_mean/p50/p90   per character: time the character is shown - end of the reference word it aligns to
  delay_ca0_mean       the same, computation-unaware (shown at arrival of its audio)
  ftl                  first-token latency: first character shown - start of the first reference word
  final_lag            last update shown - end of the audio (how long after the speaker stops the text is complete)
  laal / laal_ca0      length-adaptive average lagging (NeMo compute_laal, word level), aware / unaware
Cost
  rtf            total compute / audio duration
  step_p95       95th percentile compute time of one update
  overrun        share of updates whose compute exceeds the step length (the stream falls behind)
Stability
  erasure        normalized erasure: characters removed from the shown text across updates / final length
                 (0 when only committed text is shown)
"""
import csv
import json
import re
import sys

import numpy as np
from rapidfuzz.distance import Levenshtein

from common import DELAY_NORM, ROOT, STREAM_DIR
from textnorm import NORMS, counts

RUNS = STREAM_DIR / "runs"
norm = NORMS[DELAY_NORM]


def compute_laal(delays, source_length, target_length):  # nemo/collections/asr/parts/utils/eval_utils.py
    if not delays:
        return None
    if delays[0] > source_length:
        return delays[0]
    laal, gamma, tau = 0.0, max(len(delays), target_length) / source_length, 0
    for t_minus_1, d in enumerate(delays):
        laal += d - t_minus_1 / gamma
        tau = t_minus_1 + 1
        if d >= source_length:
            break
    return laal / tau


def char_times(events, col):
    """Time each character of the final normalized text was first shown (committed text, column 3)."""
    times, prev = [], ""
    for ev in events:
        cur = norm(ev[3])
        keep = 0
        while keep < min(len(prev), len(cur)) and prev[keep] == cur[keep]:
            keep += 1
        times = times[:keep] + [ev[col]] * (len(cur) - keep)
        prev = cur
    return prev, times


def summarize(path, ref_words):
    name = path.stem
    m = re.search(r"_(?:s|c)([0-9.]+)", name)
    step = float(m.group(1)) if m else None
    cs, d_aw, d_un, ftl, final_lag, laal, laal0, erase, comp, dur_total = [], [], [], [], [], [], [], [], [], 0.0
    digit = []
    for line in open(path, encoding="utf-8"):
        u = json.loads(line)
        ev, dur = u["events"], u["dur"]
        dur_total += dur
        comp += [e[2] for e in ev]
        hyp, t_aw = char_times(ev, 1)
        _, t_un = char_times(ev, 0)
        cs.append(counts(norm(u["ref"]), hyp))
        digit.append(bool(re.search(r"[0-9]", u["ref"])))

        words = [(norm(w), s, e) for w, s, e in ref_words[u["utt_id"]] if s is not None]
        ref_chars = "".join(w for w, _, _ in words)
        ref_end = [e for w, _, e in words for _ in w]
        for tag, a, b, c, d in Levenshtein.opcodes(hyp, ref_chars):
            if tag in ("equal", "replace"):
                for i, j in zip(range(a, b), range(c, d)):
                    d_aw.append(t_aw[i] - ref_end[j])
                    d_un.append(t_un[i] - ref_end[j])
        if hyp and words:
            ftl.append(t_aw[0] - words[0][1])
        final_lag.append(ev[-1][1] - dur)

        # word delays for LAAL: a hypothesis word counts as shown when its last character is
        pos, wd_aw, wd_un = 0, [], []
        for w in ev[-1][3].split():
            n = len(norm(w))
            if n == 0 or pos + n > len(t_aw):
                continue
            pos += n
            wd_aw.append(t_aw[pos - 1])
            wd_un.append(t_un[pos - 1])
        n_ref = len(ref_words[u["utt_id"]])
        laal.append(compute_laal(wd_aw, dur, n_ref))
        laal0.append(compute_laal(wd_un, dur, n_ref))

        shown = [norm(e[4]) for e in ev]
        removed = 0
        for p, c in zip(shown, shown[1:]):
            k = 0
            while k < min(len(p), len(c)) and p[k] == c[k]:
                k += 1
            removed += len(p) - k
        erase.append(removed / max(1, len(hyp)))

    errors = sum(c["sub"] + c["del"] + c["ins"] for c in cs)
    model, policy = name.split("_")[0] if not name.startswith("whisper") else "_".join(name.split("_")[:2]), None
    rest = name[len(model) + 1:]
    policy = rest.split("_")[0]
    pct = lambda xs, q: float(np.percentile(xs, q)) if xs else None
    clean = lambda xs: [x for x in xs if x is not None]
    return {
        "run": name, "model": model, "policy": policy, "params": rest[len(policy) + 1:], "utts": len(cs),
        "cer": errors / sum(c["n_ref"] for c in cs),
        # share of utterances with CER above 20% (repetition loops, hallucinated sentences)
        "bad_utt": float(np.mean([(c["sub"] + c["del"] + c["ins"]) / max(1, c["n_ref"]) > 0.2 for c in cs])),
        # utterances whose reference has no digits: spelled-out numbers (Nemotron) are not penalised there
        "cer_nodigit": sum(c["sub"] + c["del"] + c["ins"] for c, d in zip(cs, digit) if not d)
        / sum(c["n_ref"] for c, d in zip(cs, digit) if not d),
        "delay_mean": float(np.mean(d_aw)), "delay_p50": pct(d_aw, 50), "delay_p90": pct(d_aw, 90),
        "delay_ca0_mean": float(np.mean(d_un)),
        "ftl": float(np.mean(ftl)), "final_lag": float(np.mean(final_lag)), "final_lag_p90": pct(final_lag, 90),
        "laal": float(np.mean(clean(laal))), "laal_ca0": float(np.mean(clean(laal0))),
        "rtf": sum(comp) / dur_total, "step_p95": pct(comp, 95),
        "overrun": float(np.mean([c > step for c in comp])) if step else None,
        "erasure": float(np.mean(erase)),
    }


def main():
    ref_words = json.loads((STREAM_DIR / "ref_words.json").read_text(encoding="utf-8"))
    files = sorted(RUNS.glob("*.jsonl"))
    if len(sys.argv) > 1:
        files = [f for f in files if any(s in f.name for s in sys.argv[1:])]
    rows = [summarize(f, ref_words) for f in files]
    if len(sys.argv) == 1:
        with open(STREAM_DIR / "summary.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    keys = ["cer", "cer_nodigit", "bad_utt", "delay_mean", "delay_p90", "delay_ca0_mean", "ftl", "final_lag", "laal", "rtf", "step_p95",
            "overrun", "erasure"]
    print(f"{'run':40s} " + " ".join(f"{k:>9s}" for k in keys))
    for r in rows:
        vals = [r[k] for k in keys]
        print(f"{r['run'][:40]:40s} " + " ".join("        -" if v is None else
                                                  (f"{v * 100:8.2f}%" if k in ("cer", "cer_nodigit", "bad_utt", "overrun", "erasure") else f"{v:9.2f}")
                                                  for k, v in zip(keys, vals)))


if __name__ == "__main__":
    main()
