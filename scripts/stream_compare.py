"""Paired bootstrap (kocer.compare, kocer_noparen setup) between streaming runs on the test split.

    cache/kocer-venv/Scripts/python.exe -X utf8 -I scripts/stream_compare.py runA runB [runC ...]
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import kocer

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results/test/runs"
LATIN_PAREN = re.compile(r"\(\s*[^()]*[A-Za-z][^()]*\)")


def drop_gloss(text):
    return LATIN_PAREN.sub(" ", unicodedata.normalize("NFKC", text)).lower()


def load(name):
    return {u["utt_id"]: u for u in map(json.loads, open(RUNS / f"{name}.jsonl", encoding="utf-8"))}


def main():
    runs = {n: load(n) for n in sys.argv[1:]}
    ids = sorted(next(iter(runs.values())))
    first = next(iter(runs.values()))
    refs = [drop_gloss(first[i]["ref"]) for i in ids]
    systems = {n: [drop_gloss(r[i]["events"][-1][3]) for i in ids] for n, r in runs.items()}
    print(kocer.compare(refs, systems, n_boot=10000, seed=42))


if __name__ == "__main__":
    main()
