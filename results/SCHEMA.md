# Result files

Every file here can be rebuilt with the commands in [EXPERIMENTS.md](../EXPERIMENTS.md#reproduce). `test/` is the FLEURS Korean test split (382 utterances), and `dev/` is the dev split (226 utterances). We chose every setting on dev and ran test once.

## Run names

A run name encodes its settings. Each run has one file in `<split>/runs/<run>.jsonl.gz`.

| Part | Meaning |
|---|---|
| `cohere2b`, `nano` | Transcribe 2 2B, Transcribe 2 Nano |
| `whisper_turbo` | Whisper large-v3-turbo in the same simulator |
| `alignatt` | AlignAtt stop rule |
| `la2`, `waitk`, `cut` | LocalAgreement-2, wait-k, fixed pieces (`c3` = 3 s) |
| `offline` | whole utterance at once |
| `s0.5` | step of 0.5 s |
| `t0.64` | AlignAtt threshold of 0.64 s |
| `k2` | wait for two speech steps before the first output (wait-k: k) |
| `hdtop6` | the six alignment heads chosen on dev (`dev/heads_cohere2b.json`) |
| `pad0.32` | 0.32 s of silence after the audio before each encoding |
| `nemotron_cache_L6_560ms` | Nemotron 3.5 ASR Streaming 0.6B, right context 6, chunk 560 ms |
| `simulv3`, `simulturbo` | official SimulStreaming, large-v3 or large-v3-turbo |
| `wsturbo_la2` | official whisper_streaming, large-v3-turbo |
| `_vac` | the official voice activity controller is on |

## `runs/*.jsonl.gz`

The file has one JSON object per utterance.

| Field | Type | Meaning |
|---|---|---|
| `utt_id` | string | FLEURS utterance id (the audio file name) |
| `dur` | float | audio length in seconds |
| `ref` | string | reference text from FLEURS |
| `events` | list | one entry per step, in order |

Each event is `[arrival_s, emit_s, compute_s, committed_text, display_text]`:

| Index | Meaning |
|---|---|
| 0 `arrival_s` | seconds of audio received when the step ran |
| 1 `emit_s` | simulated clock when the step finished (one worker: a step starts when its audio has arrived and the previous step has ended) |
| 2 `compute_s` | compute time of the step |
| 3 `committed_text` | all committed text after the step. Committed text is never revised |
| 4 `display_text` | committed text plus the uncommitted tail, if the policy shows one. This repository's runs show committed text only, so 3 and 4 are equal |

The last event holds the final text. The scorers read index 3 of the last event.

## `kocer.csv`

This file has the headline CER. `scripts/stream_kocer.py` writes it with [kocer](https://pypi.org/project/kocer/) 0.5.3. Latin glosses in parentheses are removed from both sides, and kocer reads digits and Hangul numerals alike.

| Column | Meaning |
|---|---|
| `run` | run name |
| `utts` | number of utterances |
| `kocer` | CER as a fraction (0.0173 = 1.73%) |
| `bad_utt` | share of utterances with CER above 20% |

## `summary.csv`, `frozen_test_summary.csv`

`scripts/stream_metrics.py` writes these. `frozen_test_summary.csv` is the copy taken when test ran with the final settings. Delays are in seconds, against the reference word times in `ref_words.json`.

| Column | Meaning |
|---|---|
| `cer`, `cer_nodigit`, `bad_utt` | CER with the repository's own normalizer (`textnorm.py`). The tables use `kocer.csv` instead |
| `delay_ca0_mean` | **the delay in the tables.** Per character: arrival of the audio that showed it minus the end of its reference word. Compute time is not counted |
| `delay_mean`, `delay_p50`, `delay_p90` | the same with the simulated clock (`emit_s`). This clock drifted between sessions, so the tables do not use it |
| `ftl` | first character shown minus start of the first reference word |
| `final_lag`, `final_lag_p90` | last update minus end of the audio |
| `laal`, `laal_ca0` | length-adaptive average lagging at word level (NeMo `compute_laal`), with and without compute |
| `rtf` | total compute / audio length |
| `step_p95` | 95th percentile compute time of one step |
| `overrun` | share of steps whose compute exceeds the step length |
| `erasure` | characters removed from the shown text across updates / final length (0 when only committed text is shown) |

## Other files

| File | Content |
|---|---|
| `test/compare.txt` | paired bootstrap of CER differences (`kocer.compare`, 10,000 resamples, seed 42) |
| `<split>/ref_words.json` | `{utt_id: [[word, start_s, end_s], ...]}` from `scripts/ref_align.py`. `start_s`/`end_s` are null for words the aligner could not place |
| `dev/heads_<model>.json` | per-head alignment hit rate on dev (`per_head`) and scored head sets (`sets`), from `scripts/stream_heads.py` |
| `test/long_window_nano.json` | five joined recordings of about 2 minutes for the sliding-window check (`scripts/check_long.py`, `scripts/score_long.py`) |
| `CLAIM_AUDIT.md`, `CLAIM_AUDIT.json` | every number in the README, EXPERIMENTS.md and the write-up, traced to these files |
| `design-audit.md` | what the design critique of the write-up found, and what was fixed |
