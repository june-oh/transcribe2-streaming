<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/logo-light.svg" alt="" width="96" height="96">
  </picture>
</p>

<h1 align="center">transcribe2-streaming</h1>

<p align="center">Live, word-by-word speech recognition from Cohere Transcribe 2.<br>No fine-tuning: an offline model, run as a streaming one.</p>

<p align="center">
  <a href="https://june-oh.github.io/transcribe2-streaming/">Write-up (한국어 / English)</a> ·
  <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md">Experiments</a> ·
  <a href="#python-api">API</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/chart-dark.svg">
  <img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/chart-light.svg" alt="CER against mean delay on FLEURS Korean. Transcribe 2 2B with this package reaches 2.14% CER at 0.26 s. Nano: 3.57% at 0.34 s. Whisper turbo in the same simulator: 3.17% at 0.27 s. Nemotron 3.5 Streaming: 4.53% at 0.25 s. SimulStreaming large-v3: 4.78% at 0.64 s.">
</picture>

[Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) is an offline encoder-decoder ASR model. Its encoder looks at the whole recording, so it normally answers only after the speaker stops. `transcribe2-streaming` turns it into a streaming recognizer that shows text while someone is still talking. Committed text is never rewritten.

## Install

```bash
pip install transcribe2-streaming
```

Python 3.10+, PyTorch 2.4+ and `transformers` 5.27+ (Transcribe 2 support). We strongly recommend a CUDA GPU, because every step re-encodes all the audio received so far. The model weights (Apache-2.0) download from Hugging Face on first use: about 0.9 GB for Nano and 4.1 GB for 2B.

## Quick start

```python
import librosa
from transcribe2_streaming import StreamingTranscriber

asr = StreamingTranscriber("nano")            # or "2b"
audio, _ = librosa.load("speech.wav", sr=16000)

for update in asr.stream(audio):              # simulates a live stream from a file
    if update.new_text:
        print(f"{update.time:5.1f}s  {update.text}")
```

Live input works the same way: push 16 kHz mono float32 chunks of any size as they arrive, and call `finish()` when the speaker is done.

```python
asr = StreamingTranscriber("2b", latency="low")
for chunk in microphone_chunks():             # your audio source
    for update in asr.push(chunk):
        show(update.text)
final = asr.finish()                          # decodes the rest; resets the stream
```

From the command line:

```bash
transcribe2-stream speech.wav --model nano --latency balanced
transcribe2-stream speech.wav --realtime      # feed at speaking speed
transcribe2-stream speech.wav --json          # one JSON object per update
```

## How it works

The package processes audio in steps of 0.5 s. At each step:

1. The audio received so far gets **0.32 s of silence appended**, so the last syllable does not sit on the cut edge of the input.
2. The encoder runs on it again, and the decoder continues greedily after the text already committed.
3. For each new token, the decoder's cross-attention shows which part of the audio the decoder reads. If that point is within the **threshold** of the real end of the audio, the model has not heard the sound fully yet. Decoding stops there, and the next step tries the token again. This is the [AlignAtt](https://arxiv.org/abs/2305.11408) policy.

How this compares with the usual ways to stream an offline model:

