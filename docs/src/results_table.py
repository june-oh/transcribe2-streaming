"""Results table as an image (for posts): FLEURS Korean test, the numbers of EXPERIMENTS.md Table 2.

    python docs/src/results_table.py      # writes docs/assets/results-table.png
"""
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

INK, MUTED, RULE, OURS = "#1f2328", "#6b7280", "#d0d7de", "#fff4ec"
# (system, setting, CER, delay); a str-only row is a group header
ROWS = [
    "이 작업: Transcribe 2 + 스트리밍 추론",
    ("Transcribe 2 2B", "low (0.32)", 2.14, 0.26),
    ("", "balanced (0.64)", 1.73, 0.58),
    ("", "accurate (1.28)", 1.52, 1.22),
    ("Transcribe 2 Nano", "low (0.32)", 3.57, 0.34),
    ("", "balanced (0.64)", 3.12, 0.66),
    ("", "accurate (1.28)", 2.51, 1.30),
    "같은 방식 적용 (AlignAtt)",
    ("Whisper large-v3-turbo", "0.32", 3.17, 0.27),
    ("", "0.64", 2.77, 0.59),
    ("", "1.28", 2.29, 1.22),
    "스트리밍 전용 학습",
    ("Nemotron 3.5 ASR Streaming 0.6B", "80 ms", 5.13, 0.09),
    ("", "320 ms", 4.71, 0.15),
    ("", "560 ms", 4.53, 0.25),
    ("", "1120 ms", 4.47, 0.50),
    "공식 구현 (최소 청크 1.0초)",
    ("SimulStreaming large-v3", "AlignAtt", 4.78, 0.64),
    ("whisper_streaming large-v3-turbo", "LocalAgreement-2", 23.17, 1.69),
    "오프라인 (참고, 발화 전체를 한 번에)",
    ("Transcribe 2 2B", "", 1.44, None),
    ("Transcribe 2 Nano", "", 1.98, None),
    ("Whisper large-v3-turbo", "", 2.08, None),
    ("Nemotron 3.5 ASR Streaming 0.6B", "", 4.72, None),
]
OFFLINE_FROM = ROWS.index("오프라인 (참고, 발화 전체를 한 번에)")


def ranks(col):
    vals = sorted({r[col] for i, r in enumerate(ROWS) if isinstance(r, tuple) and i < OFFLINE_FROM and r[col] is not None})
    return vals[0], vals[1]


def main():
    best_cer, second_cer = ranks(2)
    best_d, second_d = ranks(3)
    W, ROW_H, TOP = 1200, 44, 70
    H = TOP + ROW_H * (len(ROWS) + 1) + 70
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    cols = [(60, "시스템", "left"), (560, "설정", "left"), (960, "CER (%)", "right"), (1140, "지연 (초)", "right")]
    y = TOP
    ax.plot([40, W - 40], [y - 26, y - 26], color=INK, lw=1.6)
    for x, t, ha in cols:
        ax.text(x, y, t, ha=ha, va="center", fontsize=16, weight="bold", color=INK)
    y += ROW_H / 2 + 4
    ax.plot([40, W - 40], [y, y], color=INK, lw=0.9)
    for i, r in enumerate(ROWS):
        y += ROW_H
        if isinstance(r, str):
            ax.text(60, y, r, va="center", fontsize=14, color=MUTED, weight="bold")
            continue
        if i < ROWS.index("같은 방식 적용 (AlignAtt)"):
            ax.add_patch(plt.Rectangle((40, y - ROW_H / 2), W - 80, ROW_H, color=OURS, zorder=0, lw=0))
        name, setting, cer, delay = r
        ax.text(60, y, name, va="center", fontsize=15, color=INK)
        ax.text(560, y, setting, va="center", fontsize=15, color=INK)
        for x, v, best, second in ((960, cer, best_cer, second_cer), (1140, delay, best_d, second_d)):
            if v is None:
                ax.text(x, y, "–", ha="right", va="center", fontsize=15, color=MUTED)
                continue
            ranked = i < OFFLINE_FROM
            t = ax.text(x, y, f"{v:.2f}", ha="right", va="center", fontsize=15, color=INK,
                        weight="bold" if ranked and v == best else "normal")
            if ranked and v == second:
                w = 0.6 * 15 * len(f"{v:.2f}") * 0.95
                ax.plot([x - w, x], [y + 12, y + 12], color=INK, lw=1.1)
    y += ROW_H / 2 + 6
    ax.plot([40, W - 40], [y, y], color=INK, lw=1.6)
    ax.text(40, y + 34, "FLEURS 한국어 test 382발화 · CER: kocer 0.5.3 · 지연: 단어 끝 → 글자 출력, 연산 시간 제외 · "
            "굵게 1위, 밑줄 2위 (오프라인 제외)", fontsize=12.5, color=MUTED, va="center")
    out = ROOT / "docs/assets/results-table.png"
    fig.savefig(out, dpi=200, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
