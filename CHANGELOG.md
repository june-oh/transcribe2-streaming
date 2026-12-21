# Changelog

## 0.2.1 (2026-12-21)

- Fix M4A and WebM uploads to the OpenAI-compatible transcription server when librosa cannot decode them. The server now runs FFmpeg from PATH only if SoundFile cannot read the recording.
- Detect the format from the upload contents. Limit fallback decoding to one conversion at a time, 30 seconds of processing and 50 MiB of PCM. Clean up temporary audio on success and failure.
- No changes to streaming inference, model weights or Python dependencies.

## 0.2.0 (2026-12-20)

- `transcribe2-serve`: an OpenAI-compatible `POST /v1/audio/transcriptions` server. Any OpenAI client can use Transcribe 2 by changing its base URL. Files are decoded offline. Formats other than WAV, FLAC and OGG go through librosa.
- `StreamingTranscriber.transcribe_offline()`: offline decoding of a whole array, cut at quiet points every 28 s, with VAD skipping silent pieces.
- `StreamingTranscriber.set_language()`.

## 0.1.1 (2026-12-14)

Documentation only. No code changes.

- Benchmark: FLEURS English test results (WER), run with the Korean-dev settings unchanged.
- The README now links the Hugging Face Space at june-oh/transcribe2-streaming, the Colab notebook, CPU numbers and the Paseo plugin.

## 0.1.0 (2026-12-11)

First release.

- `StreamingTranscriber` with `push()`, `finish()`, `stream()` and `transcribe()`. Committed text is never revised.
- `latency` presets: `low` (0.32 s), `balanced` (0.64 s), `accurate` (1.28 s) AlignAtt thresholds.
- 0.32 s silence padding before each encoding. Six alignment heads for the 2B model, chosen on FLEURS dev.
- Silero VAD gate and a 30 s sliding window for long audio.
- Shown text never shows a broken character (U+FFFD). A step can stop between the byte tokens of one Hangul syllable; that syllable is held back until it is complete.
- `transcribe2-stream` command line tool with `--realtime` and `--json`.
- Benchmark on FLEURS Korean test against Whisper large-v3-turbo, Nemotron 3.5 ASR Streaming, SimulStreaming and whisper_streaming ([EXPERIMENTS.md](EXPERIMENTS.md)).
