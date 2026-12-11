"""Simulate a live stream from a file and print what a listener would see, with timestamps.

    python examples/file_simulation.py speech.wav --model 2b --latency low

The output matches the `transcribe2-stream` command. Use this file as a template
for your own loop.
"""
import argparse

import librosa

from transcribe2_streaming import StreamingTranscriber


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--model", default="nano")
    ap.add_argument("--latency", default="balanced", choices=["low", "balanced", "accurate"])
    args = ap.parse_args()

    audio, _ = librosa.load(args.audio, sr=16000, mono=True)
    asr = StreamingTranscriber(args.model, latency=args.latency)
    for u in asr.stream(audio, chunk=0.1):
        if u.new_text or u.is_final:
            tag = "final" if u.is_final else f"{u.time:5.1f}s"
            print(f"[{tag}] {u.text}")


if __name__ == "__main__":
    main()
