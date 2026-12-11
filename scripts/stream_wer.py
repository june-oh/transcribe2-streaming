"""Score the final output of every English streaming run with WER after Whisper's EnglishTextNormalizer
(the Open ASR Leaderboard convention: lowercase, punctuation removed, numbers and British spellings normalised).

    ASR_LANG=en python scripts/stream_wer.py
Writes results/en/<split>/wer.csv. The normalizer deletes text inside parentheses or brackets (as non-speech
annotations), so an output wrapped whole in parentheses scores as empty; wer_keep_paren drops only the bracket
characters and keeps the words, to show how much that rule costs.
"""
import csv
import gzip
import json
import os
import re
import sys
from pathlib import Path

from rapidfuzz.distance import Levenshtein
from transformers.models.whisper.english_normalizer import EnglishTextNormalizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import MODELS, STREAM_DIR  # noqa: E402

RUNS = STREAM_DIR / "runs"
repo, rev, _ = MODELS["whisper_turbo"]
SPELLING = json.loads((ROOT / "cache/hf/hub" / f"models--{repo.replace('/', '--')}" / "snapshots" / rev
                       / "normalizer.json").read_text(encoding="utf-8"))
norm = EnglishTextNormalizer(SPELLING)
BRACKETS = re.compile(r"[()\[\]{}<>]")


def main():
    assert os.environ.get("ASR_LANG") == "en", "run with ASR_LANG=en"
    rows = []
    paths = {p.name.removesuffix(".gz"): p for p in sorted(RUNS.glob("*.jsonl*"))}
    for name, path in sorted(paths.items()):
        errs = errs_kp = n = bad = utts = 0
        opener = gzip.open if path.suffix == ".gz" else open
        for line in opener(path, "rt", encoding="utf-8"):
            u = json.loads(line)
            ref, hyp = norm(u["ref"]).split(), norm(u["events"][-1][3]).split()
            e = Levenshtein.distance(ref, hyp)
            errs, n, utts = errs + e, n + len(ref), utts + 1
            errs_kp += Levenshtein.distance(ref, norm(BRACKETS.sub(" ", u["events"][-1][3])).split())
            bad += e / max(1, len(ref)) > 0.2
        rows.append({"run": name.removesuffix(".jsonl"), "utts": utts, "wer": errs / n,
                     "wer_keep_paren": errs_kp / n, "bad_utt": bad / utts})
    with open(STREAM_DIR / "wer.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['run']:48s} {r['wer'] * 100:6.2f}%  keep-paren {r['wer_keep_paren'] * 100:6.2f}%"
              f"  bad {r['bad_utt'] * 100:5.1f}%")


if __name__ == "__main__":
    main()
