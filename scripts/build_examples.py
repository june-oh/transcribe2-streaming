"""Pick example utterances for the write-up and export their streaming timelines.

Rule (fixed, not hand-picked): test utterances 5-10 s long, sorted by id,
three drawn with random.Random(0). For each, the committed text over audio
time is taken from the frozen test runs of four systems. Audio is copied to
docs/audio/ as MP3 (FLEURS, CC BY 4.0). CER per example uses kocer 0.5.3 with
the same gloss rule as stream_kocer.py, so run it in the scorer environment.
Needs ffmpeg.

    cache/kocer-venv/Scripts/python.exe -I scripts/build_examples.py
"""
import gzip
import json
import random
import re
import subprocess
import unicodedata
from pathlib import Path

import kocer

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results/test/runs"
SYSTEMS = [
    ("2b", "Transcribe 2 2B · balanced", "cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32"),
    ("nano", "Transcribe 2 Nano · balanced", "nano_alignatt_s0.5_t0.64_k2_pad0.32"),
    ("whisper", "Whisper turbo + AlignAtt · 0.64 s", "whisper_turbo_alignatt_s0.5_t0.64_k2"),
    ("nemotron", "Nemotron 3.5 Streaming · 560 ms", "nemotron_cache_L6_560ms"),
]


def load(run):
    with gzip.open(RUNS / f"{run}.jsonl.gz", "rt", encoding="utf-8") as f:
        return {r["utt_id"]: r for r in map(json.loads, f)}


LATIN_PAREN = re.compile(r"\(\s*[^()]*[A-Za-z][^()]*\)")


def drop_gloss(text):
    return LATIN_PAREN.sub(" ", unicodedata.normalize("NFKC", text))


def cer(ref, hyp):
    m = kocer.measure(drop_gloss(ref).lower(), drop_gloss(hyp).lower())
    return m.errors / max(1, m.ref_len)


def main():
    runs = {k: load(r) for k, _, r in SYSTEMS}
    base = runs["2b"]
    pool = sorted(u for u, r in base.items() if 5.0 <= r["dur"] <= 10.0 and all(u in runs[k] for k in runs))
    picked = random.Random(0).sample(pool, 3)
    out = []
    for u in picked:
        r = base[u]
        mp3 = ROOT / f"docs/audio/{u}.mp3"
        if not mp3.exists():
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(ROOT / f"data/fleurs_ko/test/{u}.wav"),
                            "-ac", "1", "-b:a", "48k", str(mp3)], check=True)
        ref = r["ref"]
        item = {"id": u, "dur": r["dur"], "ref": ref, "systems": []}
        for k, label, _ in SYSTEMS:
            ev = runs[k][u]["events"]
            # the package's display rule applied to the logs: hold back an incomplete
            # syllable (trailing U+FFFD) and keep the shown text when a step does not extend it
            steps, last = [], ""
            for i, (arrival, _clock, _dt, committed, _shown) in enumerate(ev):
                text = committed.rstrip(chr(0xFFFD)).strip()
                if i < len(ev) - 1 and not text.startswith(last):
                    text = last
                if text != last:
                    steps.append([round(arrival, 2), text])
                    last = text
            final = steps[-1][1] if steps else ""
            item["systems"].append({"key": k, "label": label, "steps": steps, "cer": round(100 * cer(ref, final), 1)})
        out.append(item)
    dst = ROOT / "docs/examples.json"
    dst.write_text(json.dumps({"rule": "test, 5-10 s, random.Random(0).sample(sorted ids, 3)", "items": out},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(dst, [i["id"] for i in out])


if __name__ == "__main__":
    main()
