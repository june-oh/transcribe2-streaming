// Language switch and the CER-versus-delay chart (test split, kocer CER, computation-unaware mean delay).
(function () {
  var root = document.documentElement;
  var buttons = document.querySelectorAll(".switch button");
  function setLang(lang) {
    root.dataset.lang = lang;
    root.lang = lang;
    buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.set === lang)); });
    document.title = lang === "en"
      ? "Streaming with an offline model, no training: Transcribe 2"
      : "오프라인 모델 Transcribe 2를 학습 없이 스트리밍으로";
    try { localStorage.setItem("lang", lang); } catch (e) {}
  }
  buttons.forEach(function (b) { b.addEventListener("click", function () { setLang(b.dataset.set); }); });
  setLang(root.dataset.lang || "ko");

  // [delay s, CER %] per point; points of one series are joined in order.
  var series = [
    { ko: "Transcribe 2 2B (개선)", en: "Transcribe 2 2B (ours)", color: "--ours", width: 2.5,
      pts: [[0.257, 2.14], [0.579, 1.73], [1.220, 1.52]] },
    { ko: "Transcribe 2 Nano (개선)", en: "Transcribe 2 Nano (ours)", color: "--ours", width: 2.5, dash: "6 4",
      pts: [[0.338, 3.57], [0.657, 3.12], [1.296, 2.51]] },
    { ko: "2B 개선 전", en: "2B before", color: "--ours-2", width: 1.5,
      pts: [[0.191, 2.70], [0.565, 1.84], [1.241, 1.62]] },
    { ko: "Nano 개선 전", en: "Nano before", color: "--ours-2", width: 1.5, dash: "6 4",
      pts: [[0.217, 4.63], [0.561, 3.75], [1.255, 2.79]] },
    { ko: "Whisper turbo (같은 시뮬레이터)", en: "Whisper turbo (same simulator)", color: "--whisper", width: 2,
      pts: [[0.265, 3.17], [0.589, 2.77], [1.223, 2.29]] },
    { ko: "Nemotron 3.5 Streaming", en: "Nemotron 3.5 Streaming", color: "--nemotron", width: 2,
      pts: [[0.087, 5.13], [0.149, 4.71], [0.246, 4.53], [0.504, 4.47]] },
    { ko: "SimulStreaming large-v3", en: "SimulStreaming large-v3", color: "--simul", width: 2,
      pts: [[0.389, 7.06], [0.635, 4.78]] },
    { ko: "SimulStreaming turbo", en: "SimulStreaming turbo", color: "--simul", width: 2, dash: "2 3",
      pts: [[0.482, 12.16], [0.706, 7.91]] }
  ];

  var W = 680, H = 412, L = 46, R = 16, T = 28, B = 44;
  var xMax = 1.4, yMax = 8;
  function x(v) { return L + (v / xMax) * (W - L - R); }
  function y(v) { return T + (1 - v / yMax) * (H - T - B); }
  var ns = "http://www.w3.org/2000/svg";
  function el(name, attrs, parent) {
    var e = document.createElementNS(ns, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    parent.appendChild(e);
    return e;
  }
  function color(v) { return getComputedStyle(root).getPropertyValue(v).trim(); }

  function draw(box, lang) {
    box.textContent = "";
    var svg = el("svg", { viewBox: "0 0 " + W + " " + (H + 22 * Math.ceil(series.length / 2)), role: "img" }, box);
    var grid = el("g", { "class": "grid" }, svg);
    for (var g = 0; g <= yMax; g += 2) {
      el("line", { x1: L, x2: W - R, y1: y(g), y2: y(g) }, grid);
      el("text", { x: L - 8, y: y(g) + 4, "text-anchor": "end" }, svg).textContent = g + "%";
    }
    for (var t = 0; t <= xMax + 1e-9; t += 0.2) {
      el("line", { x1: x(t), x2: x(t), y1: T, y2: H - B }, grid);
      el("text", { x: x(t), y: H - B + 18, "text-anchor": "middle" }, svg).textContent = t.toFixed(1);
    }
    el("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle" }, svg).textContent =
      lang === "en" ? "mean delay (s)" : "평균 지연 (초)";
    el("text", { x: L - 8, y: 12, "text-anchor": "end" }, svg).textContent = "CER";

    series.forEach(function (s) {
      var c = color(s.color);
      var pts = s.pts.filter(function (p) { return p[1] <= yMax; });
      var clipped = s.pts.length !== pts.length;
      var d = s.pts.map(function (p, i) {
        return (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(Math.min(p[1], yMax + 0.4)).toFixed(1);
      }).join(" ");
      el("path", { d: d, fill: "none", stroke: c, "stroke-width": s.width, "stroke-dasharray": s.dash || "none",
        "clip-path": "url(#plot-" + lang + ")" }, svg);
      pts.forEach(function (p) { el("circle", { cx: x(p[0]), cy: y(p[1]), r: 3.5, fill: c }, svg); });
      if (clipped) s.clipped = true;
    });
    var defs = el("defs", {}, svg);
    var cp = el("clipPath", { id: "plot-" + lang }, defs);
    el("rect", { x: L, y: T, width: W - L - R, height: H - T - B }, cp);

    var ly = H + 6;
    series.forEach(function (s, i) {
      var col = i % 2, row = Math.floor(i / 2);
      var lx = L + col * 320, yy = ly + row * 22;
      el("line", { x1: lx, x2: lx + 26, y1: yy, y2: yy, stroke: color(s.color), "stroke-width": s.width,
        "stroke-dasharray": s.dash || "none" }, svg);
      el("text", { x: lx + 34, y: yy + 4, "class": "label" }, svg).textContent = s[lang];
    });
  }

  function render() {
    var ko = document.getElementById("chart-ko"), en = document.getElementById("chart-en");
    if (ko) draw(ko, "ko");
    if (en) draw(en, "en");
  }
  render();
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", render);
  }
})();
