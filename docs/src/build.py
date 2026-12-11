"""Assemble docs/index.html: inline the diagrams and the chart data into the template.

    python docs/src/diagrams.py && python docs/src/chart.py && python docs/src/build.py
"""
import hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent
DOCS = SRC.parent


def main():
    html = (SRC / "index.template.html").read_text(encoding="utf-8")
    for name in ("d1-ko", "d1-en", "d2-ko", "d2-en"):
        html = html.replace(f"<!--svg:{name}-->", (SRC / "diagrams" / f"{name}.svg").read_text(encoding="utf-8"))
    html = html.replace("__CHART_DATA__", (DOCS / "chart-data.json").read_text(encoding="utf-8").replace("</", r"<\/"))
    html = html.replace("__EXAMPLES_DATA__", (DOCS / "examples.json").read_text(encoding="utf-8").replace("</", r"<\/"))
    style = (SRC / "diagrams" / "diagrams.css").read_text(encoding="utf-8")
    css = (DOCS / "style.css").read_text(encoding="utf-8")
    marker = "/* diagrams (generated) */"
    css = css.split(marker)[0].rstrip() + f"\n\n{marker}\n{style.strip()}\n"
    (DOCS / "style.css").write_text(css, encoding="utf-8")
    v = hashlib.sha1((css + (DOCS / "app.js").read_text(encoding="utf-8")).encode()).hexdigest()[:8]
    (DOCS / "index.html").write_text(html.replace("__V__", v), encoding="utf-8")
    print("docs/index.html", v)


if __name__ == "__main__":
    main()
