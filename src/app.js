import { makeView } from "./world.js";
import fr from "../locales/fr.json";
import en from "../locales/en.json";
import {
  createElement,
  Play,
  Pause,
  RotateCcw,
  BookOpen,
  Camera,
  Maximize,
  Ghost,
  Activity,
  Shuffle,
  Download,
  SlidersHorizontal,
  GitCompareArrows,
  X,
  Waypoints,
  ArrowRight,
} from "lucide";
const $ = (s) => document.querySelector(s);
const el = (id) => $("#" + id);
let language = localStorage.lang === "en" ? "en" : "fr";
let t = language === "en" ? en : fr;
let mode =
    new URLSearchParams(location.search).get("mode") === "place"
      ? "place"
      : "birth",
  state = "waiting",
  view,
  clip,
  version = 0,
  frame = 0,
  ghost = true,
  speed = 1,
  raf;
const configs = {
  birth: {
    size: 18,
    r: 0.218,
    p: 0.2,
    dx: 0,
    dy: 0,
    eta: 0,
    cut: "touch",
    sensor: "normalized",
    color: "red",
  },
  place: {
    size: 18,
    r: 0.218,
    p: 0.38,
    gr: 0.22,
    gp: -0.65,
    dx: 0,
    dy: 0,
    eta: 0,
    cut: "clocked",
    sensor: "normalized",
    color: "red",
  },
  life: {
    size: 18,
    r: 0.218,
    p: 0.2,
    dx: 22,
    dy: -14,
    eta: 0.5,
    cut: "none",
    sensor: "ideal",
    color: "red",
  },
};
let c = configs[mode];
const history = { birth: [], life: [], place: [] };
let memory = JSON.parse(localStorage.getItem("correction") || "[0,0]");
const num = (n, d = 0) =>
  n.toLocaleString(language, { maximumFractionDigits: d });
const mm = (n) => num(n, 1) + " " + t.mm;
const icon = (i) =>
  createElement(i, { width: 17, height: 17, "stroke-width": 1.8 }).outerHTML;
