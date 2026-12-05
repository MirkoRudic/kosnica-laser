// Košnica Laser - the whole UI. The job (sheet, layers, objects) lives here and in localStorage (UI16);
// the server turns it into an .rd file and reads that file back for the Panel view.
"use strict";
const $ = (s) => document.querySelector(s);
const NS = "http://www.w3.org/2000/svg";
const STORE = "kosnica-laser.ws";

// ---------- formatting (T2, T3) ----------
function formatNumber(v, dec = 1) {
  if (v === null || v === undefined || v === "" || isNaN(v)) return "—";
  let s = Number(v).toFixed(dec);
  if (s.includes(".")) s = s.replace(/\.?0+$/, "");
  const [i, d] = s.split(".");
  return i.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (d ? "," + d : "");
}
// the one reader for what formatNumber writes (T3): "1.300" = 1300, "1.400,5" = 1400,5; a dot that is not a
// thousands group is a decimal point ("0.08", "1.5") - QA 05.12 K3: "1.300" was read as 1,3
function parseNum(s) {
  let t = String(s).trim().replace(/\s/g, "");
  if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
  else if (/^-?[1-9]\d{0,2}(\.\d{3})+$/.test(t)) t = t.replace(/\./g, "");
  const v = parseFloat(t);
  return isNaN(v) ? null : v;
}
const icon = (n) => `<svg class="icon"><use href="#i-${n}"/></svg>`;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(url, opt = {}) {
  const o = { method: opt.body !== undefined || opt.form ? "POST" : "GET", headers: {} };
  if (opt.form) o.body = opt.form;
  else if (opt.body !== undefined) { o.body = JSON.stringify(opt.body); o.headers["Content-Type"] = "application/json"; }
  const r = await fetch(url, o);
  if (opt.raw) { if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Greška"); return r; }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "Nešto nije uspelo.");
  return d;
}
async function safe(fn) { try { return await fn(); } catch (e) { await vd.message(e.message || String(e)); return null; } }

// ---------- state ----------
const LAYER_DEFS = [
  { id: "slika", name: "Slika", mode: "image", color: "#1b1c1e" },
  { id: "grav", name: "Gravura", mode: "fill", color: "#e07b24" },
  { id: "linija", name: "Linija", mode: "line", color: "#3d7bd9" },
  { id: "sec", name: "Sečenje", mode: "cut", color: "#e5484d" },
];
let MATERIALS = [];
let S = null;            // {sheet, material, mirror, layers, objects, fname}
let sel = null;          // id of the selected object
let undo = [], redo = [];
let mode = "dizajn";
let exported = null;     // JSON of the job at the last export (dirty = differs)
let clipboard = null;
const previews = {};     // image object id -> object URL of the processed preview

function fresh(mat) {
  const m = mat || MATERIALS[0];
  return { sheet: { w: 297, h: 210 }, material: m.id, mirror: !!m.mirror, fname: "POSAO1", objects: [],
    layers: LAYER_DEFS.map((d) => ({ ...d, output: true, ...pick(m.layers[d.mode]) })) };
}
// power 0-100 %, speed and line interval above 0 (the server refuses the rest too: QA 05.12 L1)
const valueOk = (key, v) => typeof v === "number" && isFinite(v) && (key === "power" ? v >= 0 && v <= 100 : v > 0);
const pick = (v) => { const g = (k) => (valueOk(k, v[k]) ? v[k] : null); return { speed: g("speed"), power: g("power"), interval: g("interval") }; };
const uid = () => Math.random().toString(36).slice(2, 10);
const layerOf = (o) => S.layers.find((l) => l.id === o.layer) || S.layers[0];
const cur = () => S.objects.find((o) => o.id === sel) || null;
const snap = () => JSON.stringify(S);

function commit() {                          // call before a change: one step for Poništi
  undo.push(snap()); if (undo.length > 200) undo.shift(); redo = [];
}
function changed() { save(); render(); if (mode === "panel") showPanel(); }   // QA 05.12 K2: the Panel always shows the current job
function save() {
  try { localStorage.setItem(STORE, JSON.stringify({ S, exported })); } catch (e) { /* storage full or blocked: work stays in memory */ }
  api("/api/dirty", { body: { dirty: dirty() } }).catch(() => {});
}
const jobJson = () => JSON.stringify({ sheet: S.sheet, mirror: S.mirror, layers: S.layers, objects: S.objects });
const dirty = () => S.objects.length > 0 && exported !== jobJson();
// the file name is not a drawing step: Poništi keeps the name typed on the Panel (QA 05.12 K2)
function doUndo() { if (!undo.length) return; redo.push(snap()); const fn = S.fname; S = JSON.parse(undo.pop()); S.fname = fn; if (!cur()) sel = null; changed(); }
function doRedo() { if (!redo.length) return; undo.push(snap()); const fn = S.fname; S = JSON.parse(redo.pop()); S.fname = fn; if (!cur()) sel = null; changed(); }

// ---------- adding ----------
function place(o) {                           // new object in the middle of the sheet, fitting inside
  const k = Math.min(1, (S.sheet.w - 20) / o.w, (S.sheet.h - 20) / o.h);
  o.w = +(o.w * k).toFixed(2); o.h = +(o.h * k).toFixed(2);
  o.x = +((S.sheet.w - o.w) / 2).toFixed(2); o.y = +((S.sheet.h - o.h) / 2).toFixed(2);
  return o;
}
function addObject(o) { commit(); o.id = uid(); S.objects.push(o); sel = o.id; changed(); }

async function importFile(file) {
  const fd = new FormData(); fd.append("file", file);
  const r = await safe(() => api("/api/import", { form: fd }));
  if (!r) return;
  if (r.kind === "image") {
    addObject(place({ kind: "image", name: r.name, src: r.src, w: r.w, h: r.h, layer: "slika", keep: true,
      img: { mode: "dither", threshold: 128, brightness: 0, contrast: 0, invert: false } }));
  } else {
    commit();
    const box = r.groups.reduce((b, g) => ({ x0: Math.min(b.x0, g.x), y0: Math.min(b.y0, g.y), x1: Math.max(b.x1, g.x + g.ow), y1: Math.max(b.y1, g.y + g.oh) }),
      { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 });
    const k = Math.min(1, (S.sheet.w - 20) / (box.x1 - box.x0), (S.sheet.h - 20) / (box.y1 - box.y0));
    const ox = (S.sheet.w - (box.x1 - box.x0) * k) / 2, oy = (S.sheet.h - (box.y1 - box.y0) * k) / 2;
    for (const g of r.groups) {
      const red = isRed(g.color);
      const o = { id: uid(), kind: "vector", name: `${r.name} · ${g.fill ? "popuna" : "linija"}`, paths: g.paths, ow: g.ow, oh: g.oh, keep: true,
        x: +(ox + (g.x - box.x0) * k).toFixed(2), y: +(oy + (g.y - box.y0) * k).toFixed(2), w: +(g.ow * k).toFixed(2), h: +(g.oh * k).toFixed(2),
        layer: g.fill ? "grav" : red ? "sec" : "linija" };
      S.objects.push(o); sel = o.id;
    }
    changed();
  }
}
function isRed(hex) { const n = parseInt(hex.slice(1), 16); const r = n >> 16, g = (n >> 8) & 255, b = n & 255; return r > 150 && g < 100 && b < 100; }

function addText() {
  const o = { kind: "text", name: "Tekst", text: "Ožiljak", h: 20, layer: "grav", keep: true };
  o.w = textAspect(o.text) * o.h;
  addObject(place(o));
}
function addShape(shape) {
  addObject(place({ kind: "shape", shape, name: shape === "circle" ? "Krug" : "Pravougaonik", w: shape === "circle" ? 60 : 80, h: 60, r: 0, layer: "sec", keep: shape === "circle" }));
}

// text: the server fits the ink box of the text to the object box; here the same with canvas measureText
let FONT_OK = false;
const mctx = document.createElement("canvas").getContext("2d");
function inkBox(text) {
  mctx.font = "600 100px KLFont, Inter, sans-serif";
  const m = mctx.measureText(text || " ");
  const l = -m.actualBoundingBoxLeft, r = m.actualBoundingBoxRight, t = -m.actualBoundingBoxAscent, b = m.actualBoundingBoxDescent;
  return { l, t, w: Math.max(1, r - l), h: Math.max(1, b - t) };
}
const textAspect = (t) => { const b = inkBox(t); return b.w / b.h; };

// ---------- sheet drawing ----------
const sheet = $("#sheet");
function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function shapePath(o) {
  if (o.shape === "circle") {
    const rx = o.w / 2, ry = o.h / 2;
    return `M${o.x + o.w} ${o.y + ry}a${rx} ${ry} 0 1 0 ${-o.w} 0a${rx} ${ry} 0 1 0 ${o.w} 0z`;
  }
  const r = Math.max(0, Math.min(o.r || 0, o.w / 2, o.h / 2));
  return `M${o.x + r} ${o.y}h${o.w - 2 * r}a${r} ${r} 0 0 1 ${r} ${r}v${o.h - 2 * r}a${r} ${r} 0 0 1 ${-r} ${r}h${-(o.w - 2 * r)}a${r} ${r} 0 0 1 ${-r} ${-r}v${-(o.h - 2 * r)}a${r} ${r} 0 0 1 ${r} ${-r}z`;
}
function vectorPath(o) {
  const sx = o.w / o.ow, sy = o.h / o.oh;
  return o.paths.map((p) => "M" + p.pts.map(([x, y]) => `${(o.x + x * sx).toFixed(2)} ${(o.y + y * sy).toFixed(2)}`).join("L") + (p.closed ? "z" : "")).join("");
}
function drawSheet() {
  const W = S.sheet.w, H = S.sheet.h, pad = Math.max(W, H) * 0.04;
  sheet.setAttribute("viewBox", `${-pad} ${-pad} ${W + 2 * pad} ${H + 2 * pad}`);
  sheet.innerHTML = "";
  el("rect", { x: 0, y: 0, width: W, height: H, fill: "#d8b98c", class: "bg" }, sheet);
  const sw = Math.max(W, H) / 900;
  for (const o of S.objects) {
    const L = layerOf(o);
    const g = el("g", { "data-id": o.id, class: "obj-hit", opacity: L.output ? 1 : 0.35 }, sheet);
    if (o.kind === "image") {
      const im = el("image", { x: o.x, y: o.y, width: o.w, height: o.h, preserveAspectRatio: "none", style: "mix-blend-mode:multiply" }, g);
      if (previews[o.id]) im.setAttribute("href", previews[o.id].url);
      el("rect", { x: o.x, y: o.y, width: o.w, height: o.h, fill: "transparent" }, g);
    } else if (o.kind === "text") {
      const b = inkBox(o.text);
      const t = el("text", { "font-family": "KLFont, Inter, sans-serif", "font-weight": 600, "font-size": 100, fill: L.mode === "fill" || L.mode === "image" ? L.color : "none",
        stroke: L.mode === "fill" || L.mode === "image" ? "none" : L.color, "stroke-width": sw * 100 / (o.h || 1),
        transform: `translate(${o.x} ${o.y}) scale(${o.w / b.w} ${o.h / b.h}) translate(${-b.l} ${-b.t})` }, g);
      t.textContent = o.text;
      el("rect", { x: o.x, y: o.y, width: o.w, height: o.h, fill: "transparent" }, g);
    } else {
      const d = o.kind === "shape" ? shapePath(o) : vectorPath(o);
      const fill = L.mode === "fill" || L.mode === "image";
      el("path", { d, "fill-rule": "evenodd", fill: fill ? L.color : "none", stroke: fill ? "none" : L.color, "stroke-width": sw * 1.6 }, g);
      el("path", { d, fill: "none", stroke: "transparent", "stroke-width": sw * 14 }, g);
      if (!fill) el("rect", { x: o.x, y: o.y, width: o.w, height: o.h, fill: "transparent", "pointer-events": o.kind === "shape" && o.shape !== "circle" ? "none" : "all" }, g);
    }
  }
  const o = cur();
  if (o) {
    el("rect", { x: o.x - sw * 3, y: o.y - sw * 3, width: o.w + sw * 6, height: o.h + sw * 6, fill: "none", stroke: "#d9a441", "stroke-width": sw * 1.5,
      "stroke-dasharray": `${sw * 6} ${sw * 4}`, "pointer-events": "none" }, sheet);
    el("rect", { x: o.x + o.w - sw * 5, y: o.y + o.h - sw * 5, width: sw * 10, height: sw * 10, fill: "#d9a441", class: "handle", "data-id": o.id }, sheet);
  }
}

// image previews: processed on the server (dither/threshold), fetched when settings change
const pending = {};
function refreshPreview(o) {
  const key = JSON.stringify([o.src, o.img, Math.round(o.w), Math.round(o.h)]);
  if (previews[o.id] && previews[o.id].key === key) return;
  clearTimeout(pending[o.id]);
  pending[o.id] = setTimeout(async () => {
    try {
      const r = await api(`/api/image/${o.src}/preview`, { body: { w: o.w, h: o.h, img: o.img }, raw: true });
      const url = URL.createObjectURL(await r.blob());
      if (previews[o.id]) URL.revokeObjectURL(previews[o.id].url);
      previews[o.id] = { key, url };
      drawSheet();
    } catch (e) { /* image file missing: shown by the check in the footer */ previews[o.id] = { key, url: "" }; }
  }, 150);
}

// ---------- pointer: select, move, resize ----------
function toMM(ev) {
  const p = sheet.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY;
  const q = p.matrixTransform(sheet.getScreenCTM().inverse());
  return { x: q.x, y: q.y };
}
let drag = null;
sheet.addEventListener("pointerdown", (ev) => {
  const h = ev.target.closest(".handle");
  const g = ev.target.closest("[data-id]");
  if (!g) { sel = null; render(); return; }
  const id = g.getAttribute("data-id");
  sel = id;
  const o = cur(), m = toMM(ev);
  drag = { kind: h ? "size" : "move", m, o0: { ...o }, before: snap(), moved: false };
  sheet.setPointerCapture(ev.pointerId);
  render();
});
sheet.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const o = cur(), m = toMM(ev), dx = m.x - drag.m.x, dy = m.y - drag.m.y;
  if (!drag.moved && Math.hypot(dx, dy) < 0.5) return;
  drag.moved = true;
  if (drag.kind === "move") { o.x = +(drag.o0.x + dx).toFixed(2); o.y = +(drag.o0.y + dy).toFixed(2); }
  else {
    let w = Math.max(1, drag.o0.w + dx), h = Math.max(1, drag.o0.h + dy);
    if (o.keep && !ev.shiftKey) { const k = Math.max(w / drag.o0.w, h / drag.o0.h); w = drag.o0.w * k; h = drag.o0.h * k; }
    o.w = +w.toFixed(2); o.h = +h.toFixed(2);
  }
  drawSheet();
});
sheet.addEventListener("pointerup", () => {
  if (drag && drag.moved) { undo.push(drag.before); redo = []; changed(); }
  drag = null;
});

