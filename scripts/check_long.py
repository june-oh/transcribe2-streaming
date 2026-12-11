"""Sliding-window check on long audio: FLEURS-ko test utterances joined into recordings of about 2 minutes
(0.5 s of silence between them), streamed through StreamingTranscriber with its default 30 s window.
Writes results/test/long_window.json (hypothesis and reference per recording) for scoring with kocer.

    python scripts/check_long.py nano 0.64 [n_recordings]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from common import AUDIO_DIR, SR, load_rows  # noqa: E402
from transcribe2_streaming import StreamingTranscriber  # noqa: E402

TARGET_S = 120.0


def main():
    model, thr = sys.argv[1], float(sys.argv[2])
    n_rec = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    rows = load_rows()
    asr = StreamingTranscriber(model, threshold=thr)
    gap = np.zeros(int(0.5 * SR), dtype=np.float32)
    out, i = [], 0
    for _ in range(n_rec):
        parts, refs, ids = [], [], []
        while sum(len(p) for p in parts) / SR < TARGET_S and i < len(rows):
            parts += [sf.read(AUDIO_DIR / f"{rows[i]['utt_id']}.wav", dtype="float32")[0], gap]
            refs.append(rows[i]["text"])
            ids.append(rows[i]["utt_id"])
            i += 1
        audio = np.concatenate(parts)
        t0 = time.perf_counter()
        steps, held, run, longest = [], 0, 0, 0
        for u in asr.stream(audio):
            steps.append(u)
            # held step: the internal text no longer extends what is shown (display rule kept the old text)
            if not u.is_final and asr.text != u.text:
                held, run = held + 1, run + 1
                longest = max(longest, run)
            else:
                run = 0
        dt = time.perf_counter() - t0
        hyp = steps[-1].text
        worst = max(u.compute for u in steps)
        out.append({"utt_ids": ids, "dur": len(audio) / SR, "ref": " ".join(refs), "hyp": hyp,
                    "rtf": dt / (len(audio) / SR), "step_max": worst,
                    "steps": len(steps), "held": held, "held_run_max": longest})
        print(f"{len(audio) / SR:6.1f}s  rtf {dt / (len(audio) / SR):.2f}  max step {worst:.2f}s  held {held}/{len(steps)} (longest run {longest})", flush=True)
    (ROOT / f"results/test/long_window_{model}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                                   encoding="utf-8")


if __name__ == "__main__":
    main()
