#!/bin/bash
# FLEURS en_us test, run once with the settings chosen on Korean dev (no English tuning).
# One GPU job at a time; finished runs are skipped, so the script can be restarted after a crash.
cd "$(dirname "$0")/.."
export ASR_LANG=en PYTHONUTF8=1
unset ASR_SPLIT
PY=${PY:-.venv/Scripts/python.exe}
WS=cache/wstream-venv/Scripts/python.exe
R=results/en/test/runs
N=$(($(wc -l < data/download_en/test.tsv)))
skip() { [ -s "$R/$1.jsonl" ] && [ "$(wc -l < "$R/$1.jsonl")" -eq "$N" ] && echo "skip $1"; }  # complete runs only

[ -s results/en/test/ref_words.json ] || $PY scripts/ref_align.py
# transcribe2-streaming: the Korean settings unchanged
for t in 0.32 0.64 1.28; do
  skip "cohere2b_alignatt_s0.5_t${t}_k2_hdtop6_pad0.32" || $PY scripts/streaming.py cohere2b alignatt --step 0.5 --thr $t --pad 0.32 --heads top6
  skip "nano_alignatt_s0.5_t${t}_k2_pad0.32" || $PY scripts/streaming.py nano alignatt --step 0.5 --thr $t --pad 0.32
done
# Whisper turbo in the same simulator, AlignAtt without padding (as on Korean)
for t in 0.32 0.64 1.28; do
  skip "whisper_turbo_alignatt_s0.5_t${t}_k2" || $PY scripts/streaming.py whisper_turbo alignatt --step 0.5 --thr $t
done
# Nemotron 3.5 ASR Streaming, cache-aware (80/320/560/1120 ms chunks)
for L in 0:80 3:320 6:560 13:1120; do
  skip "nemotron_cache_L${L%%:*}_${L##*:}ms" || $PY scripts/stream_nemotron.py --lookahead ${L%%:*}
done
# official SimulStreaming, large-v3, 1.0 s minimum chunk
skip simulv3_alignatt_s1_vac || $WS -I scripts/stream_official.py simul v3 --step 1.0
# offline references
for m in cohere2b nano whisper_turbo; do skip "${m}_offline" || $PY scripts/streaming.py $m offline; done
skip nemotron_offline || $PY scripts/stream_nemotron.py --offline
$PY scripts/stream_metrics.py
$PY scripts/stream_wer.py
