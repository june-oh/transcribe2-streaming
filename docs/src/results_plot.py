"""CER versus delay plot for posts (seaborn), from docs/chart-data.json. English.

    python docs/src/results_plot.py      # writes docs/assets/results-plot.png
"""
import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
# Inter static TTFs (github.com/rsms/inter, OFL), unpacked into cache/fonts
for p in sorted((ROOT / "cache/fonts").glob("Inter-*.ttf")):
    font_manager.fontManager.addfont(str(p))
FONT = "Inter" if list((ROOT / "cache/fonts").glob("Inter-*.ttf")) else "DejaVu Sans"
CAPTION = ("CER against mean delay on the FLEURS Korean test set (382 utterances). Each point is one latency "
           "setting; lower left is better. Delay runs from the end of a word to the moment its characters "
           "appear, compute time excluded. CER is scored with kocer 0.5.3.")

INK, GRID = "#212529", "#e9ecef"
# chart-data label -> (name, colour, line width, label position, label alignment)
SERIES = {
    "SimulStreaming large-v3": ("SimulStreaming large-v3", "#ced4da", 2.0, (0.42, 7.06), "left"),
    "Nemotron 3.5 Streaming": ("Nemotron 3.5 ASR Streaming 0.6B", "#adb5bd", 2.0, (0.53, 4.47), "left"),
    "Whisper turbo + AlignAtt": ("Whisper turbo + AlignAtt", "#868e96", 2.0, (0.50, 2.40), "left"),
    "Transcribe 2 Nano": ("transcribe2-streaming · Nano", "#f59f00", 3.0, (0.70, 3.36), "left"),
    "Transcribe 2 2B": ("transcribe2-streaming · 2B", "#e8590c", 3.5, (0.62, 1.28), "left"),
}


def main():
    data = {s["label"]: s["points"] for s in json.loads((ROOT / "docs/chart-data.json").read_text(encoding="utf-8"))}
    sns.set_theme(style="ticks", font=FONT, rc={"axes.edgecolor": "#adb5bd", "xtick.color": "#495057",
                                                      "ytick.color": "#495057", "axes.labelcolor": "#495057"})
    fig, ax = plt.subplots(figsize=(8, 8), dpi=270)
    ax.yaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    for label, (name, col, lw, (lx, ly), ha) in SERIES.items():
        df = pd.DataFrame(data[label], columns=["delay", "cer"])
        ours = name.startswith("transcribe2")
        sns.lineplot(data=df, x="delay", y="cer", color=col, lw=lw, sort=False, ax=ax, label=name,
                     marker="o", markersize=9 if ours else 6, markeredgecolor="white", markeredgewidth=1.5)
        if label == "Transcribe 2 2B":
            for d, c in df.itertuples(index=False):
                ax.annotate(f"{c:.2f}", (d, c), xytext=(0, 11), textcoords="offset points", ha="center",
                            fontsize=11, color=col, weight="semibold")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper right", frameon=False, fontsize=12.5,
              handlelength=2.2, borderaxespad=0.2, labelcolor="#343a40")
    ax.set_title("Streaming ASR on FLEURS Korean · test, 382 utterances", fontsize=15, color="#212529",
                 loc="left", pad=16, weight="semibold")
    ax.set_xlim(0, 1.4)
    ax.set_ylim(0, 7.6)
    ax.set_yticks(range(1, 8))
    ax.set_xlabel("Delay (s, compute excluded)", fontsize=13, labelpad=10)
    ax.set_ylabel("CER (%)", fontsize=13, labelpad=10)
    ax.tick_params(labelsize=12, length=0)
    sns.despine(ax=ax, trim=False)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.text(0.075, 0.075, "\n".join(textwrap.wrap(CAPTION, 96)), fontsize=10.5, color="#495057",
             va="top", linespacing=1.5)
    out = ROOT / "docs/assets/results-plot.png"
    fig.savefig(out, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