// ---------- right panel ----------
function row(label, control, forId) {
  const r = document.createElement("div"); r.className = "row";
  r.innerHTML = forId ? `<label for="${forId}">${label}</label>` : `<span>${label}</span>`;
  r.appendChild(control); return r;
}
function numInput(val, dec, onSet, label) {
  const i = document.createElement("input"); i.className = "num"; i.inputMode = "decimal"; i.value = formatNumber(val, dec);
  if (label) i.setAttribute("aria-label", label);
  i.onchange = () => { const v = parseNum(i.value); if (v === null) { i.value = formatNumber(val, dec); return; } commit(); onSet(v); changed(); };
  return i;
}
function segCtl(opts, value, onSet) {
  const s = document.createElement("div"); s.className = "seg full";
  for (const [label, v] of opts) {
    const b = document.createElement("button"); b.textContent = label; if (v === value) b.className = "on";
    b.onclick = () => { if (v === value) return; commit(); onSet(v); changed(); };
    s.appendChild(b);
  }
  return s;
}
function renderProps() {
  const box = $("#props"); box.innerHTML = "";
  const o = cur();
  if (!o) { box.innerHTML = `<h4>Izbor</h4><div class="muted small">Ništa nije izabrano.</div>`; return; }
  const h = document.createElement("h4"); h.textContent = o.name; box.appendChild(h);
  const chips = document.createElement("div"); chips.className = "chips";
  for (const L of S.layers) {
    if ((o.kind === "image") !== (L.mode === "image")) continue;
    const c = document.createElement("button"); c.className = "chip" + (o.layer === L.id ? " on" : ""); c.style.background = L.color; c.setAttribute("aria-label", L.name);
    c.onclick = () => { if (o.layer === L.id) return; commit(); o.layer = L.id; changed(); };
    chips.appendChild(c);
  }
  if (o.kind !== "image") box.appendChild(row("Sloj", chips));
  const pos = document.createElement("span"); pos.className = "pair";
  pos.append(numInput(o.x, 1, (v) => (o.x = v), "X"), numInput(o.y, 1, (v) => (o.y = v), "Y"));
  box.appendChild(row("X, Y", pos));
  const size = document.createElement("span"); size.className = "pair";
  size.append(numInput(o.w, 1, (v) => { if (o.keep) o.h = +(o.h * v / o.w).toFixed(2); o.w = v; }, "Širina"),
    numInput(o.h, 1, (v) => { if (o.keep) o.w = +(o.w * v / o.h).toFixed(2); o.h = v; }, "Visina"));
  box.appendChild(row("Širina × visina", size));
  if (o.kind === "text") {
    const t = document.createElement("input"); t.className = "txt"; t.value = o.text; t.setAttribute("aria-label", "Tekst");
    t.onchange = () => { if (!t.value.trim()) { t.value = o.text; return; } commit(); o.text = t.value; o.w = +(textAspect(o.text) * o.h).toFixed(2); changed(); };
    const r = document.createElement("div"); r.className = "col"; r.append(t); box.appendChild(r);
  }
  if (o.kind === "shape" && o.shape !== "circle") box.appendChild(row("Zaobljenje", numInput(o.r || 0, 1, (v) => (o.r = Math.max(0, v)), "Zaobljenje")));
  if (o.kind === "image") {
    box.appendChild(segCtl([["Prag", "threshold"], ["Dithering", "dither"]], o.img.mode, (v) => (o.img.mode = v)));
    const rng = (key, min, max, label) => {
      const i = document.createElement("input"); i.type = "range"; i.min = min; i.max = max; i.value = o.img[key]; i.id = "r-" + key;
      i.onpointerdown = () => commit(); i.onkeydown = () => commit();
      i.oninput = () => { o.img[key] = +i.value; save(); refreshPreview(o); };
      return row(label, i, i.id);
    };
    if (o.img.mode === "threshold") box.appendChild(rng("threshold", 1, 254, "Prag"));
    box.appendChild(rng("brightness", -100, 100, "Svetlina"));
    box.appendChild(rng("contrast", -100, 100, "Kontrast"));
    const inv = document.createElement("input"); inv.type = "checkbox"; inv.id = "inv"; inv.checked = !!o.img.invert;
    inv.onchange = () => { commit(); o.img.invert = inv.checked; changed(); };
    box.appendChild(row("Invertuj", inv, "inv"));
  }
  const acts = document.createElement("div"); acts.className = "pair"; acts.style.marginTop = "8px";
  const b1 = document.createElement("button"); b1.className = "btn"; b1.innerHTML = icon("copy") + "Dupliraj"; b1.style.flex = "1"; b1.onclick = duplicate;
  const b2 = document.createElement("button"); b2.className = "btn"; b2.innerHTML = icon("trash") + "Obriši"; b2.style.flex = "1"; b2.onclick = removeSel;
  acts.append(b1, b2); box.appendChild(acts);
}
function renderLayers() {
  const box = $("#layerList"); box.innerHTML = "";
  const used = new Set(S.objects.map((o) => o.layer));
  for (const L of S.layers) {
    const d = document.createElement("div"); d.className = "layer" + (L.output ? "" : " off");
    d.innerHTML = `<span class="lname"><span class="sw" style="background:${L.color}"></span>${L.name}</span>`;
    const eye = document.createElement("button"); eye.className = "btn ib"; eye.style.width = eye.style.height = "32px";
    eye.setAttribute("aria-label", L.output ? "Sloj ide u fajl" : "Sloj ne ide u fajl"); eye.innerHTML = icon(L.output ? "eye" : "eye-off");
    eye.onclick = () => { commit(); L.output = !L.output; changed(); };
    d.appendChild(eye);
    const vals = document.createElement("div"); vals.className = "vals";
    const f = (key, label, dec) => {
      const lab = document.createElement("label"); lab.textContent = label;
      const i = document.createElement("input"); i.inputMode = "decimal"; i.value = L[key] === null ? "" : formatNumber(L[key], dec);
      if (!valueOk(key, L[key]) && used.has(L.id) && L.output) i.className = "miss";
      i.setAttribute("aria-label", `${L.name}: ${label}`);
      i.onchange = async () => {
        const v = parseNum(i.value);
        if (v !== null && !valueOk(key, v)) {            // QA 05.12 L1: 150 % was written to the file as 50 %
          i.value = L[key] === null ? "" : formatNumber(L[key], dec);
          await vd.message(key === "power" ? "Snaga: od 0 do 100 %." : key === "speed" ? "Brzina mora biti veća od 0." : "Razmak linija mora biti veći od 0.");
          return;
        }
        commit(); L[key] = v; changed();
      };
      lab.appendChild(i); vals.appendChild(lab);
    };
    f("speed", "mm/s", 1); f("power", "%", 1);
    if (L.mode === "image" || L.mode === "fill") f("interval", "razmak", 3);
    d.appendChild(vals); box.appendChild(d);
  }
}
function renderObjects() {
  const box = $("#objList"); box.innerHTML = "";
  for (const o of [...S.objects].reverse()) {
    const b = document.createElement("button"); b.className = "obj" + (o.id === sel ? " on" : "");
    const dim = o.shape === "circle" ? "Ø" + formatNumber(o.w, 1) : `${formatNumber(o.w, 1)} × ${formatNumber(o.h, 1)}`;
    b.innerHTML = `<span class="sw" style="background:${layerOf(o).color}"></span><span class="nm">${esc(o.name)}</span><span class="dm">${dim}</span>`;
    b.onclick = () => { sel = o.id; render(); };
    box.appendChild(b);
  }
}
function checks() {
  const out = [];
  const inside = S.objects.every((o) => o.x >= -0.01 && o.y >= -0.01 && o.x + o.w <= S.sheet.w + 0.01 && o.y + o.h <= S.sheet.h + 0.01);
  if (S.objects.length) out.push([inside ? "ok" : "bad", inside ? "check" : "alert", inside ? "Na ploči" : "Izlazi van ploče"]);
  const used = S.layers.filter((L) => L.output && S.objects.some((o) => o.layer === L.id));
  const missing = used.filter((L) => !valueOk("speed", L.speed) || !valueOk("power", L.power) || ((L.mode === "image" || L.mode === "fill") && !valueOk("interval", L.interval)));
  if (used.length) out.push([missing.length ? "bad" : "ok", missing.length ? "alert" : "check", missing.length ? `Bez brzine/snage: ${missing.map((L) => L.name).join(", ")}` : "Brzina i snaga"]);
  if (used.length && used.every((L) => L.mode === "cut" || L.mode === "line")) out.push(["warn", "alert", "Samo sečenje: nije provereno na mašini"]);
  if (used.length > 2) out.push(["warn", "alert", "Više od 2 sloja: nije provereno na mašini"]);
  return { list: out, ok: !out.some((c) => c[0] === "bad") && used.length > 0 };
}
function renderFooter() {
  const c = checks();
  $("#checks").innerHTML = c.list.map(([cls, ic, t]) => `<span class="${cls}">${icon(ic)}${esc(t)}</span>`).join("");
  const m = MATERIALS.find((x) => x.id === S.material);
  $("#footInfo").textContent = `${m ? m.name : ""} · ${formatNumber(S.sheet.w, 1)} × ${formatNumber(S.sheet.h, 1)} mm`;
}
function render() {
  drawSheet(); renderProps(); renderLayers(); renderObjects(); renderFooter();
  for (const o of S.objects) if (o.kind === "image") refreshPreview(o);
  const m = MATERIALS.find((x) => x.id === S.material);
  $("#matName").textContent = m ? m.name : "—";
  $("#sheetW").value = formatNumber(S.sheet.w, 1); $("#sheetH").value = formatNumber(S.sheet.h, 1);
  $("#mirror").checked = !!S.mirror;
  $("#bUndo").disabled = !undo.length; $("#bRedo").disabled = !redo.length;
  $("#bExport").disabled = !S.objects.length;
}

