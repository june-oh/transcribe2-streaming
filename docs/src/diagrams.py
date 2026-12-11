"""Builds the two method diagrams of the write-up as inline SVG (Korean and English), themed by the page's CSS
variables. Run from the repo root: python docs/src/diagrams.py  -> docs/src/diagrams/*.svg and *_preview.html
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent / "diagrams"

T = {
    "ko": {
        "d1_title": "스트리밍 방식 네 가지: 매 단계 인코더가 보는 오디오",
        "d1_desc": "고정 분할, LocalAgreement, 캐시 기반, AlignAtt와 무음 패딩이 1초마다 어떤 오디오를 인코딩하고 어디까지 글자를 확정하는지 비교한다.",
        "lanes": [
            ("고정 분할", ["조각마다 따로 인식,", "앞 조각 문맥 없음"]),
            ("LocalAgreement", ["매번 처음부터 다시 인식,", "두 번 연속 같은 부분만 확정"]),
            ("캐시 기반", ["새 조각만 인코딩,", "이전 상태는 캐시로 이어받음"]),
            ("AlignAtt + 무음 패딩", ["매번 처음부터 + 무음 0.32초,", "끝에서 임계값 안쪽은 미룸"]),
        ],
        "axis": "받은 오디오 (초)",
        "step": "단계",
        "leg_enc": "인코더 입력",
        "leg_new": "이번에 새로 온 오디오",
        "leg_pad": "덧붙인 무음",
        "leg_commit": "여기까지 확정",
        "leg_cache": "캐시로 이어받은 앞부분",
        "cache": "캐시",
        "d2_title": "한 단계 확대: 2.0초까지 받았을 때",
        "d2_desc": "받은 2.0초 뒤에 무음 0.32초를 붙여 인코딩하고, 디코더가 만든 토큰이 가리키는 위치가 실제 끝에서 0.64초 안쪽이면 그 토큰에서 멈춘다.",
        "tokens": ["다리", "밑", "수직", "간격"],
        "audio": "받은 오디오",
        "pad": "무음 0.32초",
        "thr": "임계값 0.64초",
        "end": "실제 끝",
        "committed": "확정",
        "stopped": "멈춤, 다음 단계에 다시",
        "frames": "인코더 프레임 (80 ms)",
        "att": "가장 강하게 보는 프레임",
    },
    "en": {
        "d1_title": "Four ways to stream: what the encoder sees at each step",
        "d1_desc": "Fixed cuts, LocalAgreement, cache-aware streaming and AlignAtt with silence padding, compared by the audio each one encodes every second and how far it commits text.",
        "lanes": [
            ("Fixed cuts", ["each piece on its own,", "no context from before"]),
            ("LocalAgreement", ["re-run from the start,", "commit what two runs agree on"]),
            ("Cache-aware", ["encode only the new chunk,", "carry state in a cache"]),
            ("AlignAtt + padding", ["re-run from the start + 0.32 s,", "hold back within threshold"]),
        ],
        "axis": "audio received (s)",
        "step": "step",
        "leg_enc": "encoder input",
        "leg_new": "audio new at this step",
        "leg_pad": "appended silence",
        "leg_commit": "committed up to here",
        "leg_cache": "earlier audio, from cache",
        "cache": "cache",
        "d2_title": "One step up close: 2.0 s received",
        "d2_desc": "The 2.0 s received is encoded with 0.32 s of silence after it; decoding stops at the first token whose attended frame lies within 0.64 s of the real end.",
        "tokens": ["다리", "밑", "수직", "간격"],
        "audio": "audio received",
        "pad": "0.32 s silence",
        "thr": "threshold 0.64 s",
        "end": "real end",
        "committed": "committed",
        "stopped": "stop, retry next step",
        "frames": "encoder frames (80 ms)",
        "att": "frame attended most",
    },
}

STYLE = """
  .dg text { font-family: var(--font-body); fill: var(--ink); }
  .dg .name { font-size: 15px; font-weight: 600; }
  .dg .sub { font-size: 12px; fill: var(--ink-2); }
  .dg .tick { font-size: 12px; fill: var(--ink-2); font-family: var(--font-code); }
  .dg .lab { font-size: 12px; fill: var(--ink-2); }
  .dg .lab.acc { fill: var(--accent-text); font-weight: 600; }
  .dg .tok { font-size: 14px; font-weight: 600; }
  .dg .rule { stroke: var(--rule); stroke-width: 1; fill: none; }
  .dg .base { stroke: var(--ink-2); stroke-width: 1; fill: none; }
  .dg .enc { fill: var(--panel); stroke: var(--rule-strong); stroke-width: 1; }
  .dg .new { fill: var(--ink-2); fill-opacity: 0.28; }
  .dg .pad { fill: var(--accent); fill-opacity: 0.14; stroke: var(--accent); stroke-width: 1; }
  .dg .thr { fill: none; stroke: var(--accent); stroke-width: 1.25; stroke-dasharray: 4 3; }
  .dg .cached { fill: none; stroke: var(--ink-2); stroke-width: 1; stroke-dasharray: 3 3; }
  .dg .mark { fill: var(--ink); }
  .dg .mark.acc { fill: var(--accent); }
  .dg .link { stroke: var(--ink-2); stroke-width: 1.25; fill: none; }
  .dg .link.acc { stroke: var(--accent); stroke-dasharray: 4 3; }
  .dg .box { fill: var(--bg); stroke: var(--ink-2); stroke-width: 1; }
  .dg .box.acc { stroke: var(--accent); stroke-width: 1.5; }
  .dg .frame { stroke: var(--ink-2); stroke-opacity: 0.45; stroke-width: 1; }
  .dg .mask { fill: var(--bg); }
