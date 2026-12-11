"""CER versus delay plot for posts (seaborn), from docs/chart-data.json. No title.

    python docs/src/results_plot.py      # writes docs/assets/results-plot.png
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
for f in ("malgun.ttf", "malgunbd.ttf"):
    p = Path("C:/Windows/Fonts") / f
    if p.exists():
        font_manager.fontManager.addfont(str(p))

NAMES = {  # chart-data label -> legend name
    "Transcribe 2 2B": "Transcribe 2 2B (이 작업)",
    "Transcribe 2 Nano": "Transcribe 2 Nano (이 작업)",
    "Whisper turbo + AlignAtt": "Whisper large-v3-turbo + AlignAtt",
    "Nemotron 3.5 Streaming": "Nemotron 3.5 ASR Streaming 0.6B",
    "SimulStreaming large-v3": "SimulStreaming large-v3",
}
PALETTE = {
    "Transcribe 2 2B (이 작업)": "#d9480f",
    "Transcribe 2 Nano (이 작업)": "#f59f00",
    "Whisper large-v3-turbo + AlignAtt": "#4c6ef5",
    "Nemotron 3.5 ASR Streaming 0.6B": "#2f9e44",
    "SimulStreaming large-v3": "#868e96",
}


def main():
    data = json.loads((ROOT / "docs/chart-data.json").read_text(encoding="utf-8"))
    df = pd.DataFrame([{"system": NAMES[s["label"]], "delay": d, "cer": c}
                       for s in data for d, c in s["points"]])
    sns.set_theme(style="whitegrid", context="talk", font="Malgun Gothic")
    fig, ax = plt.subplots(figsize=(10, 10), dpi=216)
    sns.lineplot(data=df, x="delay", y="cer", hue="system", hue_order=list(PALETTE), palette=PALETTE,
                 marker="o", markersize=10, linewidth=2.5, sort=False, ax=ax)
    ax.set_xlim(0, 1.4)
    ax.set_ylim(0, 8)
    ax.set_xlabel("지연 (초, 연산 시간 제외)")
    ax.set_ylabel("CER (%)")
    ax.legend(title=None, loc="upper right", frameon=True, fontsize=14)
    sns.despine()
    fig.tight_layout()
    out = ROOT / "docs/assets/results-plot.png"
    fig.savefig(out, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
