"""Run the official whisper_streaming (LocalAgreement) and SimulStreaming (AlignAtt) on FLEURS-ko,
scored like streaming.py. Runs in cache/wstream-venv, with the cloned repos imported unchanged.

Feeding follows each repo's own file simulation: with --vac (both READMEs recommend it) audio goes in
0.04 s pieces and process_iter is called after every piece; the processor itself decides when to decode
(after min-chunk-size of buffered speech, or at the end of a voiced segment). Each call is timed on the
same single-worker clock as streaming.py: emit = max(clock, arrival) + compute.

The VAC loads Silero VAD with torch.hub (downloads code from GitHub at run time); here torch.hub.load is
pointed at the same model from the silero-vad pip package instead.

    python -I scripts/stream_official.py ws turbo --step 1.0
    python -I scripts/stream_official.py simul v3 --step 0.5
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(ROOT / "cache/hf"))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np
import soundfile as sf
import torch

SR = 16000
SPLIT = os.environ.get("ASR_SPLIT", "test")
LANG = os.environ.get("ASR_LANG", "ko")  # same switch as common.py
AUDIO_DIR = ROOT / (f"data/fleurs_ko/{SPLIT}" if LANG == "ko" else f"data/fleurs_{LANG}/{SPLIT}")
RUNS = ROOT / (f"results/{SPLIT}" if LANG == "ko" else f"results/{LANG}/{SPLIT}") / "runs"
WS_REPO = ROOT / "_workspace/whisper_streaming"
SIMUL_REPO = ROOT / "_workspace/SimulStreaming"
PT_DIR = ROOT / "cache/whisper_pt"
SIZES = {"turbo": "large-v3-turbo", "v3": "large-v3"}


def patch_hub():
    import silero_vad
    torch.hub.load = lambda *a, **k: (silero_vad.load_silero_vad(), None)


def patch_split_on_unicode():
    """The bundled openai-whisper Tokenizer.split_tokens_on_unicode indexes past the end of the full decode
    on some Korean byte sequences (IndexError, crashes the run). Same logic with a bounds check: an index past
    the end counts as an incomplete character, which hide_incomplete_unicode then holds back."""
    from simulstreaming.whisper.simul_whisper.whisper.tokenizer import Tokenizer

    def split_tokens_on_unicode(self, tokens):
        decoded_full = self.decode_with_timestamps(tokens)
        rc = "�"
        words, word_tokens, current, offset = [], [], [], 0
        for token in tokens:
            current.append(token)
            decoded = self.decode_with_timestamps(current)
            i = offset + decoded.index(rc) if rc in decoded else None
            if i is None or i >= len(decoded_full) or decoded_full[i] == rc:
                words.append(decoded)
                word_tokens.append(current)
                current = []
                offset += len(decoded)
        return words, word_tokens
    Tokenizer.split_tokens_on_unicode = split_tokens_on_unicode


def build(repo, size, step, no_fallback=False):
    patch_hub()
    if repo == "ws":
        sys.path.insert(0, str(WS_REPO))
        import whisper_online as wo
        ap = argparse.ArgumentParser()
        wo.add_shared_args(ap)
        args = ap.parse_args(["--model", SIZES[size], "--lan", LANG, "--backend", "faster-whisper",
                              "--min-chunk-size", str(step), "--vac", "--model_cache_dir", str(ROOT / "cache/hf/fw")])
        asr, online = wo.asr_factory(args, logfile=open(os.devnull, "w"))
        if no_fallback:  # faster-whisper retries low-confidence windows by sampling at T=0.2..1.0; turn that off
            asr.transcribe_kargs["temperature"] = 0.0
        # displayed = committed + the unconfirmed tail of the inner LocalAgreement buffer
        inner = online.online

        def tail():
            return inner.to_flush(inner.transcript_buffer.complete())[2]

        def text_of(o):
            return o[2] if o and o[2] else ""
        return asr, online, tail, text_of, args.vac_chunk_size

    sys.path.insert(0, str(SIMUL_REPO))
    import simulstreaming_whisper as sw
    from simulstreaming.whisper.whisper_streaming import whisper_online_main as wm
    ap = argparse.ArgumentParser()
    wm.processor_args(ap)
    sw.simulwhisper_args(ap)
    args = ap.parse_args(["--model_path", str(PT_DIR / f"{SIZES[size]}.pt"), "--lan", LANG,
                          "--min-chunk-size", str(step), "--vac", "-l", "WARNING"])
    wm.set_logging(args, wm.logger)
    patch_split_on_unicode()
    asr, online = wm.asr_factory(args, sw.simul_asr_factory)

    def text_of(o):
        return o.get("text", "") if o else ""
    return asr, online, (lambda: ""), text_of, args.vac_chunk_size


def run_utterance(online, tail, text_of, piece_s, audio):
    online.init()
    dur, n = len(audio) / SR, int(round(piece_s * SR))
    events, clock, parts = [], 0.0, []

    def timed(arrival, fn):
        nonlocal clock
        start = max(clock, arrival)
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        res = fn()
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        clock = start + dt
        return res, dt

    for beg in range(0, len(audio), n):
        x = audio[beg: beg + n]
        arrival = min(beg + n, len(audio)) / SR

        def work():
            online.insert_audio_chunk(x)
            return online.process_iter()
        o, dt = timed(arrival, work)
        t = text_of(o)
        if t:
            parts.append(t)
        if t or dt > 0.01:  # record calls that did model work; VAD-only calls just advance the clock
            c = "".join(parts).strip()
            events.append((arrival, clock, dt, c, (c + tail()).strip()))
    # End of stream. Skip finish() when the VAC already closed the last voiced segment: a second finish
    # re-emits whisper_streaming's last hypothesis (its finish() does not clear the buffer).
    if online.status == "nonvoice" and not online.is_currently_final:
        o, dt = None, 0.0
    else:
        o, dt = timed(dur, online.finish)
    t = text_of(o)
    if t:
        parts.append(t)
    c = "".join(parts).strip()
    events.append((dur, clock, dt, c, c))
    return events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", choices=["ws", "simul"])
    ap.add_argument("size", choices=list(SIZES))
    ap.add_argument("--step", type=float, default=1.0, help="--min-chunk-size")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-fallback", action="store_true", help="whisper_streaming only: temperature=0 only")
    a = ap.parse_args()

    from common import load_rows
    os.environ.pop("HF_HUB_OFFLINE", None)  # common.py sets it; faster-whisper may need its first download
    rows = load_rows()[: a.limit or None]
    policy = "la2" if a.repo == "ws" else "alignatt"
    name = f"{a.repo}{a.size}_{policy}_s{a.step:g}_vac{'_T0' if a.no_fallback else ''}{'_n' + str(a.limit) if a.limit else ''}"
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / f"{name}.jsonl"
    if out.exists():
        print(out.name, "exists, skipped")
        return
    asr, online, tail, text_of, piece = build(a.repo, a.size, a.step, a.no_fallback)
    warm = sf.read(AUDIO_DIR / f"{rows[0]['utt_id']}.wav", dtype="float32")[0]
    run_utterance(online, tail, text_of, piece, warm)
    tmp, t0 = out.with_suffix(".tmp"), time.time()
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
            events = run_utterance(online, tail, text_of, piece, audio)
            f.write(json.dumps({"utt_id": r["utt_id"], "dur": len(audio) / SR, "ref": r["text"],
                                "events": events}, ensure_ascii=False) + "\n")
    tmp.replace(out)
    print(out.name, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
