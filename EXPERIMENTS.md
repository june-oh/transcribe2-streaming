# Experiments

We chose the defaults of `transcribe2-streaming` on a dev split and compared the package with other streaming systems. You can rerun everything here from this repository. The package lives in [`src/`](src/), and the [README](README.md) documents it.

**Write-up (Korean, with an English switch): https://june-oh.github.io/transcribe2-streaming/**

Setup in one paragraph: audio arrives in 0.5 s steps. At each step the encoder runs again on all audio so far. The decoder continues after the committed text, and the AlignAtt rule stops it. We chose two inference-time settings on the dev split:

- **Silence padding (`pad=0.32`).** Before encoding, the package appends 0.32 s of zeros to the partial audio. Without it, the last syllables sit on the edge of the input and get committed wrong. Whisper always pads its input to 30 s, so it is less sensitive to this.
- **Head selection (2B only).** AlignAtt usually averages all heads of decoder layer L−2. On 2B those heads point at the spoken word only 62% of the time. Six heads picked on dev with a teacher-forced reference hit about 97%. On Nano the default already hits 95%.

## Results

FLEURS Korean test, 382 utterances. [kocer](https://pypi.org/project/kocer/) 0.5.3 scores CER. It drops Latin glosses in parentheses and reads digits and Hangul numerals alike. Delay is the mean over characters of (time shown − end of the reference word), computation-unaware. All AlignAtt runs in our simulator use a 0.5 s step. The official SimulStreaming runs use their own minimum chunk (0.5 or 1.0 s).

### Before and after, same threshold

| Model | AlignAtt thr | Before: CER / delay | After: CER / delay | Δ CER, 95% CI |
|---|---|---|---|---|
| Nano | 0.32 s | 4.63% / 0.22 s | 3.57% / 0.34 s | −1.06 [−1.85, −0.48] |
| Nano | 0.64 s | 3.75% / 0.56 s | 3.12% / 0.66 s | −0.63 [−1.38, −0.14] |
| Nano | 1.28 s | 2.79% / 1.25 s | 2.51% / 1.30 s | −0.28 [−0.93, +0.09] |
| 2B | 0.32 s | 2.70% / 0.19 s | 2.14% / 0.26 s | −0.56 [−0.95, −0.24] |
| 2B | 0.64 s | 1.84% / 0.56 s | 1.73% / 0.58 s | −0.10 [−0.25, +0.03] |
| 2B | 1.28 s | 1.62% / 1.24 s | 1.52% / 1.22 s | −0.09 [−0.19, −0.01] |

Paired bootstrap with `kocer.compare`, 10,000 resamples, seed 42 (set in `scripts/stream_compare.py`; output in [results/test/compare.txt](results/test/compare.txt)). Padding adds about 0.1 s of delay at the lowest threshold, but it is worth more than that: Nano with padding at thr 0.32 (3.57%, 0.34 s) beats Nano without it at thr 0.64 (3.75%, 0.56 s).

### Against other streaming systems

| System | Setting | CER (%) ↓ | Delay (s) ↓ |
|---|---|--:|--:|
| *This package (Transcribe 2 + AlignAtt + silence)* | | | |
| Transcribe 2 2B | thr 0.32, pad, top6 | <ins>2.14</ins> | 0.26 |
| | thr 0.64, pad, top6 | **1.73** | 0.58 |
| Transcribe 2 Nano | thr 0.32, pad | 3.57 | 0.34 |
| | thr 0.64, pad | 3.12 | 0.66 |
| *Same simulator (AlignAtt, no padding)* | | | |
| Whisper large-v3-turbo | thr 0.32 | 3.17 | 0.27 |
| | thr 0.64 | 2.77 | 0.59 |
| *Trained for streaming (cache-aware)* | | | |
| Nemotron 3.5 ASR Streaming 0.6B | chunk 80 ms | 5.13 | **0.09** |
| | chunk 320 ms | 4.71 | <ins>0.15</ins> |
| | chunk 560 ms | 4.53 | 0.25 |
| | chunk 1120 ms | 4.47 | 0.50 |
| *Official implementations (min chunk 1.0 s, VAC)* | | | |
| SimulStreaming large-v3 | AlignAtt | 4.78 | 0.64 |
| SimulStreaming large-v3-turbo | AlignAtt | 7.91 | 0.71 |
| whisper_streaming large-v3-turbo | LocalAgreement-2 | 23.17 | 1.69 |

Best per column in **bold**, second <ins>underlined</ins>.

Offline references on the same set: 2B 1.44%, Nano 1.98%, Whisper turbo 2.08%, Nemotron 4.72%.

Paired differences, 95% CI:

- Nano (thr 0.32) vs Nemotron 560 ms: −0.96 [−1.64, −0.13].
- 2B (thr 0.32) vs Whisper turbo (thr 0.32): −1.03 [−1.37, −0.71].
- 2B (thr 0.64) vs SimulStreaming large-v3: −3.05 [−4.04, −2.19].
- Nano after (thr 0.64) vs Whisper turbo (thr 0.64): no significant difference.

The full table, with first-token latency, final lag, LAAL, RTF and erasure, is in [results/test/summary.csv](results/test/summary.csv) and [results/test/kocer.csv](results/test/kocer.csv).

### What did not help (dev split)

| Change | Nano, thr 0.64 (dev CER / delay) |
|---|---|
| Baseline | 3.42% / 0.56 s |
| Pad 0.16 / **0.32** / 0.64 / 1.28 s | 3.00 / **2.86** / 3.04 / 3.16% |
| Hold back the last eojeol | 2.71% / 1.11 s. At matched delay (thr 0.16 + hold): 3.48% / 0.63 s, worse than padding. |
| Stop if p(best) − p(EOS) < 0.5 | 3.30% / 0.88 s |
| Top-2 heads (Nano) | 3.53% / 0.53 s |

Dev is FLEURS-ko dev, 226 utterances, with no sentence shared with test. We chose every setting on dev and ran the final configurations on test once. The full list is in [results/dev/](results/dev/).

### Caveats

- **Delay is computation-unaware.** The simulator also records a computation-aware clock (one worker: a step starts when its audio arrives and the previous step ends). That clock was not stable across sessions on the same machine: Nano at threshold 0.64 without padding measured RTF 0.11 in the test session (`nano_alignatt_s0.5_t0.64_k2`) and 0.23 in the dev session. We cannot separate drift from a real cost difference, so the tables use the unaware delay. The aware columns (`delay_mean`, `laal`) are in `summary.csv`, but compare them only between runs from the same session.
- Re-encoding the full prefix every step costs O(n²) over an utterance. FLEURS test utterances are under 26 s (dev: under 30 s), which fits the 35 s that Transcribe 2 takes in one piece ([model card](https://huggingface.co/CohereLabs/cohere-transcribe-2.0)). For longer audio the package slides its window. See [Long audio](#long-audio).
- whisper_streaming with faster-whisper uses beam 5 with temperature fallback, and on Korean it often produced garbage. With fallback off (`--no-fallback`) it got worse: 86.9%. We report the repo defaults.
- SimulStreaming ran without a CIF end-of-word model, in its `always_fire` mode.

## English

FLEURS English (en_us) test, 647 utterances (1.77 h, longest 29.3 s). Every setting is the one chosen on **Korean** dev, including the six 2B heads; nothing was tuned for English, and the test set was run once. WER is computed after Whisper's `EnglishTextNormalizer` (the Open ASR Leaderboard convention). Delay is computation-unaware, as for Korean, with reference word end times from the 2B timestamp head (`ref_align.py`).

| System | Setting | WER (%) ↓ | Delay (s) ↓ |
|---|---|--:|--:|
| *This package* | | | |
| Transcribe 2 2B | thr 0.32, pad, top6 | 8.28 | 0.37 |
| | thr 0.64, pad, top6 | 7.02 | 0.69 |
| | thr 1.28, pad, top6 | **5.46** | 1.34 |
| Transcribe 2 Nano | thr 0.32, pad | 8.43 | 0.41 |
| | thr 0.64, pad | 7.31 | 0.72 |
| | thr 1.28, pad | <ins>6.33</ins> | 1.39 |
| *Same simulator (AlignAtt, no padding)* | | | |
| Whisper large-v3-turbo | thr 0.32 | 8.58 | 0.84 |
| | thr 0.64 | 7.47 | 1.09 |
| | thr 1.28 | 6.84 | 1.62 |
| *Trained for streaming (cache-aware)* | | | |
| Nemotron 3.5 ASR Streaming 0.6B | chunk 80 ms | 11.15 | **0.26** |
| | chunk 320 ms | 9.97 | <ins>0.31</ins> |
| | chunk 560 ms | 9.97 | 0.39 |
| | chunk 1120 ms | 9.64 | 0.65 |
| *Official implementation (min chunk 1.0 s, VAC)* | | | |
| SimulStreaming large-v3 | AlignAtt | 9.13 | 0.64 |

Offline references on the same set: 2B 4.34%, Nano 5.54%, Whisper turbo 6.12%, Nemotron 9.96%.

Notes:

- At every threshold 2B is more accurate than Whisper turbo and shows text 0.3 to 0.5 s sooner. Whisper's English delay (0.84 s at thr 0.32) is much longer than its Korean delay (0.27 s); we did not investigate why.
- Delays are about 0.1 s longer than in Korean for our models at the same threshold.
- The normalizer deletes text in parentheses. In six utterances 2B at thr 0.32 wrapped its whole output in parentheses, which then scores as empty. Keeping the words and dropping only the brackets gives 7.22% instead of 8.28% (`wer_keep_paren` in [results/en/test/wer.csv](results/en/test/wer.csv)). The table reports the standard normalizer.
- Some FLEURS English references are shorter than their audio, which adds errors for every system.
- No paired confidence intervals were computed for English.

Full metrics: [results/en/test/summary.csv](results/en/test/summary.csv) (its `cer` column is character-level and not used here) and [results/en/test/wer.csv](results/en/test/wer.csv). To rerun: download `en_us` from FLEURS into `data/download_en/` and `data/fleurs_en/`, then `bash scripts/run_test_en.sh`.

## Package check

`scripts/check_library.py` feeds every test utterance to `StreamingTranscriber` in 0.1 s pieces and compares the final text with the simulator run of the same setting:

```bash
gunzip -k results/test/runs/nano_alignatt_s0.5_t0.64_k2_pad0.32.jsonl.gz
.venv/Scripts/python scripts/check_library.py nano 0.64 results/test/runs/nano_alignatt_s0.5_t0.64_k2_pad0.32.jsonl
```

Result for Nano at `balanced` (0.64 s): the final text is the same for 382 of 382 utterances, so the package reproduces the benchmark numbers for that setting. The check also confirms that every shown update extends the previous one ([results/test/check_library_nano_t0.64.txt](results/test/check_library_nano_t0.64.txt)).

### Long audio

`scripts/check_long.py` joins test utterances into recordings of about 2 minutes (0.5 s of silence between them) and streams them through the default 30 s sliding window. `scripts/score_long.py` scores them against the same utterances streamed one by one.

```bash
.venv/Scripts/python scripts/check_long.py nano 0.64 5
cache/kocer-venv/Scripts/python.exe -X utf8 -I scripts/score_long.py nano results/test/runs/nano_alignatt_s0.5_t0.64_k2_pad0.32.jsonl
```

| Recording | Length | Long window | One by one | RTF | Slowest step |
|---|---|---|---|---|---|
| 1 | 134.3 s | 2.39% | 1.99% | 0.32 | 0.57 s |
| 2 | 129.4 s | 0.92% | 1.15% | 0.29 | 0.26 s |
| 3 | 131.3 s | 3.50% | 3.50% | 0.29 | 0.23 s |
| 4 | 127.1 s | 2.38% | 2.62% | 0.28 | 0.21 s |
| 5 | 128.7 s | 4.25% | 4.25% | 0.30 | 0.21 s |
| All (51 utterances, 10.8 min) | | 2.70% | 2.70% | | |

Nano, 0.64 s threshold, RTX 4090. The first recording's slowest step includes warm-up. Five recordings is a small sample. It shows that the window does not break accuracy. It does not show that CER matches to the decimal on every input.

## Layout

| Path | Content |
|---|---|
| `scripts/streaming.py` | Simulator and policies for Transcribe 2 and Whisper: offline, AlignAtt, Wait-k, LocalAgreement-2, fixed cuts. Flags `--pad`, `--heads`, `--hold`, `--eos-margin`. |
| `scripts/stream_nemotron.py` | Nemotron 3.5 ASR Streaming through the 🤗 Transformers port, on the same clock |
| `scripts/stream_official.py` | Official whisper_streaming and SimulStreaming, imported unchanged from their clones |
| `scripts/stream_metrics.py` | CER, delay, FTL, final lag, LAAL, RTF, erasure → `summary.csv` |
| `scripts/stream_kocer.py` | Rescoring with kocer 0.5.3 → `kocer.csv` |
| `scripts/stream_compare.py` | Paired bootstrap between runs |
| `scripts/ref_align.py` | Reference word times from the Transcribe 2 aligner (`ref_words.json`) |
| `scripts/stream_heads.py` | Per-head alignment hit rate on dev → `heads_<model>.json` |
| `scripts/stream_diag.py` | Bins streaming errors by when they were committed |
| `scripts/stream_sim.py` | Transcribe 2's long-file splitting, used by the `cut` policy |
| `scripts/check_library.py` | The package against the simulator, utterance by utterance |
| `scripts/check_long.py`, `score_long.py` | The package's sliding window on 2-minute recordings |
| `scripts/run_test.sh`, `run_dev.sh`, `run_official.sh` | Every run, in order |
| `scripts/build_examples.py` | Draws three test sentences by a fixed rule and exports their timelines → `docs/examples.json`, `docs/audio/` |
| `docs/src/` | The write-up: `diagrams.py`, `chart.py`, `demo.py`, `build.py` → `docs/index.html`, `docs/assets/demo-*.svg` |
| `examples/` | `mic.py` (live microphone) and `file_simulation.py` (the README output) |
| `results/SCHEMA.md` | Fields of every result file |
| `results/{test,dev}/runs/*.jsonl.gz` | Every update of every utterance: arrival, shown time, compute, committed and displayed text |

## Reproduce

Run on Windows 11, RTX 4090, i7-14700K, in Git Bash from the repo root.

```bash
uv venv .venv --python 3.12
uv pip install --python .venv torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv -r requirements.txt
.venv/Scripts/python scripts/download_models.py

# FLEURS Korean test and dev
mkdir -p data/download data/fleurs_ko
B=https://huggingface.co/datasets/google/fleurs/resolve/main/data/ko_kr
for s in test dev; do
  curl -L -o data/download/$s.tsv $B/$s.tsv
  curl -L -o data/download/$s.tar.gz $B/audio/$s.tar.gz
  tar -xzf data/download/$s.tar.gz -C data/fleurs_ko
done

.venv/Scripts/python scripts/ref_align.py                    # test word times
ASR_SPLIT=dev .venv/Scripts/python scripts/ref_align.py      # dev word times
ASR_SPLIT=dev .venv/Scripts/python scripts/stream_heads.py nano
ASR_SPLIT=dev .venv/Scripts/python scripts/stream_heads.py cohere2b
bash scripts/run_dev.sh
bash scripts/run_test.sh
.venv/Scripts/python scripts/stream_metrics.py

# Scorer, in its own environment
uv venv cache/kocer-venv && uv pip install --python cache/kocer-venv kocer==0.5.3 rapidfuzz numpy
cache/kocer-venv/Scripts/python -X utf8 -I scripts/stream_kocer.py
```

The official baselines need their own environment and the two repos at the commits used here:

```bash
git clone https://github.com/ufal/whisper_streaming _workspace/whisper_streaming && git -C _workspace/whisper_streaming checkout 6da90b4
git clone https://github.com/ufal/SimulStreaming _workspace/SimulStreaming && git -C _workspace/SimulStreaming checkout 077ea37
uv venv cache/wstream-venv --python 3.12
uv pip install --python cache/wstream-venv torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install --python cache/wstream-venv -r requirements-official.txt
# SimulStreaming loads OpenAI .pt checkpoints: put large-v3.pt and large-v3-turbo.pt in cache/whisper_pt/
bash scripts/run_official.sh
```

`stream_kocer.py` reads the published `.jsonl.gz` runs directly, so `kocer.csv` can be rebuilt without rerunning (we checked that it comes out identical). The other scripts read uncompressed runs: unpack them first with `gunzip -k results/*/runs/*.gz`.

The write-up examples and the README demo come from the same runs:

```bash
cache/kocer-venv/Scripts/python -X utf8 -I scripts/build_examples.py   # needs ffmpeg
python docs/src/demo.py && python docs/src/build.py
```

Model revisions are pinned in `scripts/common.py` and `scripts/download_models.py`.

## Related

- Offline benchmark of the same models on the same set: [transcribe2-korean-benchmark](https://github.com/june-oh/transcribe2-korean-benchmark)
- AlignAtt: Papi et al., *AlignAtt: Using Attention-based Audio-Translation Alignments as a Guide for Simultaneous Speech Translation*, Interspeech 2023. The policy defaults follow NeMo's Canary streaming implementation.

## License

- FLEURS audio and text: Google, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The run files under `results/` contain FLEURS reference sentences.
- No model weights are included. Each model follows its own model card license.
