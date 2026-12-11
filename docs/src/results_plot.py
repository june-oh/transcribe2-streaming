"""CER versus latency, paper-figure style (serif, boxed axes, inward ticks, one marker per system),
from docs/chart-data.json (Korean) or results/en/test (English WER). The caption goes in the surrounding text.

    python docs/src/results_plot.py      # writes docs/assets/results-plot.png
    python docs/src/results_plot.py en   # writes docs/assets/results-plot-en.png
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 9,
    "axes.linewidth": 0.8,
    "xtick.direction": "in", "ytick.direction": "in",
    "xtick.top": True, "ytick.right": True,
    "xtick.major.size": 3.5, "ytick.major.size": 3.5,
    "xtick.minor.visible": True, "ytick.minor.visible": True,
    "xtick.minor.size": 2, "ytick.minor.size": 2,
    "legend.frameon": True, "legend.edgecolor": "0.3", "legend.fancybox": False, "legend.framealpha": 1.0,
})

# chart-data label -> (legend name, colour, marker, line style), ours first
SERIES = [
    ("Transcribe 2 2B", "transcribe2-streaming (2B)", "#d62728", "o", "-"),
    ("Transcribe 2 Nano", "transcribe2-streaming (Nano)", "#ff7f0e", "s", "-"),
    ("Whisper turbo + AlignAtt", "Whisper large-v3-turbo + AlignAtt", "#1f77b4", "^", "--"),
    ("Nemotron 3.5 Streaming", "Nemotron 3.5 ASR Streaming 0.6B", "#2ca02c", "D", "--"),
    ("SimulStreaming large-v3", "SimulStreaming (large-v3)", "#9467bd", "v", "--"),
]


# English runs per series, same settings as the Korean chart (SimulStreaming: 1 s step only)
EN_RUNS = {
    "Transcribe 2 2B": [f"cohere2b_alignatt_s0.5_t{t}_k2_hdtop6_pad0.32" for t in ("0.32", "0.64", "1.28")],
    "Transcribe 2 Nano": [f"nano_alignatt_s0.5_t{t}_k2_pad0.32" for t in ("0.32", "0.64", "1.28")],
    "Whisper turbo + AlignAtt": [f"whisper_turbo_alignatt_s0.5_t{t}_k2" for t in ("0.32", "0.64", "1.28")],
    "Nemotron 3.5 Streaming": [f"nemotron_cache_L{c}" for c in ("0_80ms", "3_320ms", "6_560ms", "13_1120ms")],
    "SimulStreaming large-v3": ["simulv3_alignatt_s1_vac"],
}


def english_points():
    d = ROOT / "results/en/test"
    wer = {r["run"]: float(r["wer"]) * 100 for r in csv.DictReader(open(d / "wer.csv", encoding="utf-8"))}
    lat = {r["run"]: float(r["delay_ca0_mean"]) for r in csv.DictReader(open(d / "summary.csv", encoding="utf-8"))}
    return {k: [(lat[r], wer[r]) for r in runs] for k, runs in EN_RUNS.items()}


def main():
    en = sys.argv[1:] == ["en"]
    if en:
        data = english_points()
    else:
        data = {s["label"]: s["points"]
                for s in json.loads((ROOT / "docs/chart-data.json").read_text(encoding="utf-8"))}
    fig, ax = plt.subplots(figsize=(4.2, 3.4), dpi=500)
    for key, name, col, mk, ls in SERIES:
        xs, ys = zip(*data[key])
        ax.plot(xs, ys, ls=ls, marker=mk, color=col, lw=1.3, ms=4.5, mfc=col if ls == "-" else "white",
                mew=1.0, label=name, zorder=3 if ls == "-" else 2)
    ax.set_xlim(0, 1.8 if en else 1.4)
    ax.set_ylim(0, 12 if en else 8)
    ax.set_xlabel("Latency (s)")
    ax.set_ylabel("WER (%)" if en else "CER (%)")
    ax.grid(True, which="major", ls=":", lw=0.5, color="0.75", zorder=0)
    ax.legend(loc="upper right", fontsize=7, handlelength=2.4, borderpad=0.5,
              labelspacing=0.35).get_frame().set_linewidth(0.6)
    ax.set_title("Streaming ASR on FLEURS English (test, 647 utterances)" if en
                 else "Streaming ASR on FLEURS Korean (test, 382 utterances)", fontsize=10, pad=6)
    fig.tight_layout(pad=0.4)
    out = ROOT / f"docs/assets/results-plot{'-en' if en else ''}.png"
    fig.savefig(out, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
