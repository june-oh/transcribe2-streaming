// Language and theme switches, the CER-versus-delay chart (hover, focus or tap a point for its setting), and copy buttons.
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
    whisper: { ko: ["임계값 0.32초", "임계값 0.64초", "임계값 1.28초"], en: ["threshold 0.32 s", "threshold 0.64 s", "threshold 1.28 s"] },
    nemotron: { ko: ["청크 80 ms", "청크 320 ms", "청크 560 ms", "청크 1120 ms"], en: ["chunk 80 ms", "chunk 320 ms", "chunk 560 ms", "chunk 1120 ms"] },
    simul: { ko: ["최소 청크 0.5초", "최소 청크 1.0초"], en: ["min chunk 0.5 s", "min chunk 1.0 s"] }
  };
  function settingsFor(key, lang) { var v = SETTINGS[key]; return !v ? [] : Array.isArray(v) ? v : v[lang]; }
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
    var W = Math.max(320, Math.min(760, Math.round(box.clientWidth || 760))), narrow = W < 560;
    var H = narrow ? 280 : 320, L = 44, R = 16, T = 28, B = 44, xmax = 1.4, ymax = 8;
    var x = function (v) { return L + v / xmax * (W - L - R); };
    var y = function (v) { return T + (1 - v / ymax) * (H - T - B); };
    box.textContent = "";
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img",
      "aria-label": lang === "en" ? "CER against mean delay for five streaming systems" : "스트리밍 시스템 다섯 개의 CER과 평균 지연" }, box);
    for (var g = 0; g <= ymax; g += 2) {
      el("line", { x1: L, x2: W - R, y1: y(g), y2: y(g), "class": "grid" }, svg);
      el("text", { x: L - 8, y: y(g) + 4, "text-anchor": "end", "class": "muted" }, svg).textContent = g + "%";
    }
    var step = narrow ? 0.4 : 0.2;
    for (var i = 0; i * step <= xmax + 1e-9; i++) {
      el("text", { x: x(i * step), y: H - B + 20, "text-anchor": "middle", "class": "muted" }, svg).textContent = (i * step).toFixed(1);
    }
    el("text", { x: L - 8, y: T - 12, "text-anchor": "start", "class": "muted" }, svg).textContent = "CER (%)";
    el("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle", "class": "muted" }, svg).textContent =
      lang === "en" ? "mean delay (s)" : "평균 지연 (초)";
    data.forEach(function (s) {
      var c = css(VAR[s.entity]);
      var pts = s.points.filter(function (p) { return p[1] <= ymax; });
      var d = pts.map(function (p, i) { return (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); }).join(" ");
      el("path", { d: d, fill: "none", stroke: c, "stroke-width": s.entity === "ours" ? 2.5 : 2,
        "stroke-dasharray": s.key === "nano" ? "6 4" : "none", "stroke-linejoin": "round" }, svg);
      if (s.key === "2B") {
        var hp = s.points[0];
        el("text", { x: x(hp[0]) + 8, y: y(hp[1]) + 24, "class": "note-pt" }, svg).textContent =
          hp[1].toFixed(2) + "% · " + hp[0].toFixed(2) + (lang === "en" ? " s" : "초");
      }
      pts.forEach(function (p, i) {
        el("circle", { cx: x(p[0]), cy: y(p[1]), r: 5, fill: c, stroke: css("--panel"), "stroke-width": 2 }, svg);
        var hit = el("circle", { cx: x(p[0]), cy: y(p[1]), r: 14, fill: "transparent", tabindex: 0 }, svg);
        var setting = settingsFor(s.key || s.entity, lang)[s.points.indexOf(p)] || "";
        var label = s.label + (setting ? " · " + setting : "");
        var text = label + "\nCER " + p[1].toFixed(2) + "%  ·  " + (lang === "en" ? "delay " : "지연 ") + p[0].toFixed(2) + (lang === "en" ? " s" : "초");
        hit.setAttribute("aria-label", text.replace("\n", ", "));
        function show() {
          tip.textContent = text;
          var r = hit.getBoundingClientRect();
          tip.style.left = (r.left + r.width / 2) + "px";
          tip.style.top = r.top + "px";
          tip.classList.add("on");
        }
        function hide() { tip.classList.remove("on"); }
        hit.addEventListener("click", show);
        hit.addEventListener("mouseenter", show);
        hit.addEventListener("focus", show);
        hit.addEventListener("mouseleave", hide);
        hit.addEventListener("blur", hide);
      });
    });
  }

  // headline point, labelled in the chart itself
  window.addEventListener("scroll", function () { tip.classList.remove("on"); }, { passive: true });
  var lastW = 0;
  window.addEventListener("resize", function () { if (box && Math.abs(box.clientWidth - lastW) > 8) { lastW = box.clientWidth; draw(); } });

  // ── copy buttons on code blocks ───────────────────────────
  document.querySelectorAll("pre.code").forEach(function (pre) {
    var b = document.createElement("button");
    b.type = "button"; b.className = "copy";
    function label() { return (root.dataset.lang === "en") ? "Copy" : "복사"; }
    b.textContent = label();
    b.addEventListener("click", function () {
      var code = pre.querySelector("code") || pre;
      var txt = code.innerText.replace(/\s+$/, "");
      (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(function () {
        b.textContent = root.dataset.lang === "en" ? "Copied" : "복사됨";
        setTimeout(function () { b.textContent = label(); }, 1400);
      }, function () {});
    });
    pre.appendChild(b);
    langButtons.forEach(function (lb) { lb.addEventListener("click", function () { b.textContent = label(); }); });
  });

  // ── example sentences: committed text follows the audio clock ──
  var exBox = document.getElementById("examples-list");
  var exNode = document.getElementById("examples-data");
  function textAt(steps, t) {
    var out = "";
    for (var i = 0; i < steps.length && steps[i][0] <= t + 1e-6; i++) out = steps[i][1];
    return out;
  }
  function renderExamples() {
    if (!exBox || !exNode) return;
    var lang = root.dataset.lang || "ko";
    var ex = JSON.parse(exNode.textContent).items;
    exBox.textContent = "";
    ex.forEach(function (item, n) {
      var fig = document.createElement("figure");
      fig.className = "ex";
      var cap = document.createElement("figcaption");
      cap.innerHTML = "<b>" + (lang === "en" ? "Sentence " : "문장 ") + (n + 1) + "</b> <span>" + item.dur.toFixed(1) + (lang === "en" ? " s" : "초") + "</span>";
      fig.appendChild(cap);
      var audio = document.createElement("audio");
      audio.controls = true; audio.preload = "metadata"; audio.src = "audio/" + item.id + ".mp3";
      audio.setAttribute("aria-label", (lang === "en" ? "Audio of sentence " : "문장 음성 ") + (n + 1));
      fig.appendChild(audio);
      var ref = document.createElement("p");
      ref.className = "ex-ref";
      ref.innerHTML = "<span>" + (lang === "en" ? "Reference" : "정답") + "</span>";
      ref.appendChild(document.createTextNode(item.ref));
      fig.appendChild(ref);
      var rows = [];
      var tbl = document.createElement("table");
      tbl.className = "ex-rows";
      item.systems.forEach(function (s) {
        var tr = document.createElement("tr");
        if (s.key === "2b" || s.key === "nano") tr.className = "pkg";
        var th = document.createElement("th"); th.scope = "row"; th.textContent = s.label;
        var td = document.createElement("td"); td.className = "ex-text"; td.textContent = s.steps.length ? s.steps[s.steps.length - 1][1] : "";
        var c = document.createElement("td"); c.className = "num"; c.textContent = "CER " + s.cer.toFixed(1) + "%";
        tr.appendChild(th); tr.appendChild(td); tr.appendChild(c); tbl.appendChild(tr);
        rows.push([td, s.steps]);
      });
      fig.appendChild(tbl);
      var raf = 0;
      function paint() {
        var t = audio.currentTime;
        var done = audio.ended || (audio.paused && t === 0);
        rows.forEach(function (r) { r[0].textContent = done ? (r[1].length ? r[1][r[1].length - 1][1] : "") : textAt(r[1], t); });
      }
      function loop() { paint(); if (!audio.paused) raf = requestAnimationFrame(loop); }
      audio.addEventListener("play", function () {
        exBox.querySelectorAll("audio").forEach(function (o) { if (o !== audio) o.pause(); });
        cancelAnimationFrame(raf); loop();
      });
      audio.addEventListener("seeked", paint);
      audio.addEventListener("ended", paint);
      exBox.appendChild(fig);
    });
  }
  langButtons.forEach(function (lb) { lb.addEventListener("click", renderExamples); });
  renderExamples();

  syncToggle();
  setLang(root.dataset.lang || "ko");
})();
