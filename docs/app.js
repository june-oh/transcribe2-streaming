// Language and theme switches, and the CER-versus-delay chart (hover a point for its setting).
(function () {
  var root = document.documentElement;
  var TITLES = {
    ko: "Transcribe 2를 스트리밍으로: 말하는 동안 글자가 뜨는 한국어 음성인식",
    en: "Transcribe 2, streaming: Korean speech recognition that writes while you talk"
  };

  // ── language ──────────────────────────────────────────────
  var langButtons = document.querySelectorAll(".lang button");
  function setLang(lang) {
    root.dataset.lang = lang;
    root.lang = lang;
    document.title = TITLES[lang];
    langButtons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.set === lang)); });
    try { localStorage.setItem("lang", lang); } catch (e) {}
    draw();
  }
  langButtons.forEach(function (b) { b.addEventListener("click", function () { setLang(b.dataset.set); }); });

  // ── theme ─────────────────────────────────────────────────
  var toggle = document.querySelector(".theme-toggle");
  function isDark() {
    return root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function syncToggle() { toggle.setAttribute("aria-checked", String(isDark())); }
  toggle.addEventListener("click", function () {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch (e) {}
    syncToggle();
    draw();
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { syncToggle(); draw(); });

  // ── chart ─────────────────────────────────────────────────
  var data = JSON.parse(document.getElementById("chart-data").textContent);
  var SETTINGS = {
    "2B": ["low", "balanced", "accurate"], nano: ["low", "balanced", "accurate"],
    whisper: ["thr 0.32 s", "thr 0.64 s", "thr 1.28 s"],
    nemotron: ["80 ms", "320 ms", "560 ms", "1120 ms"], simul: ["0.5 s", "1.0 s"]
  };
  var VAR = { ours: "--cohere", whisper: "--whisper", nemotron: "--nemotron", simul: "--simul" };
  var box = document.getElementById("trade-chart");
  var tip = document.getElementById("tip");
  var ns = "http://www.w3.org/2000/svg";
  function el(name, attrs, parent) {
    var e = document.createElementNS(ns, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function css(v) { return getComputedStyle(root).getPropertyValue(v).trim(); }

  function draw() {
    if (!box) return;
    var lang = root.dataset.lang || "ko";
    var W = 760, H = 320, L = 48, R = 20, T = 16, B = 44, xmax = 1.4, ymax = 8;
    var x = function (v) { return L + v / xmax * (W - L - R); };
    var y = function (v) { return T + (1 - v / ymax) * (H - T - B); };
    box.textContent = "";
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img",
      "aria-label": lang === "en" ? "CER against mean delay for five streaming systems" : "스트리밍 시스템 다섯 개의 CER과 평균 지연" }, box);
    for (var g = 0; g <= ymax; g += 2) {
      el("line", { x1: L, x2: W - R, y1: y(g), y2: y(g), "class": "grid" }, svg);
      el("text", { x: L - 8, y: y(g) + 4, "text-anchor": "end", "class": "muted" }, svg).textContent = g + "%";
    }
    for (var i = 0; i <= 7; i++) {
      el("text", { x: x(i * 0.2), y: H - B + 20, "text-anchor": "middle", "class": "muted" }, svg).textContent = (i * 0.2).toFixed(1);
    }
    el("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle", "class": "muted" }, svg).textContent =
      lang === "en" ? "mean delay (s)" : "평균 지연 (초)";
    data.forEach(function (s) {
      var c = css(VAR[s.entity]);
      var pts = s.points.filter(function (p) { return p[1] <= ymax; });
      var d = pts.map(function (p, i) { return (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); }).join(" ");
      el("path", { d: d, fill: "none", stroke: c, "stroke-width": s.entity === "ours" ? 2.5 : 2,
        "stroke-dasharray": s.key === "nano" ? "6 4" : "none", "stroke-linejoin": "round" }, svg);
      pts.forEach(function (p, i) {
        el("circle", { cx: x(p[0]), cy: y(p[1]), r: 5, fill: c, stroke: css("--panel"), "stroke-width": 2 }, svg);
        var hit = el("circle", { cx: x(p[0]), cy: y(p[1]), r: 14, fill: "transparent", tabindex: 0 }, svg);
        var setting = (SETTINGS[s.key || s.entity] || [])[s.points.indexOf(p)] || "";
        var label = s.label + (setting ? " · " + setting : "");
        var text = label + "\nCER " + p[1].toFixed(2) + "%  ·  " + (lang === "en" ? "delay " : "지연 ") + p[0].toFixed(2) + (lang === "en" ? " s" : "초");
        hit.setAttribute("aria-label", text.replace("\n", ", "));
        function show(ev) {
          tip.textContent = text;
          tip.hidden = false;
          var r = hit.getBoundingClientRect();
          tip.style.left = (r.left + r.width / 2 + window.scrollX) + "px";
          tip.style.top = (r.top + window.scrollY - 8) + "px";
        }
        function hide() { tip.hidden = true; }
        hit.addEventListener("mouseenter", show);
        hit.addEventListener("focus", show);
        hit.addEventListener("mouseleave", hide);
        hit.addEventListener("blur", hide);
      });
    });
  }

  syncToggle();
  setLang(root.dataset.lang || "ko");
})();
