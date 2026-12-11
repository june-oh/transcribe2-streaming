"""Square social card (1200x1200 PNG) for posts: CER versus delay from docs/chart-data.json.

    python docs/src/social_card.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
for f in ("malgun.ttf", "malgunbd.ttf"):
    p = Path("C:/Windows/Fonts") / f
    if p.exists():
        font_manager.fontManager.addfont(str(p))
plt.rcParams["font.family"] = ["Malgun Gothic", "DejaVu Sans"]

INK, MUTED, GRID, BG = "#1a1d23", "#6b7280", "#e5e7eb", "#ffffff"
STYLE = {  # entity/key -> colour, label, label position (data), vertical alignment
    "2B": ("#d9480f", "Transcribe 2 2B (이 패키지)", (0.62, 1.45), "top"),
    "nano": ("#f08c4a", "Transcribe 2 Nano (이 패키지)", (0.72, 3.15), "bottom"),
    "whisper": ("#7b8594", "Whisper turbo + AlignAtt", (0.66, 2.42), "top"),
    "nemotron": ("#5c7cfa", "Nemotron 3.5 Streaming", (0.54, 4.47), "center"),
    "simul": ("#9aa3b2", "SimulStreaming large-v3", (0.67, 4.78), "center"),
}


def main():
    data = json.loads((ROOT / "docs/chart-data.json").read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(12, 12), dpi=100, facecolor=BG)
    fig.text(0.07, 0.925, "말하는 동안 받아쓰는 Transcribe 2", fontsize=40, weight="bold", color=INK)
    fig.text(0.07, 0.878, "오프라인 음성인식 모델을 파인튜닝 없이 스트리밍으로", fontsize=24, color=MUTED)
    ax = fig.add_axes([0.11, 0.17, 0.83, 0.64], facecolor=BG)
    for s in data:
        k = s["key"] or s["entity"]
        color, label, pos, va = STYLE[k]
        ours = s["entity"] == "ours"
        xs, ys = zip(*s["points"])
        ax.plot(xs, ys, "-", color=color, lw=4 if ours else 2.5, zorder=3 if ours else 2)
        ax.scatter(xs, ys, s=170 if ours else 90, color=color, edgecolor=BG, linewidth=2, zorder=4)
        ax.text(*pos, label, fontsize=19, va=va, color=color if ours else "#4b5563",
                weight="bold" if ours else "normal")
    ax.annotate("지연 0.26초에 CER 2.14%", (0.257, 2.14), xytext=(0.06, 0.75), textcoords="data",
                fontsize=22, weight="bold", color="#d9480f",
                arrowprops=dict(arrowstyle="-", color="#d9480f", lw=1.5, shrinkB=8))
    ax.set_xlim(0, 1.45)
    ax.set_ylim(0, 7.6)
    ax.set_yticks(range(1, 8))
    ax.set_xlabel("지연 (초, 계산 시간 제외)", fontsize=20, color=MUTED, labelpad=12)
    ax.set_ylabel("CER (%)", fontsize=20, color=MUTED, labelpad=12)
    ax.tick_params(labelsize=17, colors=MUTED, length=0)
    ax.grid(color=GRID, lw=1)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.text(1.43, 7.35, "왼쪽 아래일수록 좋음", ha="right", fontsize=17, color=MUTED)
    fig.text(0.07, 0.085, "FLEURS 한국어 test 382문장 · CER: kocer", fontsize=17, color=MUTED)
    fig.text(0.07, 0.045, "pip install transcribe2-streaming", fontsize=21, color=INK, family="monospace", weight="bold")
    fig.text(0.94, 0.085, "github.com/june-oh/transcribe2-streaming", fontsize=17, color=MUTED, ha="right")
    out = ROOT / "docs/assets/social-card.png"
    fig.savefig(out, facecolor=BG)
    print(out)


if __name__ == "__main__":
    main()
