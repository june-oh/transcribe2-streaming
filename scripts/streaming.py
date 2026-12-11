"""Streaming ASR policies on offline encoder-decoder models, simulated on FLEURS ko test.

Audio arrives in steps of `--step` seconds. At each step the encoder sees the utterance so far (left context
from its start: the longest FLEURS ko test utterance is 25.8 s, under Transcribe 2's 35 s window), and the decoder
continues from the tokens already committed (forced prefix). Committed text is never revised.

Policies
  offline   one pass on the whole utterance after it has fully arrived (reference point)
  alignatt  NeMo Canary AlignAtt: emit tokens while the decoder's cross-attention (layer -2, mean of heads; for
            Whisper its alignment heads) points at least --thr seconds before the end of the audio received.
            NeMo defaults: thr 8 frames (0.64 s), first 8 frames excluded as attention sink, wait 2 steps.
  waitk     NeMo Canary Wait-k: wait k steps, then one token per step; the rest at the end of the utterance.
  la2       LocalAgreement-2 (Whisper-Streaming): re-decode each step, commit the prefix on which two consecutive
            hypotheses agree (token level). The unagreed tail is shown as a tentative partial.
  cut       Transcribe 2's long-file splitting at a short length: independent pieces cut at the quietest
            0.1 s within the last second once --step seconds have arrived (no shared context).

Streaming policies (alignatt, waitk, la2) start decoding only once a causal Silero VAD reports speech; cut skips
pieces in which the VAD finds no speech.

Timing is computation-aware: one worker handles the steps in order, a step starts when its audio has arrived
and the previous step is done, and its text is shown when it finishes. Computation-unaware times (text shown at
arrival) are kept as well.

Usage: streaming.py <model> <policy> [--step 1.0] [--thr 0.64] [--k 2] [--limit N]
Writes results/<split>/runs/<model>_<policy>_<params>.jsonl (one line per utterance).
"""
import argparse
import json
import time

import numpy as np
import soundfile as sf
import torch
import transformers

from common import AUDIO_DIR, LANG, MODELS, ROOT, SR, STREAM_DIR, load_rows

RUNS = STREAM_DIR / "runs"
_VAD = None


def vad_onset(audio):
    """When a causal Silero VAD (VADIterator, 32 ms frames) first reports speech, in seconds; None if never.
    Streaming policies do not decode before it, as whisper_streaming and SimulStreaming gate on VAD."""
    global _VAD
    import silero_vad
    if _VAD is None:
        _VAD = silero_vad.VADIterator(silero_vad.load_silero_vad(), sampling_rate=SR)
    _VAD.reset_states()
    x = torch.from_numpy(audio)
    for i in range(0, len(x) - 512 + 1, 512):
        if _VAD(x[i:i + 512]):
            return (i + 512) / SR
    return None
TOKENS_PER_S = 15  # cap on generated tokens per second of audio, against runaway loops


