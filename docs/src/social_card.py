"""Square social card: CER versus delay from docs/chart-data.json, as a self-contained HTML/SVG
(diagram-design editorial skin). Render to PNG with any headless browser at 1080x1080.

    python docs/src/social_card.py      # writes docs/src/social-card.html
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER, INK, MUTED, SOFT, ACCENT = "#f5f5f5", "#2d3142", "#4f5d75", "#5a6580", "#bf4520"
SANS = "'Geist', 'Noto Sans KR', 'Malgun Gothic', sans-serif"
SERIF = "'Instrument Serif', 'Noto Serif KR', serif"
MONO = "'Geist Mono', ui-monospace, monospace"

X0, X1, XMAX = 100, 1020, 1.4      # delay axis, seconds
Y0, Y1, YMAX = 880, 260, 8.0       # CER axis, percent


def x(d):
    return round(X0 + d / XMAX * (X1 - X0), 1)


def y(c):
    return round(Y0 - c / YMAX * (Y0 - Y1), 1)


# key -> stroke, point radius, line width, opacity
STYLE = {
    "2B": (ACCENT, 8, 3.5, 1.0),
    "nano": (INK, 6, 2.5, 0.85),
    "whisper": (MUTED, 5, 2, 0.55),
    "nemotron": (MUTED, 5, 2, 0.55),
    "simul": (MUTED, 5, 2, 0.4),
}
ORDER = ["simul", "nemotron", "whisper", "nano", "2B"]
# labels placed by hand: (x, y, text, colour, weight, anchor)
LABELS = [
    (620, 792, "Transcribe 2 · 2B", ACCENT, 600, "start"),
    (950, 640, "Transcribe 2 · Nano", INK, 600, "end"),
    (620, 726, "Whisper turbo + AlignAtt", SOFT, 400, "start"),
    (448, 539, "Nemotron 3.5 Streaming", SOFT, 400, "start"),
    (372, 338, "SimulStreaming large-v3", SOFT, 400, "start"),
]


def svg():
    data = json.loads((ROOT / "docs/chart-data.json").read_text(encoding="utf-8"))
    o = []
    a = o.append
    a(f'<rect width="1080" height="1080" fill="{PAPER}"/>')
    a('<rect width="1080" height="1080" fill="url(#dots)" opacity="0.55"/>')
    # header
    a(f'<text x="100" y="96" fill="{MUTED}" font-size="14" font-family="{MONO}" letter-spacing="0.18em">'
      'FLEURS KOREAN · TEST 382 UTTERANCES</text>')
    a(f'<text x="100" y="164" fill="{INK}" font-size="56" font-family="{SERIF}" letter-spacing="-0.01em">'
      '말하는 동안 받아쓰는 Transcribe 2</text>')
    a(f'<text x="100" y="208" fill="{MUTED}" font-size="22" font-family="{SANS}">'
      '오프라인 모델 그대로, 파인튜닝 없이 스트리밍으로</text>')
    # grid and ticks
    for c in (0, 2, 4, 6, 8):
        a(f'<line x1="{X0}" y1="{y(c)}" x2="{X1}" y2="{y(c)}" stroke="rgba(45,49,66,{0.25 if c == 0 else 0.08})" stroke-width="1"/>')
        a(f'<text data-tick="y" data-value="{c}" x="{X0 - 14}" y="{y(c) + 5}" fill="{MUTED}" font-size="14" '
          f'font-family="{MONO}" text-anchor="end">{c}</text>')
    for d in (0, 0.25, 0.5, 0.75, 1.0, 1.25):
        a(f'<line x1="{x(d)}" y1="{Y1}" x2="{x(d)}" y2="{Y0}" stroke="rgba(45,49,66,{0.25 if d == 0 else 0.08})" stroke-width="1"/>')
        a(f'<text data-tick="x" data-value="{d}" x="{x(d)}" y="{Y0 + 26}" fill="{MUTED}" font-size="14" '
          f'font-family="{MONO}" text-anchor="middle">{d:g}</text>')
    a(f'<text x="{X0}" y="{Y1 - 16}" fill="{MUTED}" font-size="14" font-family="{MONO}" letter-spacing="0.14em">CER (%)</text>')
    a(f'<text x="{X1}" y="{Y0 + 52}" fill="{MUTED}" font-size="15" font-family="{SANS}" text-anchor="end">지연 (초) →</text>')
    a(f'<text x="{X1}" y="{Y1 - 16}" fill="{MUTED}" font-size="16" font-family="{SANS}" text-anchor="end">↙ 왼쪽 아래일수록 좋음</text>')
    # callout leader drawn before the series so the point sits on top
    lx, ly = x(0.257), y(2.14)
    a(f'<line x1="{lx}" y1="{ly + 12}" x2="{lx}" y2="812" stroke="{ACCENT}" stroke-width="1.2"/>')
    # series: muted first, focal last
    for s in sorted(data, key=lambda s: ORDER.index(s["key"] or s["entity"])):
        k = s["key"] or s["entity"]
        col, r, lw, op = STYLE[k]
        pts = " ".join(f"{x(d)},{y(c)}" for d, c in s["points"])
        a(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="{lw}" '
          'stroke-linejoin="round" stroke-linecap="round"/>')
        fill = ACCENT if k == "2B" else INK if k == "nano" else "rgba(79,93,117,0.20)"
        for d, c in s["points"]:
            a(f'<circle cx="{x(d)}" cy="{y(c)}" r="{r}" fill="{PAPER}"/>')
            a(f'<circle data-name="{s["label"]}" data-x="{d}" data-y="{c}" cx="{x(d)}" cy="{y(c)}" r="{r}" '
              f'fill="{fill}" stroke="{col}" stroke-opacity="{op}" stroke-width="1.5"/>')
    for tx, ty, t, col, w, anc in LABELS:
        a(f'<text x="{tx}" y="{ty}" fill="{col}" font-size="18" font-weight="{w}" font-family="{SANS}" text-anchor="{anc}">{t}</text>')
    a(f'<text x="{lx - 120}" y="846" fill="{ACCENT}" font-size="34" font-family="{SERIF}">'
      '지연 0.26초에 CER 2.14%</text>')
    # footer
    a('<line x1="100" y1="952" x2="1020" y2="952" stroke="rgba(45,49,66,0.12)" stroke-width="1"/>')
    a(f'<text x="100" y="994" fill="{INK}" font-size="20" font-weight="500" font-family="{MONO}">pip install transcribe2-streaming</text>')
    a(f'<text x="1020" y="994" fill="{MUTED}" font-size="15" font-family="{MONO}" text-anchor="end">github.com/june-oh/transcribe2-streaming</text>')
    a(f'<text x="100" y="1032" fill="{SOFT}" font-size="15" font-family="{SANS}">'
      '지연: 단어가 끝난 뒤 글자가 뜨기까지 (계산 시간 제외) · CER: kocer 0.5.3 · RTX 4090</text>')
    return "\n      ".join(o)


HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Transcribe 2 streaming · CER vs delay</title>
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&family=Noto+Sans+KR:wght@400;500;600&family=Noto+Serif+KR:wght@400&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ background: {paper}; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    svg {{ width: 100%; min-width: 1080px; max-width: 1080px; display: block; margin: 0 auto; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="diagram-container">
    <svg viewBox="0 0 1080 1080" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="social-card-title social-card-desc">
      <title id="social-card-title">Transcribe 2 streaming: CER vs delay</title>
      <desc id="social-card-desc">On FLEURS Korean test, Transcribe 2 2B streaming reaches 2.14% CER at 0.26 s delay, below Whisper turbo with AlignAtt, Nemotron 3.5 Streaming and SimulStreaming.</desc>
      <defs>
        <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="0.9" fill="rgba(45,49,66,0.10)"/>
        </pattern>
      </defs>
      {body}
    </svg>
  </div>
</body>
</html>
"""


def main():
    out = ROOT / "docs/src/social-card.html"
    out.write_text(HTML.format(paper=PAPER, body=svg()), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