// ---------- edit commands ----------
function removeSel() { const o = cur(); if (!o) return; commit(); S.objects = S.objects.filter((x) => x !== o); sel = null; changed(); }
function duplicate() {
  const o = cur(); if (!o) return; commit();
  const c = JSON.parse(JSON.stringify(o)); c.id = uid(); c.x += 5; c.y += 5; S.objects.push(c); sel = c.id; changed();
}
function nudge(dx, dy) { const o = cur(); if (!o) return; commit(); o.x = +(o.x + dx).toFixed(2); o.y = +(o.y + dy).toFixed(2); changed(); }

$("#sheetW").onchange = (e) => { const v = parseNum(e.target.value); if (!v || v <= 0) return render(); commit(); S.sheet.w = v; changed(); };
$("#sheetH").onchange = (e) => { const v = parseNum(e.target.value); if (!v || v <= 0) return render(); commit(); S.sheet.h = v; changed(); };
$("#mirror").onchange = (e) => { commit(); S.mirror = e.target.checked; changed(); };
$("#bMaterial").onclick = (ev) => {
  const r = ev.currentTarget.getBoundingClientRect();
  appwin.menu({ clientX: r.left, clientY: r.bottom + 4, preventDefault() {} }, MATERIALS.map((m) => [m.id === S.material ? icon("check") : "", m.name, () => {
    if (m.id === S.material) return;
    commit(); S.material = m.id; S.mirror = !!m.mirror;
    for (const L of S.layers) Object.assign(L, pick(m.layers[L.mode]));
    changed();
  }]));
};

