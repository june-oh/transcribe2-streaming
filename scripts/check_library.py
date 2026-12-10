"""Check that the pip package gives the same streaming output as the experiment simulator.

Runs StreamingTranscriber over a FLEURS-ko split (fed in 0.1 s pieces) and compares every final text with a run
from scripts/streaming.py that used the same settings.

    python scripts/check_library.py nano 0.64 results/test/runs/nano_alignatt_s0.5_t0.64_k2_pad0.32.jsonl
"""
import json
import sys
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from common import AUDIO_DIR  # noqa: E402  (sets HF_HOME to cache/hf)
from transcribe2_streaming import StreamingTranscriber  # noqa: E402


def main():
    model, thr, ref_path = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3])
    ref = [json.loads(line) for line in open(ref_path, encoding="utf-8")]
    asr = StreamingTranscriber(model, threshold=thr)
    same = 0
    for i, r in enumerate(ref):
        audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
        got = asr.transcribe(audio)
        want = r["events"][-1][3]
        same += got == want
        if got != want:
            print(f"DIFF {r['utt_id']}\n  sim: {want}\n  lib: {got}", flush=True)
        if (i + 1) % 50 == 0:
            print(f"{i + 1}/{len(ref)} identical {same}", flush=True)
    print(f"identical final text: {same}/{len(ref)}")


if __name__ == "__main__":
    main()
