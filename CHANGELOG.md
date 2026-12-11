# Changelog

## Unreleased

- A step that stops between the byte tokens of one Hangul syllable no longer shows a broken character (U+FFFD) for that step. The shown text now only grows. Final text is unchanged.

## 0.1.0 (2026-12-10)

First release.

- `StreamingTranscriber` with `push()`, `finish()`, `stream()` and `transcribe()`. Committed text is never revised.
- `latency` presets: `low` (0.32 s), `balanced` (0.64 s), `accurate` (1.28 s) AlignAtt thresholds.
- 0.32 s silence padding before each encoding. Six alignment heads for the 2B model, chosen on FLEURS dev.
- Silero VAD gate and a 30 s sliding window for long audio.
- `transcribe2-stream` command line tool with `--realtime` and `--json`.
- Benchmark on FLEURS Korean test against Whisper large-v3-turbo, Nemotron 3.5 ASR Streaming, SimulStreaming and whisper_streaming ([EXPERIMENTS.md](EXPERIMENTS.md)).