// ---------- panel and export ----------
let panelData = null;
let panelJob = null;     // the job the Panel shows: Sačuvaj writes exactly this one (QA 05.12 K2)
let panelSeq = 0;
async function showPanel() {
  const seq = ++panelSeq, job = jobJson();
  const c = checks();
  $("#pName").textContent = (S.fname || "") + ".rd";
  $("#fname").value = S.fname || ""; $("#fnLen").textContent = `${(S.fname || "").length}/8`;
  $("#pSize").textContent = `${formatNumber(S.sheet.w, 1)} × ${formatNumber(S.sheet.h, 1)}`;
  $("#pLayers").innerHTML = ""; $("#pInfo").textContent = "";
  panelData = null; panelJob = null; drawPanel();
  $("#bSave").disabled = true;
  if (!c.ok) return;
  $("#pInfo").textContent = "Pravim fajl…";
  let d;
  try {
    d = await api("/api/panel", { body: { job: JSON.parse(job) } });
  } catch (e) { if (seq === panelSeq) $("#pInfo").textContent = e.message; return; }
  if (seq !== panelSeq) return;                 // a newer change is being drawn
  panelData = d; panelJob = job;
  const box = $("#pLayers");
  box.innerHTML = `<div class="play">${panelData.layers.map((L) => `<span class="muted">${String(L.no).padStart(2, "0")}</span><span class="sw" style="background:${L.color}"></span>
    <span>${esc(L.name)}</span><span class="muted">${formatNumber(L.speed, 1)} · ${formatNumber(L.power, 0)}%</span>`).join("")}</div>`;
  $("#pInfo").textContent = `${formatNumber(panelData.bytes / 1024, 0)} KB`;
  $("#bSave").disabled = false;
  drawPanel();
}
function drawPanel() {
  const cv = $("#panelCanvas"), r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  cv.width = Math.max(1, r.width * dpr); cv.height = Math.max(1, r.height * dpr);
  const ctx = cv.getContext("2d"); ctx.fillStyle = "#000"; ctx.fillRect(0, 0, cv.width, cv.height);
  const W = S.sheet.w, H = S.sheet.h, k = Math.min(cv.width / W, cv.height / H) * 0.96;
  const ox = (cv.width - W * k) / 2, oy = (cv.height - H * k) / 2;
  ctx.strokeStyle = "#333"; ctx.setLineDash([4 * dpr, 4 * dpr]); ctx.strokeRect(ox, oy, W * k, H * k); ctx.setLineDash([]);
  if (!panelData) return;
  // the panel shows the file mirrored left-right compared to the drawing (A4PECAT/A4PECAT2, 3.12.2026)
  const X = (x) => ox + (W - x) * k, Y = (y) => oy + y * k;
  for (const L of panelData.layers) {
    ctx.strokeStyle = L.mode === "scan" ? "#8d8d8d" : L.color; ctx.lineWidth = L.mode === "scan" ? Math.max(1, 0.1 * k) : Math.max(1, dpr);
    ctx.beginPath();
    for (const p of L.paths) { ctx.moveTo(X(p[0]), Y(p[1])); for (let i = 2; i < p.length; i += 2) ctx.lineTo(X(p[i]), Y(p[i + 1])); }
    ctx.stroke();
  }
}
window.addEventListener("resize", () => { if (mode === "panel") drawPanel(); else drawSheet(); });
$("#fname").oninput = (e) => {
  const v = e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, "").slice(0, 8);
  e.target.value = v; S.fname = v; $("#fnLen").textContent = `${v.length}/8`; $("#pName").textContent = v + ".rd"; save();
};
async function exportRd() {
  if (!S.fname) { await vd.message("Ime fajla: do 8 slova i brojeva."); return; }
  const job = panelJob;
  if (!job || job !== jobJson()) { showPanel(); return; }      // the Panel is not the current job yet: draw it first
  $("#bSave").disabled = true;
  try {
    const r = await safe(() => api("/api/export", { body: { job: JSON.parse(job), name: S.fname } }));
    if (r && r.ok) { exported = job; save(); await vd.message(`Sačuvano:\n${r.path}`); }
  } finally { $("#bSave").disabled = false; }
}
$("#bSave").onclick = exportRd;
$("#bExport").onclick = () => setMode("panel");