const btn = (id, label, i, only = false) => {
  const b = el(id);
  b.title = t[label];
  b.setAttribute("aria-label", t[label]);
  b.innerHTML = icon(i) + (only ? "" : "<span>" + t[label] + "</span>");
};
function pick(key, options, current) {
  return options
    .map(
      (v) =>
        '<button data-key="' +
        key +
        '" data-v="' +
        v +
        '" aria-pressed="' +
        (current === v) +
        '">' +
        (typeof v === "number" ? mm(2 * v) : t[v]) +
        "</button>",
    )
    .join("");
}
function slider(k, min, max, factor = 1) {
  const v = Math.round(c[k] * factor);
  return (
    '<label for="' +
    k +
    '">' +
    t[k] +
    '<output id="' +
    k +
    'Out"></output></label><input id="' +
    k +
    '" type="range" min="' +
    min +
    '" max="' +
    max +
    '" value="' +
    v +
    '" data-factor="' +
    factor +
    '">'
  );
}
function controls() {
  const birth = mode !== "life",
    placing = mode === "place";
  el("object").innerHTML =
    (birth
      ? '<div class="choices">' +
        pick("color", ["red", "blue"], c.color) +
        "</div>"
      : "") +
    "<label>" +
    t.size +
    '</label><div class="choices">' +
    pick("size", [15, 18, 22], c.size) +
    "</div>";
  el("visionPanel").innerHTML = birth
    ? '<label for="sensor">' +
      t.sensor +
      '</label><select id="sensor">' +
      ["normalized", "raw", "ideal"]
        .map((s) => '<option value="' + s + '">' + t[s] + "</option>")
        .join("") +
      "</select>"
    : "";
  if (birth) {
    el("sensor").value = c.sensor;
    el("sensor").onchange = (e) => {
      c.sensor = e.target.value;
      reset();
    };
  }
  el("params").innerHTML =
    slider("p", -80, 80, 100) +
    slider("r", 190, 235, 1000) +
    (placing
      ? slider("gp", -80, 80, 100) + slider("gr", 190, 235, 1000)
      : slider("dx", -30, 30) + slider("dy", -30, 30));
  el("options").innerHTML = birth
    ? '<label for="cut">' +
      t.cut +
      '</label><select id="cut">' +
      (placing
        ? ["clocked", "graspOnly", "noRedirect", "noOpen"]
        : [
            "touch",
            "near",
            "vision",
            "redGate",
            "aligned",
            "depthLoop",
            "jawLoop",
            "none",
            "manual",
          ]
      )
        .map((k) => '<option value="' + k + '">' + t[k] + "</option>")
        .join("") +
      "</select>"
    : slider("eta", 0, 100, 100) +
      '<p id="memory"></p><button id="forget">' +
      t.forget +
      "</button>";
  if (birth) el("cut").value = c.cut;
  else {
    el("forget").onclick = () => {
      if (confirm(t.erase)) {
        reset();
        remember([0, 0]);
      }
    };
    displayMemory();
  }
  el("explain").textContent =
    t[placing ? c.cut + "Info" : birth ? "explain" : "lifeInfo"];
  document.querySelectorAll("aside input").forEach((input) => {
    input.oninput = () => {
      c[input.id] = input.value / input.dataset.factor;
      reset();
    };
  });
  updateSliders();
}
function updateSliders() {
  document.querySelectorAll("aside input").forEach((input) => {
    let k = input.id;
    input.value = Math.round(c[k] * input.dataset.factor);
    el(k + "Out").textContent =
      k === "p" || k === "gp"
        ? num((c[k] * 180) / Math.PI) + t.deg
        : k === "eta"
          ? num(c.eta, 2)
          : mm(input.value * 1);
    input.style.setProperty(
      "--pos",
      ((input.value - input.min) / (input.max - input.min)) * 100 + "%",
    );
  });
}
function displayMemory() {
  if (el("memory"))
    el("memory").textContent = t.memory + "   " + memory.map(mm).join(" / ");
}
function remember(w) {
  memory = w;
  displayMemory();
  try {
    localStorage.setItem("correction", JSON.stringify(w));
  } catch {
    el("memory").textContent = t.local;
  }
}
function labels() {
  document.documentElement.lang = language;
  document.title = t.brand + " · " + t.title;
  for (const k of ["brand", "subtitle", "lang", "robot", "tip", "clear"])
    el(k).textContent = t[k];
  $("h1").textContent = mode === "place" ? t.pickPlace : t.title;
  el("circuit").classList.toggle("placing", mode === "place");
  el("tip").textContent = mode === "place" ? t.placeTip : t.tip;
  el("modes").innerHTML = pick("mode", ["birth", "place", "life"], mode);
  for (const [k, i] of [
    ["arena", SlidersHorizontal],
    ["versus", GitCompareArrows],
    ["records", Activity],
    ["wiring", Waypoints],
  ])
    el(k).innerHTML = icon(i) + t[k];
  el("arena").innerHTML += '<button id="random"></button>';
  btn("random", "random", Shuffle, true);
  el("random").onclick = () =>
    move(0.19 + Math.random() * 0.045, Math.random() * 1.6 - 0.8, true);
  for (const [id, i] of [
    ["ghost", Ghost],
    ["camera", Camera],
    ["expand", Maximize],
    ["exit", X],
    ["reset", RotateCcw],
    ["save", Download],
    ["info", BookOpen],
  ])
    btn(id, id, i, !["ghost", "save", "info"].includes(id));
  el("time").setAttribute("aria-label", t.time);
  el("speed").title = t.speed;
  el("guide").innerHTML =
    "<h2>" +
    t.guide +
    "</h2>" +
    [1, 2, 3, 4, 5].map((i) => "<p>" + t["guide" + i] + "</p>").join("");
  controls();
  results();
  paint();
}
function results() {
  const rows = history[mode];
  el("save").disabled = el("clear").disabled = !rows.length;
  const outcome = (r, v, engaged) => {
    if (r.detected === false) return t.unseen;
    if (r.color === "blue" && !engaged) return t.reject;
    return t[v ? (mode === "place" ? "placed" : "success") : "failure"];
  };
  el("data").innerHTML = rows.length
    ? "<table><thead><tr>" +
      (mode === "place" ? t.placeCols : t.cols)
        .map((v) => "<th>" + v + "</th>")
        .join("") +
      "</tr></thead><tbody>" +
      rows
        .slice(-20)
        .reverse()
        .map(
          (r) =>
            "<tr><td>" +
            num(r.id) +
            "</td><td>" +
            t[r.color] +
            " · " +
            mm(2 * r.size) +
            " · " +
            t[r.sensor] +
            '</td><td class="a">' +
            outcome(r, r.active, r.engaged) +
            '</td><td class="b">' +
            outcome(r, r.fixed, r.fixedEngaged) +
            "</td><td>" +
            mm(mode === "place" ? r.distance : r.lift) +
            "</td><td>" +
            (mode === "place"
              ? mm(r.fixedDistance)
              : !r.engaged
                ? "∅"
                : mm(r.error)) +
            "</td><td>" +
            t[mode !== "life" ? r.cut : "fixed"] +
            "</td></tr>",
        )
        .join("") +
      "</tbody></table>"
    : "<p>" + t.empty + "</p>";
}
function tooClose() {
  if (mode !== "place") return false;
  const a = c.r - 0.0388353,
    b = c.gr - 0.0388353;
  return (
    Math.hypot(
      a * Math.cos(c.p) - b * Math.cos(c.gp),
      a * Math.sin(c.p) - b * Math.sin(c.gp),
    ) < 0.08
  );
}
function lastFrame() {
  return clip ? clip.active.frames.length - 1 : 0;
}
function paint() {
  const n = Math.floor(frame);
  const f = clip?.active.frames[n],
    g = clip?.fixed.frames[n];
  view?.show(f, g, c, ghost);
  if (clip && !el("snapshot").hidden)
    $("#snapshot p").textContent =
      t[clip.detected ? "seen" : "unseen"] + " · " + t[c.sensor];
  el("ghost").setAttribute("aria-pressed", String(ghost));
  el("state").textContent = t[state];
  el("phase").textContent = clip
    ? t[clip.active.phases.find((p) => p[1] >= n)[0]]
    : mode !== "life"
      ? t.zero
      : t.life;
  el("height").textContent =
    t.height + " " + mm(f ? Math.max(0, 1000 * f[51] - c.size) : 0);
  el("tip").hidden = !!clip;
  el("time").max = lastFrame() || 120;
  el("time").disabled = !clip;
  el("time").value = n;
  el("stamp").textContent = num(n * 0.03, 2) + " " + t.sec;
  el("speed").textContent = num(speed, 2) + "×";
  el("tag").textContent =
    t[
      mode === "place"
        ? "combinedTag"
        : mode === "birth"
          ? "tag"
          : c.eta
            ? "plastic"
            : "frozen"
    ];
  const key =
    {
      live: "pause",
      paused: "resume",
      end: mode === "life" ? "next" : "replay",
    }[state] || "start";
  btn(
    "start",
    key,
    state === "live" ? Pause : key === "replay" ? RotateCcw : Play,
  );
  el("start").disabled = !view || state === "busy" || tooClose();
  if (mode === "place") {
    el("explain").textContent = tooClose() ? t.tooClose : t[c.cut + "Info"];
    el("explain").classList.toggle("a", tooClose());
    if (clip && n === lastFrame())
      el("state").textContent =
        t[
          clip.active.success
            ? "placed"
            : !clip.detected
              ? "unseen"
              : c.color === "blue"
                ? "reject"
                : "failure"
        ];
  } else el("explain").classList.remove("a");

  const signal = (trace, i) =>
    i < 5 ? trace?.signals[n - 1]?.[i] : trace?.gates[n - 1]?.[i - 5];
  el("circuit").innerHTML = (
    mode === "place" ? [...t.signal, ...t.placeSignal] : t.signal
  )
    .map((s, i) => {
      const on = signal(clip?.active, i),
        other = signal(clip?.fixed, i);
      return (
        (i ? icon(ArrowRight) : "") +
        '<div class="' +
        (on ? "on" : "") +
        '"><i></i>' +
        s +
        (ghost ? '<b class="' + (other ? "yes" : "") + '"></b>' : "") +
        "</div>"
      );
    })
    .join("");
}
function reset() {
  version++;
  cancelAnimationFrame(raf);
  state = "waiting";
  frame = 0;
  clip = null;
  el("snapshot").hidden = true;
  paint();
  updateSliders();
}
function move(r, p, randomized = false) {
  c.r = Math.max(0.19, Math.min(0.235, Math.round(r * 1000) / 1000));
  c.p = Math.max(-0.8, Math.min(0.8, Math.round(p * 100) / 100));
  if (tooClose() && randomized) c.gp = c.p >= 0 ? -0.75 : 0.75;
  reset();
}
function play() {
  state = "live";
  let last = performance.now();
  function tick(now) {
    const prev = Math.floor(frame);
    frame = Math.min(
      lastFrame(),
      frame + (Math.min(100, now - last) * speed) / 30,
    );
    last = now;
    if (frame >= lastFrame()) state = "end";
    else raf = requestAnimationFrame(tick);
    if (Math.floor(frame) !== prev) paint();
  }
  paint();
  raf = requestAnimationFrame(tick);
}
el("start").onclick = async () => {
  if (state === "live") {
    cancelAnimationFrame(raf);
    state = "paused";
    paint();
    return;
  }
  if (clip && (state === "paused" || mode !== "life")) {
    if (frame >= lastFrame()) frame = 0;
    play();
    return;
  }
  reset();
  const token = version;
  const query = { ...c, mode, weights: mode !== "life" ? [0, 0] : memory };
  state = "busy";
  paint();
  try {
    const res = await fetch("/trial", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(query),
    });
    const data = await res.json();
    if (token !== version) return;
    clip = data;
    if (data.preview) {
      const pixels = Uint8ClampedArray.from(atob(data.preview), (x) =>
        x.charCodeAt(0),
      );
      $("#snapshot canvas")
        .getContext("2d")
        .putImageData(new ImageData(pixels, 320, 320), 0, 0);
      el("snapshot").hidden = false;
      delete clip.preview;
    }
    const a = data.active,
      b = data.fixed,
      rows = history[mode];
    if (mode === "life") remember(a.next);
    rows.push({
      ...query,
      weights: query.weights.join("/"),
      id: rows.length + 1,
      active: a.success,
      detected: data.detected ?? true,
      engaged: a.engaged,
      fixedEngaged: b.engaged,
      fixed: b.success,
      lift: Math.max(0, a.frames.at(-1)[51] * 1000 - c.size),
      error: a.error,
      fixedError: b.error,
      distance: a.distance,
      fixedDistance: b.distance,
      peak: a.peak,
      next: a.next.join("/"),
    });
    results();
    play();
  } catch {
    if (token === version) {
      reset();
      el("state").textContent = t.bad;
    }
  }
};
el("time").oninput = (e) => {
  cancelAnimationFrame(raf);
  frame = +e.target.value;
  state = "paused";
  paint();
};
el("speed").onclick = () => {
  speed = { 1: 2, 2: 4, 4: 0.25, 0.25: 0.5, 0.5: 1 }[speed];
  paint();
};
el("reset").onclick = reset;
el("camera").onclick = () => view?.reset();
el("expand").onclick = () => el("world").classList.toggle("expanded");
document.onkeydown = (e) => {
  if (e.key === "Escape") el("world").classList.remove("expanded");
};
el("ghost").onclick = () => {
  ghost = !ghost;
  paint();
};
el("info").onclick = () => $("dialog").showModal();
el("lang").onclick = () => {
  language = language === "fr" ? "en" : "fr";
  localStorage.lang = language;
  t = language === "en" ? en : fr;
  labels();
};
document.addEventListener("click", (e) => {
  const { key, v } = e.target.dataset;
  if (!key) return;
  if (key === "mode") {
    mode = v;
    c = configs[mode];
  } else c[key] = key === "size" ? +v : v;
  reset();
  labels();
});
el("options").onchange = (e) => {
  if (e.target.id === "cut") {
    c.cut = e.target.value;
    reset();
  }
};
el("clear").onclick = () => {
  if (confirm(t.remove)) {
    history[mode] = [];
    results();
    reset();
  }
};
el("save").onclick = () => {
  const rows = history[mode],
    csv = [Object.keys(rows[0]), ...rows.map(Object.values)]
      .map((row) => row.join(","))
      .join("\n");
  const link = document.createElement("a");
  link.download = mode + ".csv";
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
labels();
makeView(el("scene"), move)
  .then((v) => {
    view = v;
    paint();
  })
  .catch((e) => {
    console.error(e);
    el("state").textContent = t.bad;
  });
