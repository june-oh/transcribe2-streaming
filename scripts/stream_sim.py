"""Simulated streaming: feed each FLEURS utterance as if it arrived in real time.

The stream is cut the way Transcribe 2 cuts long files (feature_extraction_cohere_asr.py):
once `chunk` seconds have arrived, split at the quietest 0.1 s window inside the last `window`
seconds, transcribe the piece on its own, keep the rest for the next piece. Only audio that has
already arrived is used, so the policy is causal. Text is never revised once emitted.

Usage: stream_sim.py <model> <chunk_s> [--window 1.0]   (chunk 0 = whole utterance, offline)
Writes results/stream_sim/<model>_c<chunk>_w<window>.jsonl and prints CER and lag.
"""
import argparse
import json
import time

import numpy as np
import soundfile as sf
import torch
import transformers

from common import AUDIO_DIR, LANG, MODELS, ROOT, SR, load_rows
from textnorm import counts, NORMS

ENERGY_WIN = 1600  # 0.1 s, the same window the Cohere feature extractor uses
MAX_NEW_TOKENS = 448


def split_point(audio, start, end):
    """Quietest 0.1 s window in audio[start:end] (same search as _find_split_point_energy)."""
    seg = audio[start:end]
    if len(seg) <= ENERGY_WIN:
        return end
    best, best_i = float("inf"), 0
    for i in range(0, len(seg) - ENERGY_WIN, ENERGY_WIN):
        e = float(np.sqrt(np.mean(seg[i:i + ENERGY_WIN] ** 2)))
        if e < best:
            best, best_i = e, i
    return start + best_i + ENERGY_WIN // 2


def pieces(audio, chunk, window):
    """(start, end, available_at) in samples; available_at = stream position when the cut is decided."""
    n = len(audio)
    if chunk <= 0:
        return [(0, n, n)]
    c, w = int(chunk * SR), int(window * SR)
    out, start = [], 0
    while start + c < n:
        cut = split_point(audio, max(start, start + c - w), start + c)
        cut = max(start + 1, cut)
        out.append((start, cut, start + c))
        start = cut
    out.append((start, n, n))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=MODELS)
    ap.add_argument("chunk", type=float)
    ap.add_argument("--window", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    window = min(args.window, args.chunk / 2) if args.chunk > 0 else 0.0

    repo, revision, family = MODELS[args.model]
    path = str(ROOT / "cache/hf/hub" / f"models--{repo.replace('/', '--')}" / "snapshots" / revision)
    dtype = torch.bfloat16
    processor = transformers.AutoProcessor.from_pretrained(path)
    model = transformers.AutoModelForSpeechSeq2Seq.from_pretrained(path, dtype=dtype, attn_implementation="sdpa")
    model.to("cuda").eval()

    @torch.inference_mode()
    def transcribe(x):
        if family == "whisper":
            inputs = processor(x, sampling_rate=SR, return_tensors="pt", return_attention_mask=True).to("cuda", dtype=dtype)
            out = model.generate(**inputs, language=LANG, task="transcribe", num_beams=1, do_sample=False,
                                 max_new_tokens=MAX_NEW_TOKENS)
            text = processor.batch_decode(out, skip_special_tokens=True)[0]
        else:
            inputs = processor.apply_transcription_request([x], language=[LANG]).to("cuda", dtype=dtype)
            index = inputs["audio_chunk_index"]
            out = model.generate(**inputs, num_beams=1, do_sample=False, max_new_tokens=MAX_NEW_TOKENS)
            text = processor.decode(out, skip_special_tokens=True, audio_chunk_index=index)
            text = text[0] if isinstance(text, list) else text
        return text.strip()

    rows = load_rows()
    if args.limit:
        rows = rows[:args.limit]
    warm = sf.read(AUDIO_DIR / f"{rows[0]['utt_id']}.wav", dtype="float32")[0]
    for _ in range(3):
        transcribe(warm[:SR * 2])
    torch.cuda.synchronize()

    tag = f"c{args.chunk:g}_w{window:g}"
    out_dir = ROOT / "results/stream_sim"
    out_dir.mkdir(parents=True, exist_ok=True)
    cs, lag_end, lag_mid, compute, n_pieces = [], [], [], [], 0
    with open(out_dir / f"{args.model}_{tag}.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
            parts = []
            for start, end, avail in pieces(audio, args.chunk, window):
                if end - start < SR // 10 and parts:  # under 0.1 s of leftover audio: nothing to say
                    continue
                t0 = time.perf_counter()
                text = transcribe(audio[start:end])
                torch.cuda.synchronize()
                dt = time.perf_counter() - t0
                emit = avail / SR + dt  # stream time at which this text is shown
                parts.append({"start": start / SR, "end": end / SR, "emit": emit, "compute": dt, "text": text})
                lag_end.append(emit - end / SR)
                lag_mid.append(emit - (start + end) / 2 / SR)
                compute.append(dt)
            n_pieces += len(parts)
            pred = " ".join(p["text"] for p in parts if p["text"])
            cs.append(counts(NORMS["noparen"](r["text"]), NORMS["noparen"](pred)))
            f.write(json.dumps({"utt_id": r["utt_id"], "ref": r["text"], "pred": pred, "pieces": parts},
                               ensure_ascii=False) + "\n")

    errors = sum(c["sub"] + c["del"] + c["ins"] for c in cs)
    summary = {
        "model": args.model, "chunk_s": args.chunk, "window_s": window, "utts": len(rows), "pieces": n_pieces,
        "cer_noparen": errors / sum(c["n_ref"] for c in cs),
        "lag_end_mean_s": float(np.mean(lag_end)), "lag_mid_mean_s": float(np.mean(lag_mid)),
        "compute_mean_s": float(np.mean(compute)), "compute_p95_s": float(np.percentile(compute, 95)),
    }
    with open(out_dir / "summary.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(summary) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
