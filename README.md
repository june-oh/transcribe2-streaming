<h1 align="center">transcribe2-streaming</h1>

<p align="center">Live, word-by-word speech recognition from Cohere Transcribe 2.<br>No fine-tuning: an offline model, run as a streaming one.</p>

<p align="center">
  <a href="https://pypi.org/project/transcribe2-streaming/"><img alt="PyPI" src="https://img.shields.io/pypi/v/transcribe2-streaming"></a>
  <a href="https://github.com/june-oh/transcribe2-streaming/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/june-oh/transcribe2-streaming/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue">
  <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-green"></a>
  <a href="https://june-oh.github.io/transcribe2-streaming/"><img alt="Write-up" src="https://img.shields.io/badge/write--up-한국어%20%7C%20English-informational"></a>
  <a href="https://huggingface.co/spaces/june-oh/transcribe2-streaming"><img alt="Hugging Face Space" src="https://img.shields.io/badge/%F0%9F%A4%97%20Space-demo-yellow"></a>
  <a href="https://colab.research.google.com/github/june-oh/transcribe2-streaming/blob/main/notebooks/demo.ipynb"><img alt="Open in Colab" src="https://colab.research.google.com/assets/colab-badge.svg"></a>
  <a href="https://github.com/sponsors/june-oh"><img alt="Sponsor" src="https://img.shields.io/badge/sponsor-%E2%99%A5-ea4aaa?logo=githubsponsors&logoColor=white"></a>
</p>

<p align="center">
  <b>English</b> · <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/README.ko.md">한국어</a> ·
  <a href="https://june-oh.github.io/transcribe2-streaming/">Write-up</a> ·
  <a href="https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md">Experiments</a> ·
  <a href="#python-api">API</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/demo-dark.svg">
  <img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/demo-light.svg" alt="Animated demo on a FLEURS Korean test sentence. Text from this package (Transcribe 2 2B, latency low) and from Nemotron 3.5 Streaming appears while the 9.6 s of audio arrive.">
</picture>

<sub>A FLEURS Korean test sentence, replayed from the benchmark logs at audio time. The sentence was drawn by a fixed rule, not picked: both systems make one error here. More sentences with audio are in the <a href="https://june-oh.github.io/transcribe2-streaming/#examples">write-up</a>.</sub>

[Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) is an offline encoder-decoder ASR model. Its encoder looks at the whole recording, so it normally answers only after the speaker stops. `transcribe2-streaming` turns it into a streaming recognizer that shows text while someone is still talking. Committed text is never rewritten.

## Install

```bash
pip install transcribe2-streaming
```

For the latest code: `pip install git+https://github.com/june-oh/transcribe2-streaming`.

Python 3.10+, PyTorch 2.4+ and `transformers` 5.27+ (Transcribe 2 support). We strongly recommend a CUDA GPU, because every step re-encodes all the audio received so far. The model weights (Apache-2.0) download from Hugging Face on first use: about 0.9 GB for Nano and 4.3 GB for 2B.

## Try it without installing

