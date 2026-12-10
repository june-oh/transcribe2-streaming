"""Score results/test/long_window_<model>.json with kocer, next to the same utterances streamed one by one.

    cache/kocer-venv/Scripts/python.exe -X utf8 -I scripts/score_long.py nano results/test/runs/<per-utterance run>.jsonl
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import kocer

ROOT = Path(__file__).resolve().parents[1]
LATIN_PAREN = re.compile(r"\(\s*[^()]*[A-Za-z][^()]*\)")


def norm(t):
    return LATIN_PAREN.sub(" ", unicodedata.normalize("NFKC", t)).lower()


def main():
    recs = json.loads((ROOT / f"results/test/long_window_{sys.argv[1]}.json").read_text(encoding="utf-8"))
    per = {u["utt_id"]: u for u in map(json.loads, open(sys.argv[2], encoding="utf-8"))}
    e_long = n_long = e_one = n_one = 0
    for r in recs:
        m = kocer.measure(norm(r["ref"]), norm(r["hyp"]))
        one = kocer.measure(norm(" ".join(per[i]["ref"] for i in r["utt_ids"])),
                            norm(" ".join(per[i]["events"][-1][3] for i in r["utt_ids"])))
        e_long, n_long, e_one, n_one = e_long + m.errors, n_long + m.ref_len, e_one + one.errors, n_one + one.ref_len
        print(f"{r['dur']:6.1f}s  long {m.errors / m.ref_len * 100:5.2f}%  one-by-one {one.errors / one.ref_len * 100:5.2f}%")
    print(f"total  long-window CER {e_long / n_long * 100:.2f}%  utterance-by-utterance {e_one / n_one * 100:.2f}%")


if __name__ == "__main__":
    main()
