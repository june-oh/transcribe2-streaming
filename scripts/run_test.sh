#!/bin/bash
# Every streaming run on FLEURS-ko test, one GPU job at a time (sharing the GPU would distort the timing).
# Finished runs are skipped.
cd "$(dirname "$0")/.."
unset ASR_SPLIT
export PYTHONUTF8=1
PY=.venv/Scripts/python.exe
for m in nano whisper_turbo cohere2b; do
  $PY scripts/streaming.py $m offline
  $PY scripts/streaming.py $m alignatt --step 1
  $PY scripts/streaming.py $m la2 --step 1
  $PY scripts/streaming.py $m waitk --step 1
  $PY scripts/streaming.py $m cut --step 3
  $PY scripts/streaming.py $m la2 --step 0.5
  for t in 0.32 0.64 1.28; do $PY scripts/streaming.py $m alignatt --step 0.5 --thr $t; done
done
# Final configurations, chosen on dev (scripts/run_dev.sh) and run once on test.
for t in 0.32 0.64 1.28; do
  $PY scripts/streaming.py nano alignatt --step 0.5 --thr $t --pad 0.32
  $PY scripts/streaming.py cohere2b alignatt --step 0.5 --thr $t --pad 0.32 --heads top6
done
# Nemotron 3.5 ASR Streaming, cache-aware (lookahead 0/3/6/13 -> 80/320/560/1120 ms chunks).
$PY scripts/stream_nemotron.py --offline
for L in 0 3 6 13; do $PY scripts/stream_nemotron.py --lookahead $L; done