function setMode(m) {
  mode = m;
  for (const b of document.querySelectorAll("#modes button")) b.classList.toggle("on", b.dataset.mode === m);
  $("#vDizajn").hidden = m !== "dizajn"; $("#vPanel").hidden = m !== "panel";
  if (m === "panel") showPanel(); else render();
}
for (const b of document.querySelectorAll("#modes button")) b.onclick = () => setMode(b.dataset.mode);

// ---------- buttons, keys ----------
const pickFile = (id) => { const i = $(id); i.value = ""; i.click(); };
$("#bOpen").onclick = () => pickFile("#fileAny");
$("#aImage").onclick = () => pickFile("#fileImage");
$("#aFile").onclick = () => pickFile("#fileSvg");
for (const id of ["#fileAny", "#fileImage", "#fileSvg"]) $(id).onchange = (e) => { const f = e.target.files[0]; if (f) importFile(f); };
$("#aText").onclick = addText;
$("#aRect").onclick = () => addShape("rect");
$("#aCircle").onclick = () => addShape("circle");
$("#bUndo").onclick = doUndo; $("#bRedo").onclick = doRedo;
document.addEventListener("dragover", (e) => e.preventDefault());
document.addEventListener("drop", (e) => { e.preventDefault(); for (const f of e.dataTransfer.files) importFile(f); });