class Backend:
    def __init__(self, name):
        repo, rev, family = MODELS[name]
        path = str(ROOT / "cache/hf/hub" / f"models--{repo.replace('/', '--')}" / "snapshots" / rev)
        self.family = family
        self.proc = transformers.AutoProcessor.from_pretrained(path)
        self.model = transformers.AutoModelForSpeechSeq2Seq.from_pretrained(
            path, dtype=torch.bfloat16, attn_implementation="eager").to("cuda").eval()
        if family == "whisper":
            g = self.model.generation_config
            self.prompt = [g.decoder_start_token_id, g.lang_to_id[f"<|{LANG}|>"], g.task_to_id["transcribe"],
                           g.no_timestamps_token_id]
            self.eos = g.eos_token_id
            self.frame_s = 0.02
            self.heads = [tuple(h) for h in g.alignment_heads]
        else:
            probe = self.proc.apply_transcription_request([np.zeros(SR, dtype=np.float32)], language=[LANG])
            self.prompt = probe["decoder_input_ids"][0].tolist()
            self.eos = self.proc.tokenizer.eos_token_id
            self.frame_s = 0.08
            layer = self.model.config.decoder_config.num_hidden_layers - 2  # NeMo xatt_scores_layer = -2
            self.heads = [(layer, h) for h in range(self.model.config.decoder_config.num_attention_heads)]

    @torch.inference_mode()
    def encode(self, audio):
        """Encoder output for the audio received so far, and its number of valid frames."""
        if self.family == "whisper":
            feats = self.proc.feature_extractor(audio, sampling_rate=SR, return_tensors="pt").input_features
            enc = self.model.model.encoder(feats.to("cuda", torch.bfloat16))
            return (enc.last_hidden_state,), int(round(len(audio) / SR / self.frame_s))
        inputs = self.proc.apply_transcription_request([audio], language=[LANG]).to("cuda", dtype=torch.bfloat16)
        enc = self.model.model.encoder(inputs["input_features"], attention_mask=inputs["attention_mask"])
        return enc, int(enc.last_hidden_state.shape[1])

    @torch.inference_mode()
    def step(self, enc, ids, cache, need_margin=False):
        """Feed `ids`; return the next greedy token, the frame its cross-attention points at, the cache."""
        x = torch.tensor([ids], device="cuda")
        if self.family == "whisper":
            out = self.model(encoder_outputs=enc, decoder_input_ids=x, past_key_values=cache, use_cache=True,
                             output_attentions=True)
            cache = out.past_key_values
        else:
            out = self.model(encoder_outputs=enc, decoder_input_ids=x, cache=cache, use_cache=True,
                             output_attentions=True)
            cache = out.cache
        att = torch.stack([out.cross_attentions[l][0, h, -1].float() for l, h in self.heads]).mean(0)
        tok = int(out.logits[0, -1].argmax())
        margin = None
        if need_margin:  # confidence-margin stop rule; only computed when used (extra GPU syncs per token)
            p = out.logits[0, -1].float().softmax(-1)
            p_eos = float(p[self.eos])
            p[self.eos] = 0
            margin = float(p.max()) - p_eos
        return tok, att, cache, margin

    def word_start(self, tok_id):
        """True if the token opens a new space-delimited word (eojeol)."""
        piece = self.proc.tokenizer.convert_ids_to_tokens(tok_id)
        return piece.startswith("▁") or piece.startswith("Ġ")

    def text(self, ids):
        return self.proc.tokenizer.decode(ids, skip_special_tokens=True).strip()


def decode(be, enc, n_frames, committed, max_new, stop=None, margin=None):
    """Greedy continuation of prompt + committed. Returns (tokens, reached_eos).
    margin: also stop when p(best non-EOS) - p(EOS) < margin (not used on the final step)."""
    feed, cache, out = be.prompt + committed, None, []
    for _ in range(max(0, max_new)):
        tok, att, cache, m = be.step(enc, feed, cache, need_margin=margin is not None)
        if tok == be.eos:
            return out, True
        if stop is not None and stop(att, n_frames):
            return out, False
        if margin is not None and m < margin:
            return out, False
        out.append(tok)
        feed = [tok]
    return out, False


def alignatt_stop(thr_frames, sink_frames):
    def stop(att, n_frames):
        sink = sink_frames if att.shape[0] > sink_frames else att.shape[0] // 2
        most = int(att[sink:].argmax()) + sink
        return n_frames - (most + 1) < thr_frames  # attends too close to (or past) the end of the received audio
    return stop


def cut_pieces(audio, chunk):
    from stream_sim import pieces
    return pieces(audio, chunk, min(1.0, chunk / 2))


