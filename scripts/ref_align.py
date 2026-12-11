"""Word times of the FLEURS reference texts, the yardstick for streaming latency.

The reference text (not a model output) is force-aligned on the audio with Transcribe 2 (2B)'s word timestamp
head (CTC, refined by its word boundary head). Writes results/<split>/ref_words.json:
{utt_id: [[word, start_s, end_s], ...]}.
"""
import json

import soundfile as sf
import torch
import transformers

from common import AUDIO_DIR, LANG, MODELS, ROOT, STREAM_DIR, load_rows

repo, rev, _ = MODELS["cohere2b"]
path = str(ROOT / "cache/hf/hub" / f"models--{repo.replace('/', '--')}" / "snapshots" / rev)
proc = transformers.AutoProcessor.from_pretrained(path)
model = transformers.AutoModelForSpeechSeq2Seq.from_pretrained(path, dtype=torch.bfloat16).to("cuda").eval()

out_path = STREAM_DIR / "ref_words.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
result, missing = {}, 0
with torch.inference_mode():
    for r in load_rows():
        audio = sf.read(AUDIO_DIR / f"{r['utt_id']}.wav", dtype="float32")[0]
        inputs = proc.apply_transcription_request([audio], language=[LANG]).to("cuda", dtype=torch.bfloat16)
        index = inputs.pop("audio_chunk_index")
        out = model.generate(**inputs, num_beams=1, do_sample=False, max_new_tokens=4, return_alignment_logits=True)
        aligned = proc.align_word_timestamps(r["text"], out.alignment_logits, inputs["attention_mask"], language=LANG,
                                             audio_chunk_index=index)
        words = []
        for w in aligned["chunks"]:
            ts = w.get("timestamp")
            if ts is None or ts[0] is None:
                missing += 1
                words.append([w["text"], None, None])
            else:
                words.append([w["text"], round(float(ts[0]), 3), round(float(ts[1]), 3)])
        result[r["utt_id"]] = words
out_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
print("utterances", len(result), "words", sum(map(len, result.values())), "untimed", missing)