document.addEventListener("keydown", (e) => {
  if (document.querySelector(".vd-overlay")) return;
  const typing = e.target.closest("input, textarea");
  const k = e.key.toLowerCase(), c = e.ctrlKey || e.metaKey;
  if (c && k === "z" && !typing) { e.preventDefault(); doUndo(); return; }
  if (c && k === "y" && !typing) { e.preventDefault(); doRedo(); return; }
  if (c && k === "o") { e.preventDefault(); pickFile("#fileAny"); return; }
  if (c && k === "s") { e.preventDefault(); if (mode === "panel" && !$("#bSave").disabled) exportRd(); else if (S.objects.length) setMode("panel"); return; }
  if (typing || mode !== "dizajn") return;
  if (k === "escape") { sel = null; render(); }
  else if (k === "delete" || k === "backspace") { e.preventDefault(); removeSel(); }
  else if (c && k === "d") { e.preventDefault(); duplicate(); }
  else if (c && k === "c") { const o = cur(); if (o) clipboard = JSON.stringify(o); }
  else if (c && k === "x") { const o = cur(); if (o) { clipboard = JSON.stringify(o); removeSel(); } }
  else if (c && k === "v" && clipboard) { const o = JSON.parse(clipboard); o.x += 5; o.y += 5; addObject(o); }
  else if (k.startsWith("arrow")) {
    e.preventDefault(); const s = e.shiftKey ? 10 : 1;
    nudge(k === "arrowleft" ? -s : k === "arrowright" ? s : 0, k === "arrowup" ? -s : k === "arrowdown" ? s : 0);
  }
});