- [Hugging Face Space](https://huggingface.co/spaces/june-oh/transcribe2-streaming): upload a clip or use the microphone, and watch the text appear.
- [Colab notebook](https://colab.research.google.com/github/june-oh/transcribe2-streaming/blob/main/notebooks/demo.ipynb): run the package on a free GPU and try your own audio.

## Used in

- [Live Dictation for Paseo](https://github.com/june-oh/paseo-live-dictation) ([plugin page](https://paseo.sh/plugins/june-oh/live-dictation)): a plugin for the Paseo coding-agent app. It puts dictated words into the prompt while you speak, using this package on your own computer.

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

### Output

This is what `examples/file_simulation.py` prints for the sentence in the demo, with `--model 2b --latency low` on an RTX 4090. Each line is one 0.5 s step. Text only grows: committed text is never revised.

```text
[  2.0s] 일본의 핵
[  2.5s] 일본의 핵 관련 정
[  3.0s] 일본의 핵 관련 정보기관
[  3.5s] 일본의 핵 관련 정보기관에 따르면
[  4.0s] 일본의 핵 관련 정보기관에 따르면 방
[  4.5s] 일본의 핵 관련 정보기관에 따르면 방사성 세
[  5.0s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요
[  5.5s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가
[  6.0s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전
[  6.5s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전소에서 검
[  7.0s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전소에서 검출되었다고
[  7.5s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전소에서 검출되었다고 한다
[  8.0s] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전소에서 검출되었다고 한다.
[final] 일본의 핵 관련 정보기관에 따르면 방사성 세슘과 요오드가 발전소에서 검출되었다고 한다.
```

The reference is "일본의 핵 관련 정부 기관에 따르면, ...". The model wrote 정보기관 for 정부 기관.

### Microphone

```bash
pip install sounddevice
python examples/mic.py --model nano --latency low
```

[`examples/`](https://github.com/june-oh/transcribe2-streaming/tree/main/examples) has the microphone loop and the file simulation above.

### Command line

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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/chart-dark.svg">
  <img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/chart-light.svg" alt="CER against mean delay on FLEURS Korean. Transcribe 2 2B with this package reaches 2.14% CER at 0.26 s. Nano: 3.57% at 0.34 s. Whisper turbo in the same simulator: 3.17% at 0.27 s. Nemotron 3.5 Streaming: 4.53% at 0.25 s. SimulStreaming large-v3: 4.78% at 0.64 s.">
</picture>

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

### English

<img src="https://raw.githubusercontent.com/june-oh/transcribe2-streaming/main/docs/assets/results-plot-en.png" width="520" alt="WER against latency on FLEURS English. Transcribe 2 2B: 8.28% at 0.37 s, 7.02% at 0.69 s, 5.46% at 1.34 s. Whisper large-v3-turbo + AlignAtt: 8.58% at 0.84 s to 6.84% at 1.62 s. Nemotron 3.5 Streaming: 11.15% at 0.26 s to 9.64% at 0.65 s. SimulStreaming large-v3: 9.13% at 0.64 s.">

FLEURS English (en_us) test, 647 utterances, WER after Whisper's English text normalizer (the Open ASR Leaderboard convention). The settings are the ones chosen on Korean dev, unchanged: nothing was tuned for English, and the test set was run once. Delay is measured as for Korean; word end times come from the 2B timestamp head.

| Model | `latency` (threshold, s) | WER (%) | Delay (s) |
|---|---|--:|--:|
| 2B | `low` (0.32) | 8.28 | **0.37** |
| | `balanced` (0.64) | 7.02 | 0.69 |
| | `accurate` (1.28) | **5.46** | 1.34 |
| Nano | `low` (0.32) | 8.43 | <ins>0.41</ins> |
| | `balanced` (0.64) | 7.31 | 0.72 |
| | `accurate` (1.28) | <ins>6.33</ins> | 1.39 |

Offline: 2B 4.34%, Nano 5.54%. On the same set, Whisper large-v3-turbo with AlignAtt gets 8.58 to 6.84% at 0.84 to 1.62 s (offline 6.12%), Nemotron 3.5 ASR Streaming 0.6B 11.15 to 9.64% at 0.26 to 0.65 s (offline 9.96%), and SimulStreaming large-v3 9.13% at 0.64 s. Details in [EXPERIMENTS.md](https://github.com/june-oh/transcribe2-streaming/blob/main/EXPERIMENTS.md#english).

## OpenAI-compatible server

`transcribe2-serve` serves `POST /v1/audio/transcriptions` in the format of the OpenAI transcription API. Any OpenAI client can use it after you change its base URL. Each file is decoded offline, the whole recording at once, which is more accurate than the streaming result.

```bash
transcribe2-serve --model 2b --language ko          # http://127.0.0.1:8791/v1
transcribe2-serve --host 0.0.0.0 --api-key SECRET   # reachable from other computers
```

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8791/v1", api_key="local")
text = client.audio.transcriptions.create(file=open("speech.wav", "rb"), model="2b").text
```

- The `model` field picks `nano` or `2b`. Any other name, such as `whisper-1`, uses `--model`. Each model loads on first use and stays in memory.
- SoundFile reads WAV, FLAC, Ogg and other supported recordings directly. For M4A, WebM and other formats that SoundFile cannot read, install FFmpeg on the server and make it available on PATH. The server checks the file contents, ignores the filename and limits fallback decoding to 30 seconds of processing and 50 MiB of decoded PCM. It splits recordings longer than 28 seconds at quiet points.
- `response_format` can be `json` (default), `text`, `verbose_json`, `srt` or `vtt`. The last three hold one segment, because there are no word timings.
- Without `--api-key`, any key works. Requests from web pages (with an `Origin` header) are refused.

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
| `transcribe_offline(audio, language=...)` | offline text for a whole array: no stop rule, audio over 28 s cut at a quiet point. Pass `language=None` to detect it |
| `set_language(language)` | change the language for the next stream; `None` detects it |
| `reset()` | forget the current stream |
| `text` | all committed text so far. For display, use `Update.text`: it holds back a syllable whose bytes are still incomplete |

`Update` has `time` (seconds of audio received), `text` (all committed text), `new_text` (what this step added), `is_final` and `compute` (seconds spent on the step).

## Limits

- **Tuned on Korean, tested on Korean and English.** The model covers 14 languages, and the package passes `language` through. We chose the padding length and the 2B heads on Korean (FLEURS dev) only, and used them unchanged for English. No other language was evaluated.
- **Compute grows with the window.** Each step re-encodes the current window, so a step costs more as an utterance gets longer. After `max_window` seconds, the package drops the audio before the start of the last committed word, and that text becomes final. We joined 51 test utterances into five recordings of about 2 minutes. There, the sliding window gave the same CER as streaming each utterance on its own (2.70%, Nano, `balanced`). The real-time factor was about 0.3 on an RTX 4090. The accuracy table above is per utterance.
- **On a CPU, use Nano with `step=1.5`.** Each step re-encodes the window, and on a CPU one Nano step takes 0.7 to 0.9 s. At the default 0.5 s step, the text falls behind the speaker: the real-time factor was 1.46 in Korean and 1.20 in English on a 20-thread desktop CPU. With `step=1.5` it was 0.47 and 0.32, and accuracy did not change. On 20 Korean and 20 English FLEURS test sentences, Nano scored 5.54% CER on both devices, and 7.66% WER on the GPU against 7.18% on the CPU. Text then arrives a phrase at a time, about 1 to 1.5 s later than on a GPU. 2B is too slow for live use on a CPU. The package does not use Apple's GPU (MPS).

## Citation

If you use this package, please cite it ([CITATION.cff](https://github.com/june-oh/transcribe2-streaming/blob/main/CITATION.cff)) and AlignAtt:

```bibtex
@software{transcribe2_streaming,
  author  = {june-oh},
  title   = {transcribe2-streaming: training-free streaming for Cohere Transcribe 2},
  year    = {2026},
  version = {0.2.0},
  url     = {https://github.com/june-oh/transcribe2-streaming}
}

@inproceedings{papi23_interspeech,
  author    = {Sara Papi and Marco Turchi and Matteo Negri},
  title     = {{AlignAtt: Using Attention-based Audio-Translation Alignments as a Guide for Simultaneous Speech Translation}},
  booktitle = {Proc. Interspeech 2023},
  pages     = {3974--3978},
  year      = {2023},
  doi       = {10.21437/Interspeech.2023-170}
}
```

### Methods and data

- AlignAtt: Papi, Turchi, Negri. [*AlignAtt: Using Attention-based Audio-Translation Alignments as a Guide for Simultaneous Speech Translation*](https://arxiv.org/abs/2305.11408). Interspeech 2023. Step and threshold defaults follow [NVIDIA NeMo](https://github.com/NVIDIA/NeMo)'s Canary streaming implementation.
- Model: [Cohere Transcribe 2](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) and [Transcribe 2 Nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano).
- Evaluation data: Conneau et al. [*FLEURS*](https://arxiv.org/abs/2205.12446), 2022.

## Contributing

Bug reports and results on other languages are welcome. See [CONTRIBUTING.md](https://github.com/june-oh/transcribe2-streaming/blob/main/CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](https://github.com/june-oh/transcribe2-streaming/blob/main/CHANGELOG.md).

## License

Code: [Apache-2.0](https://github.com/june-oh/transcribe2-streaming/blob/main/LICENSE). The Transcribe 2 weights are Apache-2.0 as well, and are not included in the package. FLEURS sentences in `results/` and the audio clips in `docs/audio/` (MP3 copies) are © Google, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