| | Fixed cuts | LocalAgreement | Cache-aware | **AlignAtt + silence** |
|---|---|---|---|---|
| Encoder input per step | new piece | everything from the start | new chunk + cache | everything + 0.32 s silence |
| Commit rule | whole piece | prefix shared by two runs | every chunk at once | tokens attending farther than the threshold from the end |
| Retraining | no | no | yes | no |
| Example | Transcribe 2 long-file chunking | [whisper_streaming](https://github.com/ufal/whisper_streaming) | [Nemotron 3.5 ASR Streaming](https://huggingface.co/nvidia/nemotron-3.5-asr-streaming-0.6b) | **this package**; [SimulStreaming](https://github.com/ufal/SimulStreaming) without silence |

On Transcribe 2 2B the stop rule reads six cross-attention heads selected for alignment (the default heads of layer L−2 point at the spoken word only 62% of the time). The [write-up](https://june-oh.github.io/transcribe2-streaming/) explains this with diagrams and compares it with LocalAgreement, cache-aware and fixed-chunk streaming.

## Accuracy

FLEURS Korean test, 382 utterances, CER by [kocer](https://pypi.org/project/kocer/). Delay is the mean time from the end of a spoken word to the moment its characters appear, compute time excluded. Best per column in **bold**, second <ins>underlined</ins>.

| Model | `latency` (threshold, s) | CER (%) | Delay (s) |
|---|---|--:|--:|
| 2B | `low` (0.32) | 2.14 | **0.26** |
| | `balanced` (0.64) | <ins>1.73</ins> | 0.58 |
| | `accurate` (1.28) | **1.52** | 1.22 |
| Nano | `low` (0.32) | 3.57 | <ins>0.34</ins> |
| | `balanced` (0.64) | 3.12 | 0.66 |
| | `accurate` (1.28) | 2.51 | 1.30 |

The same models offline (whole utterance at once): 2B 1.44%, Nano 1.98%. For reference, Nemotron 3.5 ASR Streaming 0.6B reaches 4.53% at 0.25 s on the same set. [EXPERIMENTS.md](https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md) has the full comparison with confidence intervals, the settings we tried and dropped, and the commands to rerun everything.

## Python API

### `StreamingTranscriber(model="nano", **options)`

| Option | Default | Meaning |
|---|---|---|
| `model` | `"nano"` | `"nano"`, `"2b"`, or any Transcribe 2 repo id or local path |
| `language` | `"ko"` | language code passed to the model |
| `latency` | `"balanced"` | `"low"`, `"balanced"` or `"accurate"`: the AlignAtt threshold 0.32 / 0.64 / 1.28 s |
| `threshold` | `None` | threshold in seconds; overrides `latency` |
| `step` | `0.5` | seconds of audio between two decoding steps |
| `pad` | `0.32` | seconds of silence appended before encoding |
| `heads` | `"auto"` | cross-attention heads for the stop rule: `"auto"` (tuned for 2B), `"default"` (layer L−2), or a list of `(layer, head)` |
| `vad` | `True` | wait until [Silero VAD](https://github.com/snakers4/silero-vad) hears speech before decoding |
| `wait_steps` | `2` | steps with speech to wait before the first output |
| `max_window` | `30.0` | seconds of audio kept in the encoder window (see Limits) |
| `device`, `dtype`, `revision` | auto | `cuda` with bfloat16 when available, else `cpu` with float32; pinned model revision |

### Methods

| Method | Returns |
|---|---|
| `push(audio)` | list of `Update` for the steps this audio completed (usually zero or one) |
| `finish()` | final `Update`: decodes the remaining audio without the stop rule, then resets |
| `stream(audio, chunk=0.1)` | iterator of every `Update` for a whole array, as if it arrived live |
| `transcribe(audio)` | the final text of `stream(audio)` |
| `reset()` | forget the current stream |
| `text` | all committed text so far |

`Update` has `time` (seconds of audio received), `text` (all committed text), `new_text` (what this step added), `is_final` and `compute` (seconds spent on the step).

## Limits

- **Measured on Korean only.** The model covers 14 languages, and the package passes `language` through. But we tuned the padding length and the 2B heads on Korean (FLEURS dev) only, and we evaluated no other language.
- **Compute grows with the window.** Each step re-encodes the current window, so a step costs more as an utterance gets longer. After `max_window` seconds, the package drops the audio before the start of the last committed word, and that text becomes final. We joined 51 test utterances into five recordings of about 2 minutes. There, the sliding window gave the same CER as streaming each utterance on its own (2.70%, Nano, `balanced`). The real-time factor was about 0.3 on an RTX 4090. The accuracy table above is per utterance.
- **GPU recommended.** On CPU a step can take longer than the step length, and the text falls behind the speaker.

## Citing the methods

- AlignAtt: Papi, Turchi, Negri. [*AlignAtt: Using Attention-based Audio-Translation Alignments as a Guide for Simultaneous Speech Translation*](https://arxiv.org/abs/2305.11408). Interspeech 2023. Step and threshold defaults follow [NVIDIA NeMo](https://github.com/NVIDIA/NeMo)'s Canary streaming implementation.
- Model: [Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) and [Transcribe 2 Nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano).
- Evaluation data: Conneau et al. [*FLEURS*](https://arxiv.org/abs/2205.12446), 2022.

## License

Code: [Apache-2.0](https://github.com/june-oh/transcribe2-streaming/blob/main/LICENSE). The Transcribe 2 weights are Apache-2.0 as well, and are not included in the package. FLEURS sentences in `results/` are © Google, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
