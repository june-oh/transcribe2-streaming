"""Rescore the final output of every streaming run with kocer 0.5.3, the same scorer as the site
(kocer_noparen: Latin glosses in parentheses dropped, kocer reads digits and Hangul numbers alike).

    cache/kocer-venv/Scripts/python.exe -I scripts/stream_kocer.py
Writes results/<split>/kocer.csv.
"""
import csv
import gzip
import json
import re
import unicodedata
from pathlib import Path

import kocer

ROOT = Path(__file__).resolve().parents[1]
import os
SPLIT = os.environ.get("ASR_SPLIT", "test")
STREAM_DIR = ROOT / f"results/{SPLIT}"
RUNS = STREAM_DIR / "runs"
LATIN_PAREN = re.compile(r"\(\s*[^()]*[A-Za-z][^()]*\)")


def drop_gloss(text):
    return LATIN_PAREN.sub(" ", unicodedata.normalize("NFKC", text))


def main():
    rows = []
    paths = {p.name.removesuffix(".gz"): p for p in sorted(RUNS.glob("*.jsonl*"))}
    for name, path in sorted(paths.items()):
        res = []
        opener = gzip.open if path.suffix == ".gz" else open
        for line in opener(path, "rt", encoding="utf-8"):
            u = json.loads(line)
            res.append(kocer.measure(drop_gloss(u["ref"]).lower(), drop_gloss(u["events"][-1][3]).lower()))
        errs, n = sum(x.errors for x in res), sum(x.ref_len for x in res)
        bad = sum(x.errors / max(1, x.ref_len) > 0.2 for x in res) / len(res)
        rows.append({"run": name.removesuffix(".jsonl"), "utts": len(res), "kocer": errs / n, "bad_utt": bad})
    with open(STREAM_DIR / "kocer.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(f"{r['run']:40s} {r['kocer'] * 100:6.2f}%  bad {r['bad_utt'] * 100:5.1f}%")


if __name__ == "__main__":
    main()
