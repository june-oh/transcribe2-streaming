"""CER vs mean delay on FLEURS-ko test, as static SVG for the README (light and dark) and as JSON for the page.

    python docs/src/chart.py   -> docs/assets/chart-light.svg, chart-dark.svg, docs/chart-data.json
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results/test"

# entity -> (runs in order of delay, label); delay = computation-unaware mean (delay_ca0_mean), CER = kocer
SERIES = [
    ("ours", "2B", ["cohere2b_alignatt_s0.5_t0.32_k2_hdtop6_pad0.32", "cohere2b_alignatt_s0.5_t0.64_k2_hdtop6_pad0.32",
                    "cohere2b_alignatt_s0.5_t1.28_k2_hdtop6_pad0.32"], "Transcribe 2 2B"),
    ("ours", "nano", ["nano_alignatt_s0.5_t0.32_k2_pad0.32", "nano_alignatt_s0.5_t0.64_k2_pad0.32",
                      "nano_alignatt_s0.5_t1.28_k2_pad0.32"], "Transcribe 2 Nano"),
    ("whisper", "", ["whisper_turbo_alignatt_s0.5_t0.32_k2", "whisper_turbo_alignatt_s0.5_t0.64_k2",
                     "whisper_turbo_alignatt_s0.5_t1.28_k2"], "Whisper turbo + AlignAtt"),
    ("nemotron", "", ["nemotron_cache_L0_80ms", "nemotron_cache_L3_320ms", "nemotron_cache_L6_560ms",
                      "nemotron_cache_L13_1120ms"], "Nemotron 3.5 Streaming"),
    ("simul", "", ["simulv3_alignatt_s0.5_vac", "simulv3_alignatt_s1_vac"], "SimulStreaming large-v3"),
]
COLORS = {
    "light": {"ours": "#257de0", "whisper": "#f47230", "nemotron": "#00b894", "simul": "#8a8a8a",
              "bg": "#ffffff", "ink": "#191919", "ink2": "#666666", "grid": "#e6e6e6"},
    "dark": {"ours": "#338ced", "whisper": "#e76624", "nemotron": "#00a888", "simul": "#8a8a8a",
             "bg": "#0d1117", "ink": "#efefef", "ink2": "#9c9c9c", "grid": "#30363d"},
}


def load():
    k = {r["run"]: float(r["kocer"]) * 100 for r in csv.DictReader(open(RES / "kocer.csv", encoding="utf-8"))}
    d = {r["run"]: float(r["delay_ca0_mean"]) for r in csv.DictReader(open(RES / "summary.csv", encoding="utf-8"))}
    return [{"entity": e, "key": key, "label": label, "points": [[round(d[r], 3), round(k[r], 2)] for r in runs]}
            for e, key, runs, label in SERIES]


def svg(data, mode):
    c = COLORS[mode]
    W, H, L, R, T, B = 800, 460, 56, 190, 24, 76
    xmax, ymax = 1.4, 8.0
    x = lambda v: L + v / xmax * (W - L - R)
    y = lambda v: T + (1 - v / ymax) * (H - T - B)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
           '<title id="t">CER against mean delay, FLEURS Korean test</title>',
           '<desc id="d">Streaming CER and computation-unaware mean delay for Transcribe 2 with this library, '
           'Whisper turbo in the same simulator, Nemotron 3.5 Streaming and SimulStreaming.</desc>',
           f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>',
           f'<g font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif" font-size="13" fill="{c["ink2"]}">']
    for g in range(0, 9, 2):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="{c["grid"]}"/>')
        out.append(f'<text x="{L - 10}" y="{y(g) + 4:.1f}" text-anchor="end">{g}%</text>')
    for i in range(0, 8):
        t = i * 0.2
        out.append(f'<text x="{x(t):.1f}" y="{H - B + 22}" text-anchor="middle">{t:.1f}</text>')
    out.append(f'<text x="{(L + W - R) / 2:.1f}" y="{H - B + 46}" text-anchor="middle">mean delay (s), lower is faster</text>')
    out.append(f'<text x="{L - 10}" y="{T - 8}" text-anchor="end">CER</text>')
    ends = []
    for s in data:
        col = c[s["entity"]]
        pts = [p for p in s["points"] if p[1] <= ymax]
        dash = ' stroke-dasharray="6 4"' if s["key"] == "nano" else ""
        width = 2.5 if s["entity"] == "ours" else 2
        d = " ".join(f'{"L" if i else "M"}{x(p[0]):.1f} {y(p[1]):.1f}' for i, p in enumerate(pts))
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{width}"{dash} stroke-linejoin="round"/>')
        for p in pts:
            out.append(f'<circle cx="{x(p[0]):.1f}" cy="{y(p[1]):.1f}" r="4.5" fill="{col}" stroke="{c["bg"]}" stroke-width="2"/>')
        ends.append([y(pts[-1][1]), x(pts[-1][0]), s, col])
    # direct labels right of each series end, nudged apart vertically
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 18)
    for ly, ex, s, col in ends:
        weight = ' font-weight="600"' if s["entity"] == "ours" else ""
        fill = c["ink"] if s["entity"] == "ours" else c["ink2"]
        out.append(f'<text x="{W - R + 12}" y="{ly + 4:.1f}" fill="{fill}"{weight}>{s["label"]}</text>')
        out.append(f'<line x1="{ex + 8:.1f}" x2="{W - R + 6}" y1="{ly:.1f}" y2="{ly:.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="2 3"/>')
    out.append(f'<text x="{L}" y="{H - 8}" font-size="12">FLEURS ko test, 382 utterances; CER by kocer 0.5.3; '
               'whisper_streaming (23.2%, 1.69 s) is off the chart</text>')
    out.append("</g></svg>")
    return "\n".join(out)


def main():
    data = load()
    for mode in ("light", "dark"):
        (ROOT / f"docs/assets/chart-{mode}.svg").write_text(svg(data, mode), encoding="utf-8")
    (ROOT / "docs/chart-data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
