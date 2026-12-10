#!/bin/bash
# Official whisper_streaming (LocalAgreement) and SimulStreaming (AlignAtt), each from its own repo, unchanged.
# Needs the clones in _workspace/ and cache/wstream-venv (see README).
cd "$(dirname "$0")/.."
unset ASR_SPLIT
PY=cache/wstream-venv/Scripts/python.exe
for size in turbo v3; do for step in 1.0 0.5; do
  $PY -I scripts/stream_official.py simul $size --step $step
done; done
for step in 1.0 0.5; do $PY -I scripts/stream_official.py ws turbo --step $step; done
$PY -I scripts/stream_official.py ws turbo --step 1.0 --no-fallback