// ---------- settings (UI12) ----------
function modal(title, build, opts = {}) {
  return new Promise((resolve) => {
    const ov = document.createElement("div"); ov.className = "vd-overlay";
    const card = document.createElement("div"); card.className = "vd-card dlg"; card.setAttribute("role", "dialog"); card.setAttribute("aria-modal", "true");
    card.innerHTML = `<h3>${esc(title)}</h3><div class="body"></div><div class="foot"></div>`;
    const close = () => { ov.remove(); document.removeEventListener("keydown", key, true); document.body.classList.remove("vd-lock"); resolve(); };
    const key = (e) => { if (e.key === "Escape") { e.stopPropagation(); close(); } };
    const b = document.createElement("button"); b.className = "btn"; b.textContent = "Zatvori"; b.onclick = close; card.querySelector(".foot").appendChild(b);
    ov.appendChild(card); ov.onmousedown = (e) => { if (e.target === ov) close(); };
    document.addEventListener("keydown", key, true); document.body.classList.add("vd-lock"); document.body.appendChild(ov);
    build(card.querySelector(".body"), close);
    if (opts.onOpen) opts.onOpen(card.querySelector(".body"));
  });
}
const tgl = (on, fn) => { const b = document.createElement("button"); b.className = "tgl" + (on ? " on" : ""); b.setAttribute("aria-label", "Uključeno"); b.onclick = fn; return b; };
const srow = (parent, label, ctl) => { const r = document.createElement("div"); r.className = "set-row"; r.innerHTML = `<span>${label}</span>`; r.appendChild(ctl); parent.appendChild(r); };
const btn = (html, fn, cls = "btn") => { const b = document.createElement("button"); b.className = cls; b.innerHTML = html; b.onclick = fn; return b; };

