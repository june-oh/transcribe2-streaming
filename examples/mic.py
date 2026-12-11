"""Live transcription from the default microphone.

    pip install transcribe2-streaming sounddevice
    python examples/mic.py --model nano --latency low

Speak, then press Ctrl+C. Each line shows the committed text so far. Committed
text is never revised, so the line only grows.
"""
import argparse
import queue

import sounddevice as sd

from transcribe2_streaming import StreamingTranscriber

SR = 16000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="nano")
    ap.add_argument("--language", default="ko")
    ap.add_argument("--latency", default="balanced", choices=["low", "balanced", "accurate"])
    args = ap.parse_args()

    asr = StreamingTranscriber(args.model, language=args.language, latency=args.latency)
    chunks = queue.Queue()

    def on_audio(indata, frames, time_info, status):
        chunks.put(indata[:, 0].copy())

    print("Listening. Press Ctrl+C to stop.")
    with sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=int(0.1 * SR), callback=on_audio):
        try:
            while True:
                for u in asr.push(chunks.get()):
                    if u.new_text:
                        print(f"[{u.time:6.1f}s] {u.text}", flush=True)
        except KeyboardInterrupt:
            pass
    while not chunks.empty():
        asr.push(chunks.get())
    print("final:", asr.finish().text)


if __name__ == "__main__":
    main()
