"""Pick Transcribe 2 cross-attention heads for AlignAtt on the dev split.

Transcribe 2 ships no alignment_heads (Whisper does), so AlignAtt has defaulted to the mean of all heads of
decoder layer L-2 (NeMo's xatt_scores_layer=-2). Here the reference text is teacher-forced over the full
audio; for every head, the argmax frame of each token is checked against the token's reference eojeol span
(ref_words.json, from the 2B aligner). Heads are ranked by that hit rate; head sets (top-k, mean of weights)
are scored the same way. Writes results/dev/heads_<model>.json.

    ASR_SPLIT=dev python scripts/stream_heads.py nano
"""
import json
import sys

import numpy as np
import soundfile as sf
import torch

from common import AUDIO_DIR, STREAM_DIR, load_rows
from streaming import Backend

TOL = 0.12  # seconds of slack around the eojeol span


@torch.inference_mode()
def main():
    name = sys.argv[1]
    be = Backend(name)
    tok = be.proc.tokenizer
    ref_words = json.loads((STREAM_DIR / "ref_words.json").read_text(encoding="utf-8"))
    n_layers = be.model.config.decoder_config.num_hidden_layers
    n_heads = be.model.config.decoder_config.num_attention_heads
    per_token = []  # (argmax frame per head [L*H], mean-weights per head [L*H, T] stays per utt), span
    hits = np.zeros((n_layers, n_heads))
    sets = {}
    n_tok = 0
    rows = load_rows()
    heads_att = []
    for r in rows:
        words = ref_words[r["utt_id"]]
        audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
        enc, n_frames = be.encode(audio)
        ids = tok(r["text"], add_special_tokens=False)["input_ids"]
        pieces = tok.convert_ids_to_tokens(ids)
        widx, w = [], -1
        for p in pieces:
            if p.startswith("▁") or w < 0:
                w += 1
            widx.append(min(w, len(words) - 1))
        x = torch.tensor([be.prompt + ids], device="cuda")
        out = be.model(encoder_outputs=enc, decoder_input_ids=x, output_attentions=True)
        # attention of the position that predicts token i is at index len(prompt)-1+i
        p0 = len(be.prompt) - 1
        att = torch.stack([a[0, :, p0:p0 + len(ids), :n_frames].float() for a in out.cross_attentions])  # L,H,T,F
        t = (att.argmax(-1).cpu().numpy() + 0.5) * be.frame_s  # L,H,T
        lo = np.array([words[i][1] - TOL for i in widx])
        hi = np.array([words[i][2] + TOL for i in widx])
        hits += ((t >= lo) & (t <= hi)).sum(-1)
        n_tok += len(ids)
        heads_att.append((att.cpu(), lo, hi))
    score = hits / n_tok
    order = sorted(((score[l, h], l, h) for l in range(n_layers) for h in range(n_heads)), reverse=True)
    default = [(n_layers - 2, h) for h in range(n_heads)]
    cand = {"default_L-2_all": default, "all": [(l, h) for l in range(n_layers) for h in range(n_heads)]}
    for k in (1, 2, 3, 4, 6, 8):
        cand[f"top{k}"] = [(l, h) for _, l, h in order[:k]]
    for key, hs in cand.items():
        hit = 0
        for att, lo, hi in heads_att:
            m = torch.stack([att[l, h] for l, h in hs]).mean(0)  # T,F
            t = (m.argmax(-1).numpy() + 0.5) * be.frame_s
            hit += ((t >= lo) & (t <= hi)).sum()
        sets[key] = {"heads": hs, "hit": hit / n_tok}
    out = {"model": name, "tokens": n_tok, "tol_s": TOL,
           "per_head": [{"layer": l, "head": h, "hit": float(s)} for s, l, h in order], "sets": sets}
    (STREAM_DIR / f"heads_{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(name, "tokens", n_tok)
    for s, l, h in order[:10]:
        print(f"  L{l} H{h}: {s:.3f}")
    for k, v in sets.items():
        print(f"  {k:16s} {v['hit']:.3f}")


if __name__ == "__main__":
    main()
