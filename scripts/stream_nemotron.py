"""Cache-aware streaming with nvidia/nemotron-3.5-asr-streaming-0.6b, scored like streaming.py.

Uses the official 🤗 Transformers port named on the model card (the streaming recipe there: a generator of
fixed-size mel chunks fed to model.generate). The generator is pulled lazily, only after the RNN-T decoder has
consumed every encoder frame so far, so the wall time between two pulls is the full cost of one chunk
(features + encoder step + decoding). The final chunk is zero padded to the required size, as NeMo's
CacheAwareStreamingAudioBuffer does. RNN-T output is never revised, so committed == displayed.

Same computation-aware clock as streaming.py: chunk i arrives when its last real sample exists,
emit = max(clock, arrival) + compute. No VAD gate: the NeMo pipeline streams every chunk.

    python scripts/stream_nemotron.py --lookahead 6      # 0,3,6,13 -> chunk 80/320/560/1120 ms (1 is not in the HF port)
    python scripts/stream_nemotron.py --offline
"""
import argparse
import json
import time

import numpy as np
import soundfile as sf
import torch

from common import AUDIO_DIR, LANG as LANG_CODE, ROOT, SR, STREAM_DIR, load_rows

RUNS = STREAM_DIR / "runs"
MODEL_ID = "nvidia/nemotron-3.5-asr-streaming-0.6b"
LANG = {"ko": "ko-KR", "en": "en-US"}[LANG_CODE]


def run_utterance(model, proc, audio, offline):
    dur = len(audio) / SR
    tok = proc.tokenizer
    special = set(tok.all_special_ids) | {model.config.blank_token_id}

    def text(ids):
        return tok.decode([t for t in ids if t not in special], skip_special_tokens=True, group_tokens=False).strip()

    if offline:
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        inputs = proc(audio, sampling_rate=SR, language=LANG, return_tensors="pt").to(model.device, dtype=model.dtype)
        out = model.generate(**inputs, return_dict_in_generate=True)
        torch.cuda.synchronize()
        dt = time.perf_counter() - t0
        s = proc.decode(out.sequences, skip_special_tokens=True)[0].strip()
        return [(dur, dur + dt, dt, s, s)], s

    hop, n_fft = proc.feature_extractor.hop_length, proc.feature_extractor.n_fft
    first_n, per_n = proc.num_samples_first_audio_chunk, proc.num_samples_per_audio_chunk
    first_f, per_f = proc.num_mel_frames_first_audio_chunk, proc.num_mel_frames_per_audio_chunk

    # chunk sample ranges, padded at the end; arrival = last real sample the chunk needs
    spans = [(0, first_n)]
    mel = first_f
    while True:
        start = mel * hop - n_fft // 2
        if start + n_fft // 2 >= len(audio):  # no new real audio left for this chunk's frames
            break
        spans.append((start, start + per_n))
        mel += per_f
    padded = np.zeros(max(e for _, e in spans), dtype=np.float32)
    padded[: len(audio)] = audio
    arrivals = [min(e, len(audio)) / SR for _, e in spans]

    pulls = []  # perf_counter at each pull

    def gen():
        for i, (s, e) in enumerate(spans):
            torch.cuda.synchronize()
            pulls.append(time.perf_counter())
            seg = padded[max(s, 0):e]
            if s < 0:  # lookahead 0: the second chunk's window starts before sample 0
                seg = np.concatenate([np.zeros(-s, dtype=np.float32), seg])
            x = proc(seg, sampling_rate=SR, is_streaming=True, is_first_audio_chunk=i == 0,
                     language=LANG, return_tensors="pt").to(model.device, dtype=model.dtype)
            f = x.input_features
            yield f[:, :first_f, :] if i == 0 else f

    first = proc(padded[:first_n], sampling_rate=SR, is_streaming=True, is_first_audio_chunk=True,
                 language=LANG, return_tensors="pt").to(model.device, dtype=model.dtype)
    kw = {k: v for k, v in first.items() if k != "input_features"}
    out = model.generate(input_features=gen(), return_dict_in_generate=True, **kw)
    torch.cuda.synchronize()
    pulls.append(time.perf_counter())
    final = proc.decode(out.sequences, skip_special_tokens=True)[0].strip()

    # token i was emitted at encoder frame cumsum(durations)[i] - durations[i] (as in processor.decode);
    # frame f belongs to chunk f // (lookahead + 1)
    seq = out.sequences[0].tolist()
    d = out.durations[0]
    frame = (d.cumsum(0) - d).tolist()
    per = proc.default_num_lookahead_tokens + 1
    events, clock = [], 0.0
    for i, arr in enumerate(arrivals):
        dt = pulls[i + 1] - pulls[i]
        clock = max(clock, arr) + dt
        last = i == len(arrivals) - 1
        s = text([t for t, f in zip(seq, frame) if last or f // per <= i])
        events.append((arr, clock, dt, s, s))
    return events, final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lookahead", type=int, default=6)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    from transformers import AutoModelForRNNT, AutoProcessor
    proc = AutoProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForRNNT.from_pretrained(MODEL_ID, device_map="cuda", use_kernels=False).eval()
    if not args.offline:
        proc.set_num_lookahead_tokens(args.lookahead)
    name = "nemotron_offline" if args.offline else f"nemotron_cache_L{args.lookahead}_{proc.streaming_latency_ms}ms"
    rows = load_rows()[: args.limit or None]
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / f"{name}{'_n' + str(args.limit) if args.limit else ''}.jsonl"
    if out.exists():
        print(out.name, "exists, skipped")
        return
    warm = sf.read(AUDIO_DIR / f"{rows[0]['utt_id']}.wav", dtype="float32")[0]
    for _ in range(2):
        run_utterance(model, proc, warm, args.offline)
    tmp, t0, mismatch = out.with_suffix(".tmp"), time.time(), 0
    with torch.inference_mode(), open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
            events, final = run_utterance(model, proc, audio, args.offline)
            mismatch += events[-1][3].replace(" ", "") != final.replace(" ", "")
            f.write(json.dumps({"utt_id": r["utt_id"], "dur": len(audio) / SR, "ref": r["text"],
                                "events": events}, ensure_ascii=False) + "\n")
    tmp.replace(out)
    print(out.name, f"{time.time() - t0:.0f}s", "mismatches, chunked text vs final decode:", mismatch, flush=True)


if __name__ == "__main__":
    main()