async function settingsDlg() {
  let s = await safe(() => api("/api/settings")); if (!s) return;
  await modal("Podešavanja", (body) => {
    const draw = () => {
      body.innerHTML = "";
      const sec = (name) => { const x = document.createElement("div"); x.dataset.sn = name; body.appendChild(x); return x; };
      const a = sec("Izgled");
      const seg = document.createElement("div"); seg.className = "seg";
      for (const [l, v] of [["Tamna", "dark"], ["Svetla", "light"]]) {
        const b = document.createElement("button"); b.textContent = l; if (s.theme === v) b.className = "on";
        b.onclick = async () => { document.documentElement.dataset.theme = v; s = await api("/api/settings", { body: { theme: v } }); draw(); };
        seg.appendChild(b);
      }
      srow(a, "Tema", seg);
      const w = sec("Prozor");
      srow(w, "Ostani pored sata kad se zatvori", tgl(s.close_to_tray, async () => { s = await api("/api/settings", { body: { close_to_tray: !s.close_to_tray } }); draw(); }));
      const lg = sec("Dnevnik");
      srow(lg, `Veličina: ${formatNumber(s.log_mb, 1)} MB`, btn(icon("list") + "Prikaži dnevnik", logDlg));
      srow(lg, "", btn("Obriši starije od 30 dana", async () => {
        if (!(await vd.confirm("Obrisati zapise starije od 30 dana?", { ok: "Obriši", danger: true }))) return;
        await api("/api/log/delete", { body: { days: 30 } }); s = await api("/api/settings"); draw();
      }));
      const ab = sec("O programu");
      ab.innerHTML = `<div class="about"><p>Košnica Laser pravi fajlove za CO2 laser sa Ruida kontrolerom (.rd): slike, SVG, tekst i oblici idu u slojeve
        gravure i sečenja. Mali lokalni server (127.0.0.1) radi obradu, ovaj prozor je samo prikaz.</p>
        <p>Napravio Mirko sa Claude-om, Zajednička zanatska radionica Ožiljak.</p>
        <p class="small">Python, FastAPI, Pillow, NumPy, svgelements, font Inter (SIL OFL), ikonice Tabler (MIT).</p></div>`;
      const vv_ = sec("Verzija"); vv.section(vv_, s.version);
      const un = sec("Deinstaliraj");
      srow(un, s.installed ? "Ukloni Košnicu Laser sa računara" : "Ukloni prečice i upise u Windows", btn("Deinstaliraj", async () => {
        if (!(await vd.confirm(s.installed ? "Košnica Laser će biti uklonjena sa računara. Tvoji .rd fajlovi ostaju." : "Prečice i upisi u Windows biće uklonjeni; folder app ostaje.", { ok: "Deinstaliraj", danger: true }))) return;
        await safe(() => api("/api/uninstall", { body: {} }));   // an error is shown, not lost (QA 05.12 L12)
      }, "btn danger"));
    };
    draw(); vsn.layout(body);
  });
}
async function logDlg() {
  await modal("Dnevnik", (body) => {
    const top = document.createElement("div"); top.className = "set-row";
    const q = document.createElement("input"); q.placeholder = "Traži"; q.setAttribute("aria-label", "Traži u dnevniku"); q.style.flex = "1";
    const only = document.createElement("input"); only.type = "checkbox"; only.id = "onlyProb";
    const lab = document.createElement("label"); lab.htmlFor = "onlyProb"; lab.textContent = "Samo problemi"; lab.style.display = "flex"; lab.style.gap = "8px"; lab.style.alignItems = "center"; lab.prepend(only);
    top.append(q, lab);
    const box = document.createElement("div"); box.className = "log-box";
    body.append(top, box);
    const load = async () => { const r = await api(`/api/log?days=7&problems=${only.checked}&q=${encodeURIComponent(q.value)}`); box.textContent = r.lines.join("\n") || "Prazno."; box.scrollTop = box.scrollHeight; };
    q.oninput = () => { clearTimeout(load.t); load.t = setTimeout(load, 250); }; only.onchange = load; load();
  });
}
$("#bSettings").onclick = settingsDlg;

// ---------- quitting (P4) ----------
async function askQuit() {
  if (dirty()) {
    const a = await vd.choose("Ima izmena koje nisu izvezene u .rd.", [{ label: "Otkaži", cancel: true }, { label: "Ugasi bez izvoza", value: "quit", cls: "danger" },
      { label: "Izvezi", value: "export", cls: "primary" }]);
    if (!a) return;
    if (a === "export") { setMode("panel"); return; }
  } else if (!(await vd.confirm("Ugasiti Košnicu Laser?", { ok: "Ugasi", danger: true }))) return;
  try { localStorage.removeItem(STORE); } catch (e) { /* nothing to clear */ }
  await api("/api/shutdown", { body: {} }).catch(() => {});
  document.body.innerHTML = '<div style="margin:auto;color:var(--muted)">Košnica Laser je ugašena.</div>';
}
$("#bQuit").onclick = askQuit;
setInterval(async () => { try { const r = await api("/api/inbox"); if (r.ask_quit) askQuit(); } catch (e) { /* server gone */ } }, 2000);

// ---------- start ----------
(async function start() {
  try { const f = new FontFace("KLFont", "url(/font.otf)", { weight: "600" }); document.fonts.add(await f.load()); FONT_OK = true; } catch (e) { /* system font then */ }
  MATERIALS = (await api("/api/materials")).materials;
  const st = await api("/api/start").catch(() => ({}));
  let ws = null;
  try { ws = st.clear ? null : JSON.parse(localStorage.getItem(STORE) || "null"); } catch (e) { ws = null; }
  if (st.clear) { try { localStorage.removeItem(STORE); } catch (e) { /* ignore */ } }
  if (ws && ws.S && ws.S.layers) { S = ws.S; exported = ws.exported || null; } else S = fresh();
  vv.init({ storeKey: "kosnica-laser", beforeUpdate: async () => { save(); return true; } });
  vv.startChecks();
  render(); save();
})();
