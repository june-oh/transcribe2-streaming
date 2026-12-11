"""Animated SVG demo for the README: committed text over audio time for one test utterance,
this package (2B, latency="low") next to Nemotron 3.5 Streaming (560 ms). Data come from the
frozen test runs; text appears at the audio time of the step that committed it.

    python docs/src/demo.py
"""
import gzip
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UTT = "3846981030131063538"   # one of the three test utterances drawn by the fixed rule in scripts/build_examples.py
ROWS = [
    ("Transcribe 2 2B · this package · latency=\"low\"", "cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32", "acc"),
    ("Nemotron 3.5 Streaming 0.6B · 560 ms chunks", "nemotron_cache_L6_560ms", "ink2"),
]
THEMES = {
    "light": dict(bg="#ffffff", panel="#f6f8fa", rule="#d0d7de", ink="#1f2328", ink2="#59636e", acc="#1a62b5"),
    "dark": dict(bg="#0d1117", panel="#161b22", rule="#30363d", ink="#e6edf3", ink2="#9198a1", acc="#4a9cf0"),
}
W, PAD, ROW_H = 880, 28, 74
HOLD = 2.5


def timeline(run):
    with gzip.open(ROOT / f"results/test/runs/{run}.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r["utt_id"] == UTT:
                # the package's display rule: hold back an incomplete syllable (trailing U+FFFD)
                # and keep the shown text when a step does not extend it
                steps, last, ev = [], "", r["events"]
                for i, (arrival, _c, _d, committed, _s) in enumerate(ev):
                    text = committed.rstrip(chr(0xFFFD)).strip()
                    if i < len(ev) - 1 and not text.startswith(last):
                        text = last
                    if text != last:
                        steps.append((arrival, text))
                        last = text
                return r["dur"], steps, r["ref"]
    raise KeyError(run)


def build(theme):
    c = THEMES[theme]
    data, ref = [], ""
    for label, run, tone in ROWS:
        d, steps, ref = timeline(run)
        data.append((label, d, steps, tone))
    dur = max(d for _, d, _, _ in data)
    total = dur + HOLD
    H = PAD * 2 + 34 + ROW_H * len(data) + 22
    pct = lambda t: f"{100 * t / total:.3f}%"
    css, body = [], []
    n = 0
    for i, (label, _d, steps, tone) in enumerate(data):
        y = PAD + 34 + i * ROW_H
        body.append(f'<text x="{PAD}" y="{y + 16}" class="lab" fill="{c[tone] if tone == "acc" else c["ink2"]}">{escape(label)}</text>')
        for j, (t, text) in enumerate(steps):
            end = steps[j + 1][0] if j + 1 < len(steps) else total
            n += 1
            css.append(f"@keyframes k{n}{{0%,{pct(t)}{{opacity:0}}{pct(t + 0.001)},{pct(end)}{{opacity:1}}{pct(end + 0.001)},100%{{opacity:0}}}}"
                       f".s{n}{{animation:k{n} {total:.2f}s step-end infinite}}")
            last = " last" if j + 1 == len(steps) else ""
            body.append(f'<text x="{PAD}" y="{y + 46}" class="txt s{n}{last}">{escape(text)}</text>')
    # progress bar and clock
    bar_y = PAD + 6
    css.append(f"@keyframes bar{{0%{{transform:scaleX(0)}}{pct(dur)}{{transform:scaleX(1)}}100%{{transform:scaleX(1)}}}}"
               f".bar{{transform-box:fill-box;transform-origin:0 50%;animation:bar {total:.2f}s linear infinite}}")
    clock = []
    for k in range(int(dur * 2) + 1):
        t = k / 2
        n += 1
        end = min((k + 1) / 2, total) if k < int(dur * 2) else total
        css.append(f"@keyframes k{n}{{0%,{pct(t)}{{opacity:0}}{pct(t + 0.001)},{pct(end)}{{opacity:1}}{pct(end + 0.001)},100%{{opacity:0}}}}"
                   f".s{n}{{animation:k{n} {total:.2f}s step-end infinite}}")
        clock.append(f'<text x="{W - PAD}" y="{bar_y + 4}" text-anchor="end" class="clk s{n}">{t:4.1f} s / {dur:.1f} s</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Streaming demo on a FLEURS Korean test sentence: text from this package appears while the audio plays, next to Nemotron 3.5 Streaming.">
<style>
text{{font-family:-apple-system,"Segoe UI","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif}}
.lab{{font-size:13px;font-weight:600}}
.txt{{font-size:18px;fill:{c["ink"]};opacity:0}}
.clk{{font-size:12px;fill:{c["ink2"]};font-variant-numeric:tabular-nums;opacity:0}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{.txt,.clk,.bar{{animation:none}}.txt.last{{opacity:1}}}}
</style>
<rect width="{W}" height="{H}" rx="10" fill="{c["panel"]}" stroke="{c["rule"]}"/>
<text x="{PAD}" y="{bar_y + 4}" class="clk" style="opacity:1">audio received</text>
<rect x="{PAD + 110}" y="{bar_y - 4}" width="{W - 2 * PAD - 230}" height="8" rx="4" fill="{c["rule"]}"/>
<rect class="bar" x="{PAD + 110}" y="{bar_y - 4}" width="{W - 2 * PAD - 230}" height="8" rx="4" fill="{c["acc"]}"/>
{"".join(clock)}
{"".join(body)}
<text x="{PAD}" y="{H - PAD + 4}" class="clk" style="opacity:1">reference (FLEURS): {escape(ref)}</text>
</svg>'''
    out = ROOT / f"docs/assets/demo-{theme}.svg"
    out.write_text(svg, encoding="utf-8")
    print(out, len(svg))


for th in THEMES:
    build(th)
