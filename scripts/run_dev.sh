#!/bin/bash
# Training-free ablations on FLEURS-ko dev (226 utterances, no sentence shared with test).
# Heads first: python scripts/ref_align.py and python scripts/stream_heads.py <model> with ASR_SPLIT=dev.
cd "$(dirname "$0")/.."
export ASR_SPLIT=dev PYTHONUTF8=1
PY=.venv/Scripts/python.exe
run() { $PY scripts/streaming.py "$@"; }
for m in nano cohere2b; do run $m offline; done
for t in 0.32 0.64 1.28; do run nano alignatt --step 0.5 --thr $t; done
run cohere2b alignatt --step 0.5 --thr 0.32
run cohere2b alignatt --step 0.5 --thr 0.64
B="alignatt --step 0.5 --thr 0.64"
# eojeol hold, EOS margin, head selection
run nano $B --hold 1
run nano $B --eos-margin 0.5
run nano $B --heads top2
run nano $B --heads top2 --hold 1
run cohere2b $B --hold 1
run cohere2b $B --heads top6
run cohere2b $B --heads top6 --hold 1
# hold at matched latency: lower threshold or shorter step
run nano alignatt --step 0.5 --thr 0.32 --hold 1
run nano alignatt --step 0.5 --thr 0.16 --hold 1
run nano alignatt --step 0.25 --thr 0.32 --hold 1
# silence padding length
for p in 0.16 0.32 0.64 1.28; do run nano $B --pad $p; done
run nano alignatt --step 0.5 --thr 0.32 --pad 0.32
run nano alignatt --step 0.5 --thr 1.28 --pad 0.32
run cohere2b $B --heads top6 --pad 0.32
run cohere2b alignatt --step 0.5 --thr 0.32 --heads top6 --pad 0.32