def run_utterance(be, audio, args):
    dur = len(audio) / SR
    events = []  # (arrival_s, emit_s, compute_s, committed_text, display_text)
    clock = 0.0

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

    if args.policy == "offline":
        def full():
            enc, n = be.encode(audio)
            return decode(be, enc, n, [], int(TOKENS_PER_S * dur) + 10)[0]
        toks, dt = timed(dur, full)
        events.append((dur, clock, dt, be.text(toks), be.text(toks)))
        return events

    if args.policy == "cut":
        texts = []
        for start, end, avail in cut_pieces(audio, args.step):
            arrival = avail / SR
            if end - start < SR // 10 and texts:
                continue
            if vad_onset(audio[start:end]) is None:
                continue  # no speech in this piece (same VAD as the other streaming policies)

            def piece():
                enc, n = be.encode(audio[start:end])
                return decode(be, enc, n, [], int(TOKENS_PER_S * (end - start) / SR) + 10)[0]
            toks, dt = timed(arrival, piece)
            texts.append(be.text(toks))
            shown = " ".join(t for t in texts if t)
            events.append((arrival, clock, dt, shown, shown))
        return events

    n_steps = int(np.ceil(dur / args.step - 1e-9))
    committed, prev_tail = [], None
    onset = vad_onset(audio)
    onset = dur if onset is None else onset
    speech_steps = 0
    stop = alignatt_stop(round(args.thr / be.frame_s), round(0.64 / be.frame_s)) if args.policy == "alignatt" else None
    for j in range(1, n_steps + 1):
        arrival = min(j * args.step, dur)
        last = j == n_steps
        if arrival < onset and not last:
            continue  # no speech detected yet
        speech_steps += 1
        if args.policy in ("alignatt", "waitk") and speech_steps < args.k and not last:
            continue  # initial wait (NeMo waitk_lagging), counted from the first step with speech

        def work():
            x = audio[: int(arrival * SR)]
            if args.pad and not last:  # right-pad the partial audio with silence; stop rule keeps the real end
                x = np.concatenate([x, np.zeros(int(args.pad * SR), dtype=np.float32)])
            enc, n = be.encode(x)
            if args.pad and not last:
                n = min(n, int(round(arrival / be.frame_s)))
            budget = int(TOKENS_PER_S * arrival) + 10 - len(committed)
            if last:
                return decode(be, enc, n, committed, budget)
            if args.policy == "alignatt":
                cap = max(1, int(10 * args.step))  # NeMo max_tokens_per_one_second x step
                return decode(be, enc, n, committed, min(budget + 10 * args.hold, cap + 10 * args.hold), stop,
                              args.eos_margin)
            if args.policy == "waitk":
                return decode(be, enc, n, committed, min(budget, 1))
            return decode(be, enc, n, committed, budget)  # la2: full re-decode

        (toks, eos), dt = timed(arrival, work)
        tail = []
        if last:
            committed += toks
        elif args.policy == "la2":
            agree = 0
            if prev_tail is not None:
                while agree < min(len(toks), len(prev_tail)) and toks[agree] == prev_tail[agree]:
                    agree += 1
            committed += toks[:agree]
            prev_tail, tail = toks[agree:], toks[agree:]
        elif args.hold and args.policy == "alignatt":
            # commit only whole eojeols: hold back the last `hold` word(s), re-decoded at the next step
            starts = [i for i, t in enumerate(toks) if be.word_start(t)]
            cut = starts[-args.hold] if len(starts) >= args.hold else 0
            committed += toks[:cut]
            tail = toks[cut:]
        elif not eos or toks:
            committed += toks
        events.append((arrival, clock, dt, be.text(committed), be.text(committed + tail)))
    return events


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model", choices=MODELS)
    ap.add_argument("policy", choices=["offline", "alignatt", "waitk", "la2", "cut"])
    ap.add_argument("--step", type=float, default=1.0)
    ap.add_argument("--thr", type=float, default=0.64)
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    # improvements (off by default, so earlier runs keep their meaning)
    ap.add_argument("--hold", type=int, default=0, help="alignatt: hold back the last N eojeols")
    ap.add_argument("--eos-margin", type=float, default=None, help="alignatt: stop if p(best)-p(EOS) < this")
    ap.add_argument("--heads", default=None, help="head set name from results/dev/heads_<model>.json")
    ap.add_argument("--pad", type=float, default=0.0, help="right-pad partial audio with this much silence (s)")
    args = ap.parse_args()

    rows = load_rows()[: args.limit or None]
    be = None
    tag = {"offline": "", "cut": f"_c{args.step:g}", "la2": f"_s{args.step:g}",
           "waitk": f"_s{args.step:g}_k{args.k}", "alignatt": f"_s{args.step:g}_t{args.thr:g}_k{args.k}"}[args.policy]
    RUNS.mkdir(parents=True, exist_ok=True)
    extra = "".join([f"_hold{args.hold}" if args.hold else "",
                     f"_em{args.eos_margin:g}" if args.eos_margin is not None else "",
                     f"_hd{args.heads}" if args.heads else "", f"_pad{args.pad:g}" if args.pad else ""])
    out = RUNS / f"{args.model}_{args.policy}{tag}{extra}{'_n' + str(args.limit) if args.limit else ''}.jsonl"
    if out.exists():
        print(out.name, "exists, skipped")
        return
    tmp = out.with_suffix(".tmp")
    be = Backend(args.model)
    if args.heads:  # tuned on the dev split only
        sets = json.loads((ROOT / f"results/dev/heads_{args.model}.json").read_text(encoding="utf-8"))["sets"]
        be.heads = [tuple(h) for h in sets[args.heads]["heads"]]
    warm = sf.read(AUDIO_DIR / f"{rows[0]['utt_id']}.wav", dtype="float32")[0]
    for _ in range(3):
        enc, n = be.encode(warm)
        decode(be, enc, n, [], 20)
    t0 = time.time()
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
            events = run_utterance(be, audio, args)
            f.write(json.dumps({"utt_id": r["utt_id"], "dur": len(audio) / SR, "ref": r["text"],
                                "events": events}, ensure_ascii=False) + "\n")
    tmp.replace(out)
    print(out.name, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
