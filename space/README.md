---
title: Transcribe 2 Streaming
emoji: 🎙️
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: apache-2.0
short_description: Training-free streaming ASR with Cohere Transcribe 2
models:
  - CohereLabs/cohere-transcribe-2.0-nano
  - CohereLabs/cohere-transcribe-2.0
---

# Transcribe 2 Streaming

Streaming speech recognition with Cohere Transcribe 2, with no fine-tuning.
Press Record and speak: the text appears while you talk. Without a microphone, play a file as if it were live.

On FLEURS test with the 2B model: Korean 2.14% CER at 0.26 s delay, English 7.02% WER at 0.69 s.
Settings were tuned on Korean only and used unchanged for English.

- Code and method: https://github.com/june-oh/transcribe2-streaming
- Results: https://june-oh.github.io/transcribe2-streaming/
- Package: `pip install transcribe2-streaming`

The example clips are from FLEURS (© Google, CC BY 4.0).
