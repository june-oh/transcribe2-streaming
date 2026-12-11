"""Where do streaming errors come from? Dev-split diagnosis for one streaming run against its offline run.

Every character of the final streaming hypothesis gets the step (event) that first showed it as committed.
Errors against the reference (substitutions and insertions on the hypothesis side, deletions attributed to the
next hypothesis character) are binned by when they were committed relative to the reference word end:

  final   committed at the last step (whole audio available)
  unheard committed before the reference word had ended (arrival < word end)
  edge    word had ended less than 0.64 s before the commit
  heard   word had ended at least 0.64 s before

and by whether the commit stopped inside an eojeol whose remainder came later (mid_eojeol).

    ASR_SPLIT=dev python scripts/stream_diag.py nano_alignatt_s0.5_t0.64_k2 nano_offline
"""
import gzip
import json
import sys
from collections import Counter

from rapidfuzz.distance import Levenshtein

from common import STREAM_DIR
from stream_metrics import norm


def load(name):
    path = STREAM_DIR / "runs" / f"{name}.jsonl"
    f = open(path, encoding="utf-8") if path.exists() else gzip.open(f"{path}.gz", "rt", encoding="utf-8")
    with f:
        return {r["utt_id"]: r for r in map(json.loads, f)}


def commit_info(events):
    """Per character of the final committed text (spaces kept): commit step index, arrival, and whether that
    step's committed text ended mid-eojeol at this character's eojeol."""
    final = events[-1][3]
    step = [None] * len(final)
    mid = [False] * len(final)
    for k, ev in enumerate(events):
        c = ev[3]
        n = len(c) if final.startswith(c) else 0
        for i in range(n):
            if step[i] is None:
                step[i] = k
        if 0 < n < len(final) and final[n] != " " and c[-1] != " ":
            j = n - 1
            while j >= 0 and final[j] != " ":
                mid[j] = True  # this eojeol was cut by a commit
                j -= 1
    last = len(events) - 1
    step = [last if s is None else s for s in step]
    return final, step, mid


def bins(u, ref_words, against=None):
    """against: offline final text; if given, count only characters where streaming differs from offline."""
    ev = u["events"]
    final, step, mid = commit_info(ev)
    keep = [i for i, ch in enumerate(final) if norm(ch)]
    hyp = "".join(norm(final[i]) for i in keep)
    words = [(norm(w), e) for w, s, e in ref_words[u["utt_id"]] if s is not None]
    ref = "".join(w for w, _ in words)
    ref_end = [e for w, e in words for _ in w]
    out = Counter()
    if against is not None:
        off = norm(against)
        h2r = {}
        for tag, a, b, c, d in Levenshtein.opcodes(hyp, ref):
            for t, i in enumerate(range(a, b)):
                h2r[i] = min(c + t, d - 1) if d > c else c - 1
        pairs = Levenshtein.opcodes(hyp, off)
    else:
        pairs = Levenshtein.opcodes(hyp, ref)
    for tag, a, b, c, d in pairs:
        if tag == "equal":
            continue
        span = range(a, b) if b > a else [min(a, len(hyp) - 1)]
        for t, i in enumerate(span):
            if i < 0:
                continue
            if against is not None:
                j = h2r.get(i, len(ref) - 1)
            else:
                j = min(c + t, d - 1) if d > c else min(c, len(ref) - 1)
            idx = keep[i]
            k = step[idx]
            arrival = ev[k][0]
            n_err = max(b - a, d - c) if t == 0 and b == a else 1
            if k == len(ev) - 1:
                when = "final"
            elif j < 0 or arrival < ref_end[j]:
                when = "unheard"
            elif arrival - ref_end[j] < 0.64:
                when = "edge"
            else:
                when = "heard"
            out[when] += n_err
            out["mid_eojeol" if mid[idx] else "whole_eojeol"] += n_err
            out[tag] += n_err
    return out, len(ref)


def main():
    ref_words = json.loads((STREAM_DIR / "ref_words.json").read_text(encoding="utf-8"))
    run, off = load(sys.argv[1]), load(sys.argv[2])
    total, total_off, n = Counter(), Counter(), 0
    worse = []
    for uid, u in run.items():
        c, n_ref = bins(u, ref_words)
        o, _ = bins(off[uid], ref_words)
        total += c
        total_off += o
        n += n_ref
        worse.append((c["replace"] + c["insert"] + c["delete"] - o["replace"] - o["insert"] - o["delete"], uid))
    err = lambda t: t["replace"] + t["insert"] + t["delete"]
    print(f"{sys.argv[1]}: errors {err(total)} ({err(total) / n:.2%})  offline {err(total_off)} ({err(total_off) / n:.2%})")
    for k in ["final", "unheard", "edge", "heard", "mid_eojeol", "whole_eojeol", "replace", "insert", "delete"]:
        print(f"  {k:12s} {total[k]:5d}   offline {total_off[k]:5d}")
    worse.sort(reverse=True)
    print("most degraded utterances:", worse[:8])
    diff = Counter()
    for uid, u in run.items():
        diff += bins(u, ref_words, against=off[uid]["events"][-1][3])[0]
    print(f"streaming vs offline output: {err(diff)} differing chars")
    for k in ["final", "unheard", "edge", "heard", "mid_eojeol", "whole_eojeol", "replace", "insert", "delete"]:
        print(f"  {k:12s} {diff[k]:5d}")


if __name__ == "__main__":
    main()