"""


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, cls, anchor="start"):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{esc(s)}</text>'


def tri(x, y, acc=False):
    """Upward triangle marker with its tip at (x, y)."""
    return f'<path d="M{x} {y} L{x - 6} {y + 9} L{x + 6} {y + 9} Z" class="mark{" acc" if acc else ""}"/>'


def d1(lang):
    t = T[lang]
    slug = f"d1-{lang}"
    W, X0, PX = 960, 268, 184          # time 0 at x=268, 184 px per second (3.32 s -> 879)
    x = lambda s: round(X0 + s * PX)
    TOP, LANE, ROW, BAR = 40, 116, 28, 16
    parts = []
    # axis
    axis_y = TOP + 4 * LANE + 8
    for s in range(4):
        parts.append(f'<line x1="{x(s)}" y1="{TOP - 8}" x2="{x(s)}" y2="{axis_y}" class="rule"/>')
        parts.append(text(x(s), axis_y + 20, f"{s}", "tick", "middle"))
    parts.append(text((x(0) + x(3)) // 2, axis_y + 44, t["axis"], "lab", "middle"))
    for i, (name, sub) in enumerate(t["lanes"]):
        ly = TOP + i * LANE
        if i:
            parts.append(f'<line x1="24" y1="{ly - 12}" x2="{W - 24}" y2="{ly - 12}" class="rule"/>')
        parts.append(text(24, ly + 18, name, "name"))
        for k, line in enumerate(sub):
            parts.append(text(24, ly + 40 + k * 18, line, "sub"))
        for j in range(3):           # steps at 1, 2, 3 s
            end = j + 1
            y = ly + 4 + j * ROW
            if i == 0:               # fixed cuts: piece [j, j+1]
                a, b, new_a = j, end, j
            elif i == 2:             # cache-aware: chunk [j, j+1]
                a, b, new_a = j, end, j
            else:                    # re-encode from the start
                a, b, new_a = 0, end, j
            if i == 2 and j:         # earlier audio is not encoded again; its state comes from the cache
                parts.append(f'<rect x="{x(0)}" y="{y}" width="{x(j) - x(0)}" height="{BAR}" rx="3" class="cached"/>')
            parts.append(f'<rect x="{x(a)}" y="{y}" width="{x(b) - x(a)}" height="{BAR}" rx="3" class="enc"/>')
            parts.append(f'<rect x="{x(new_a)}" y="{y}" width="{x(b) - x(new_a)}" height="{BAR}" rx="3" class="new"/>')
            if i == 3:
                parts.append(f'<rect x="{x(b)}" y="{y}" width="{x(b + 0.32) - x(b)}" height="{BAR}" rx="3" class="pad"/>')
                parts.append(f'<rect x="{x(b - 0.64)}" y="{y - 3}" width="{x(b) - x(b - 0.64)}" height="{BAR + 6}" rx="3" class="thr"/>')
            commit = {0: end, 1: end - 1, 2: end, 3: end - 0.64}[i]
            if commit > 0:
                parts.append(tri(x(commit), y + BAR - 2, acc=(i == 3)))
    # legend strip
    ly = axis_y + 72
    lx = 24
    items = [("enc", t["leg_enc"]), ("new", t["leg_new"]), ("cached", t["leg_cache"]), ("pad", t["leg_pad"]),
             ("tri", t["leg_commit"])]
    for kind, label in items:
        if kind == "tri":
            parts.append(tri(lx + 10, ly - 6))
        else:
            if kind != "cached":
                parts.append(f'<rect x="{lx}" y="{ly - 9}" width="24" height="12" rx="2" class="enc"/>')
            if kind != "enc":
                parts.append(f'<rect x="{lx}" y="{ly - 9}" width="24" height="12" rx="2" class="{kind}"/>')
        parts.append(text(lx + 32, ly + 2, label, "lab"))
        lx += round(32 + 12 * sum(1 if ord(c) > 0x1100 else 0.55 for c in label) + 32)
    H = ly + 24
    return svg(slug, W, H, t["d1_title"], t["d1_desc"], parts)


def d2(lang):
    t = T[lang]
    slug = f"d2-{lang}"
    W, X0, PX = 960, 96, 320            # 0..2.32 s -> 96..838
    x = lambda s: round(X0 + s * PX)
    AUD_Y, AUD_H = 232, 28
    TOK_Y = 96
    parts = []
    # thr zone and pad first (behind)
    parts.append(f'<rect x="{x(2.0 - 0.64)}" y="{TOK_Y - 28}" width="{x(2.0) - x(2.0 - 0.64)}" height="{AUD_Y + AUD_H + 12 - TOK_Y + 28}" rx="4" class="thr"/>')
    parts.append(f'<rect x="{x(0)}" y="{AUD_Y}" width="{x(2.0) - x(0)}" height="{AUD_H}" rx="4" class="enc"/>')
    parts.append(f'<rect x="{x(2.0)}" y="{AUD_Y}" width="{x(2.32) - x(2.0)}" height="{AUD_H}" rx="4" class="pad"/>')
    # encoder frames
    f = 0.0
    while f < 2.32 - 1e-9:
        parts.append(f'<line x1="{x(f)}" y1="{AUD_Y + AUD_H + 6}" x2="{x(f)}" y2="{AUD_Y + AUD_H + 14}" class="frame"/>')
        f += 0.08
    parts.append(text(x(0), AUD_Y + AUD_H + 34, t["frames"], "lab"))
    parts.append(text((x(0) + x(2.0)) // 2, AUD_Y + 19, t["audio"], "sub", "middle"))
    parts.append(text((x(2.0) + x(2.32)) // 2, AUD_Y + AUD_H + 34, t["pad"], "lab acc", "middle"))
    # end marker
    parts.append(f'<line x1="{x(2.0)}" y1="{TOK_Y - 40}" x2="{x(2.0)}" y2="{AUD_Y + AUD_H + 18}" class="base"/>')
    parts.append(text(x(2.0) + 8, TOK_Y - 44, t["end"], "lab", "start"))
    parts.append(text((x(1.36) + x(2.0)) // 2, TOK_Y - 36, t["thr"], "lab acc", "middle"))
    # tokens over the frame they attend to; the last one lands inside thr
    attended = [0.40, 0.72, 1.04, 1.60]
    for k, (tok, a) in enumerate(zip(t["tokens"], attended)):
        acc = k == 3
        w = 56
        bx = x(a) - w // 2
        parts.append(f'<line x1="{x(a)}" y1="{TOK_Y + 32}" x2="{x(a)}" y2="{AUD_Y - 2}" class="link{" acc" if acc else ""}"/>')
        parts.append(f'<rect x="{bx}" y="{TOK_Y}" width="{w}" height="32" rx="6" class="box{" acc" if acc else ""}"/>')
        parts.append(text(x(a), TOK_Y + 21, tok, "tok", "middle"))
        parts.append(f'<circle cx="{x(a)}" cy="{AUD_Y - 2}" r="3.5" class="mark{" acc" if acc else ""}"/>')
    # captions under tokens
    bl, br, by = x(0.40) - 28, x(1.04) + 28, TOK_Y - 16
    parts.append(f'<path d="M{bl} {by + 6} V{by} H{br} V{by + 6}" class="base"/>')
    parts.append(text((bl + br) // 2, by - 8, t["committed"], "lab", "middle"))
    parts.append(text(x(1.60), TOK_Y - 10, t["stopped"], "lab acc", "middle"))
    parts.append(text(x(0.40) - 10, (TOK_Y + 32 + AUD_Y) // 2 + 4, t["att"], "lab", "end"))
    H = AUD_Y + AUD_H + 56
    return svg(slug, W, H, t["d2_title"], t["d2_desc"], parts)


def svg(slug, W, H, title, desc, parts):
    body = "\n  ".join(p for p in parts if p)
    return (f'<svg class="dg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-labelledby="{slug}-title {slug}-desc">\n  <title id="{slug}-title">{esc(title)}</title>\n'
            f'  <desc id="{slug}-desc">{esc(desc)}</desc>\n  {body}\n</svg>')


PREVIEW = """<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>
:root {{ --bg:#fdfdfe; --panel:#eff1f5; --ink:#1c2230; --ink-2:#5b6272; --rule:#e1e4ea; --rule-strong:#b9bfca;
  --accent:#257de0; --font-body:"Pretendard Variable",sans-serif; --font-code:ui-monospace,Consolas,monospace; }}
body {{ background:var(--bg); margin:0; padding:32px; }}
.diagram-container {{ width:100%; overflow-x:auto; }}
svg {{ width:100%; min-width:960px; display:block; }}
{style}
</style></head><body><div class="diagram-container">{svg}</div></body></html>
"""


def main():
    OUT.mkdir(exist_ok=True)
    for lang in ("ko", "en"):
        for name, fn in (("d1", d1), ("d2", d2)):
            s = fn(lang)
            (OUT / f"{name}-{lang}.svg").write_text(s, encoding="utf-8")
            (OUT / f"{name}-{lang}_preview.html").write_text(
                PREVIEW.format(lang=lang, title=f"{name}-{lang}", style=STYLE, svg=s), encoding="utf-8")
    (OUT / "diagrams.css").write_text(STYLE, encoding="utf-8")
    print("ok")


if __name__ == "__main__":
    main()
