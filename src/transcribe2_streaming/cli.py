"""transcribe2-stream: run a file through the streaming recognizer and print what it shows over time."""
import argparse
import json
import sys
import time

from .core import LATENCY, SR, StreamingTranscriber


def main(argv=None):
    ap = argparse.ArgumentParser(prog="transcribe2-stream", description=__doc__)
    ap.add_argument("audio", help="audio file (any format librosa can read)")
    ap.add_argument("--model", default="nano", help='"nano", "2b", or a Hugging Face repo id')
    ap.add_argument("--language", default="ko")
    ap.add_argument("--latency", default="balanced", choices=list(LATENCY))
    ap.add_argument("--threshold", type=float, default=None, help="AlignAtt threshold in seconds (overrides --latency)")
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--pad", type=float, default=0.32)
    ap.add_argument("--realtime", action="store_true", help="feed the audio at speaking speed")
    ap.add_argument("--json", action="store_true", help="one JSON object per update")
    args = ap.parse_args(argv)

    import librosa
    audio, _ = librosa.load(args.audio, sr=SR, mono=True)
    asr = StreamingTranscriber(args.model, language=args.language, latency=args.latency, threshold=args.threshold,
                               step=args.step, pad=args.pad)
    chunk = int(0.1 * SR)
    t0 = time.perf_counter()

    def show(u):
        if args.json:
            print(json.dumps({"time": round(u.time, 3), "text": u.text, "new": u.new_text, "final": u.is_final,
                              "compute": round(u.compute, 4)}, ensure_ascii=False), flush=True)
        elif u.new_text or u.is_final:
            print(f"[{u.time:7.2f}s] {u.text}", flush=True)

    for i in range(0, len(audio), chunk):
        if args.realtime:
            wait = (i + chunk) / SR - (time.perf_counter() - t0)
            if wait > 0:
                time.sleep(wait)
        for u in asr.push(audio[i:i + chunk]):
            show(u)
    show(asr.finish())
    return 0


if __name__ == "__main__":
    sys.exit(main())
