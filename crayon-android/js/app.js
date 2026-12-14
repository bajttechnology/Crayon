'use strict';
/* Crayon (Android/PWA) – stav aplikácie, zobrazenie plátna, história, vrstvy, súbory */

const APP_NAME = 'Crayon', APP_VERSION = '1.4';
const UNDO_BYTES = 100e6, UNDO_COUNT = 60, AUTOSAVE_MS = 60000, MAX_SIDE = 8000, MAX_PIXELS = 16e6;

const PALETTE = (() => {
  const out = [0, 24, 48, 72, 96, 120, 144, 168, 192, 216, 240, 255].map(v => [v, v, v]);
  for (const [s, v] of [[0.85, 0.55], [0.80, 0.92], [0.38, 1.0]]) for (let k = 0; k < 12; k++) out.push(hsv2rgb(k / 12, s, v));
  return out;
})();

const S = {
  tool: 'brush', prevTool: 'brush', color: [0, 0, 0], size: 10, filled: false,
  layers: [], active: 0, name: null, saveFmt: null, dirty: false, layerCounter: 1,
  undo: [], redo: [], pend: null, pdrag: null, stroke: null,
  scale: 1, ox: 0, oy: 0, fit: true, comp: null, compDirty: true, showGrid: true, mode: 'dark',
  recent: [], clip: null, touchMode: 'draw', dpr: 1, hover: null, antsOff: 0, live: null,
  text: { family: 'Sans-serif', px: 48, bold: false, italic: false, underline: false, align: 'left' },
  settings: {}, autosave: true,
};
let view, vctx, work, raf = 0;

class Layer {
  constructor(name, cv, visible = true, opacity = 1) { this.name = name; this.cv = cv; this.visible = visible; this.opacity = opacity; }
  get ctx() { return this.cv.getContext('2d'); }
}
function blankLayer(name, w, h, white = false) {
  const c = mkCanvas(w, h);
  if (white) { const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); }
  return new Layer(name, c);
}
function composeLayers(layers, transparent) {
  const w = layers[0].cv.width, h = layers[0].cv.height, c = mkCanvas(w, h), g = c.getContext('2d');
  if (!transparent) { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); }
  for (const L of layers) { if (!L.visible) continue; g.globalAlpha = L.opacity; g.drawImage(L.cv, 0, 0); }
  g.globalAlpha = 1;
  return c;
}
const docSize = () => [S.layers[0].cv.width, S.layers[0].cv.height];
const curLayer = () => S.layers[S.active];
function layerOpaque(L) { return minAlpha(L.cv) === 255; }

/* ---------- nastavenia ---------- */
function loadSettings() { try { return JSON.parse(localStorage.getItem('crayon_settings') || '{}') || {}; } catch (e) { return {}; } }
function saveSettings() { try { localStorage.setItem('crayon_settings', JSON.stringify(S.settings)); } catch (e) { } }

/* ---------- zobrazenie ---------- */
const viewSize = () => [work.clientWidth || 1, work.clientHeight || 1];
function requestRender() { if (!raf) raf = requestAnimationFrame(() => { raf = 0; render(); }); }
function invalidate() { S.compDirty = true; requestRender(); }

function onResize() {
  const [w, h] = viewSize();
  S.dpr = window.devicePixelRatio || 1;
  view.width = Math.round(w * S.dpr); view.height = Math.round(h * S.dpr);
  view.style.width = w + 'px'; view.style.height = h + 'px';
  if (S.layers.length) layoutView();
  requestRender();
}
function clampView() {
  const [cw, ch] = viewSize(), [W, H] = docSize(), m = 48, dw = W * S.scale, dh = H * S.scale;
  S.ox = dw + 2 * m <= cw ? Math.round((cw - dw) / 2) : Math.round(Math.min(m, Math.max(cw - dw - m, S.ox)));
  S.oy = dh + 2 * m <= ch ? Math.round((ch - dh) / 2) : Math.round(Math.min(m, Math.max(ch - dh - m, S.oy)));
}
function layoutView() {
  const [cw, ch] = viewSize(), [W, H] = docSize();
  if (S.fit) S.scale = Math.max(MIN_ZOOM, Math.min(1, (cw - 32) / W, (ch - 32) / H));
  clampView(); updateStatus();
}
const zoomT = s => Math.log(clamp(s, MIN_ZOOM, MAX_ZOOM) / MIN_ZOOM) / Math.log(MAX_ZOOM / MIN_ZOOM);
const zoomFromT = t => MIN_ZOOM * Math.pow(MAX_ZOOM / MIN_ZOOM, clamp(t, 0, 1));
function zoomTo(ns, cx, cy) {
  if (S.stroke || S.pdrag) return;
  const [cw, ch] = viewSize();
  if (cx === undefined) { cx = cw / 2; cy = ch / 2; }
  ns = clamp(+ns, MIN_ZOOM, MAX_ZOOM);
  const [dx, dy] = toDoc(cx, cy);
  S.scale = ns; S.fit = false; S.ox = cx - dx * ns; S.oy = cy - dy * ns;
  clampView(); updateStatus(); requestRender();
}
const zoomBy = (f, cx, cy) => zoomTo(S.scale * f, cx, cy);
function zoomFit() { if (S.stroke || S.pdrag) return; S.fit = true; layoutView(); requestRender(); }
function panBy(dx, dy) { S.ox += dx; S.oy += dy; clampView(); requestRender(); }
const toDoc = (cx, cy) => [(cx - S.ox) / S.scale, (cy - S.oy) / S.scale];
const toCanvas = (x, y) => [x * S.scale + S.ox, y * S.scale + S.oy];
function inside(x, y) { const [W, H] = docSize(); return x >= 0 && x < W && y >= 0 && y < H; }

function updateStatus() {
  const a = document.getElementById('st-size'), b = document.getElementById('st-zoom'), z = document.getElementById('zoom-slider');
  if (!a || !S.layers.length) return;
  const [W, H] = docSize();
  a.textContent = W + ' × ' + H + ' px';
  b.textContent = Math.round(S.scale * 100) + ' %';
  z.value = zoomT(S.scale);
  updateDocLabel();
}
function docTitle() { return S.name || T('doc.new'); }
function updateDocLabel() {
  const l = document.getElementById('doclabel');
  if (l) l.textContent = dispName(docTitle()) + (S.dirty ? '  •' : '');
  document.title = APP_NAME + ' – ' + dispName(docTitle()) + (S.dirty ? ' *' : '');
}
function setDirty(v) { S.dirty = v; updateDocLabel(); }

let _checker = {};
function checkerPattern(g, dark) {
  const key = dark ? 'd' : 'l';
  if (!_checker[key]) {
    const c = mkCanvas(20, 20), t = c.getContext('2d');
    const [a, b] = dark ? ['#4e4e4e', '#3e3e3e'] : ['#ffffff', '#d6d6d6'];
    t.fillStyle = a; t.fillRect(0, 0, 20, 20); t.fillStyle = b; t.fillRect(10, 0, 10, 10); t.fillRect(0, 10, 10, 10);
    _checker[key] = c;
  }
  return g.createPattern(_checker[key], 'repeat');
}
function rebuildComp() {
  const [w, h] = docSize();
  if (!S.comp || S.comp.width !== w || S.comp.height !== h) S.comp = mkCanvas(w, h);
  const g = S.comp.getContext('2d');
  g.clearRect(0, 0, w, h);
  for (const L of S.layers) { if (!L.visible) continue; g.globalAlpha = L.opacity < 0.999 ? L.opacity : 1; g.drawImage(L.cv, 0, 0); }
  g.globalAlpha = 1; S.compDirty = false;
}

function render() {
  raf = 0;
  if (!vctx || !S.layers.length) return;
  const g = vctx, dpr = S.dpr;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const [cw, ch] = viewSize();
  g.clearRect(0, 0, cw, ch);
  if (S.compDirty || !S.comp) rebuildComp();
  const [W, H] = docSize(), s = S.scale, ox = S.ox, oy = S.oy, dark = S.mode === 'dark';
  g.fillStyle = dark ? '#0c0c0c' : '#bdbdbd';
  g.fillRect(ox + 5, oy + 6, W * s, H * s);
  g.save();
  g.beginPath(); g.rect(ox, oy, W * s, H * s); g.clip();
  g.save(); g.translate(ox, oy); g.fillStyle = checkerPattern(g, dark); g.fillRect(0, 0, W * s, H * s); g.restore();
  g.imageSmoothingEnabled = s < 2;
  if (s < 2) g.imageSmoothingQuality = 'high';
  g.drawImage(S.comp, ox, oy, W * s, H * s);
  if (S.stroke && S.stroke.live && S.live) {
    g.globalAlpha = liveStyle(S.stroke.tool).alpha;
    g.drawImage(S.live, ox, oy, W * s, H * s);
    g.globalAlpha = 1;
  }
  g.restore();
  if (S.showGrid && s >= 8) drawPixelGrid(g, cw, ch);
  drawStrokePreview(g);
  drawPending(g);
  drawRing(g);
}
function drawPixelGrid(g, cw, ch) {
  const [W, H] = docSize(), s = S.scale;
  const i0 = Math.max(0, Math.floor(-S.ox / s)), i1 = Math.min(W, Math.ceil((cw - S.ox) / s));
  const j0 = Math.max(0, Math.floor(-S.oy / s)), j1 = Math.min(H, Math.ceil((ch - S.oy) / s));
  const y0 = Math.max(0, S.oy), y1 = Math.min(ch, S.oy + H * s), x0 = Math.max(0, S.ox), x1 = Math.min(cw, S.ox + W * s);
  g.beginPath(); g.strokeStyle = S.mode === 'dark' ? '#8f8f8f' : '#b4b4b4'; g.lineWidth = 1;
  for (let i = i0; i <= i1; i++) { const x = Math.round(S.ox + i * s) + 0.5; g.moveTo(x, y0); g.lineTo(x, y1); }
  for (let j = j0; j <= j1; j++) { const y = Math.round(S.oy + j * s) + 0.5; g.moveTo(x0, y); g.lineTo(x1, y); }
  g.stroke();
}
function drawRing(g) {
  if (!S.hover || !RING_TOOLS.includes(S.tool) || S.spaceDown || S.pend) return;
  const [x, y] = S.hover, r = Math.max(2, effWidth(S.tool) * S.scale / 2);
  g.lineWidth = 3; g.strokeStyle = '#fff'; g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.stroke();
  g.lineWidth = 1; g.strokeStyle = '#20222c'; g.beginPath(); g.arc(x, y, r, 0, 6.2832); g.stroke();
  g.fillStyle = '#20222c'; g.beginPath(); g.arc(x, y, 1.5, 0, 6.2832); g.fill();
}

/* ---------- toast ---------- */
let toastJob = 0;
function toast(text, ms = 2400) {
  const t = document.getElementById('toast');
  t.textContent = text; t.classList.add('show');
  clearTimeout(toastJob);
  toastJob = setTimeout(() => t.classList.remove('show'), ms);
}

/* ---------- história (späť / znova) ---------- */
function captureState(heavy = false) {
  return { t: 'st', heavy, layers: S.layers.slice(), active: S.active,
    imgs: heavy ? S.layers.map(L => cloneCanvas(L.cv)) : null, vis: S.layers.map(L => [L.visible, L.opacity]) };
}
function restoreState(st) {
  S.layers = st.layers.slice();
  S.active = clamp(st.active, 0, S.layers.length - 1);
  if (st.imgs) S.layers.forEach((L, i) => { L.cv = st.imgs[i]; });
  if (st.vis) S.layers.forEach((L, i) => { L.visible = st.vis[i][0]; L.opacity = st.vis[i][1]; });
}
function entryBytes(e) {
  if (e.t === 'px') return e.img.width * e.img.height * 4;
  if (e.imgs) return e.imgs.reduce((a, c) => a + c.width * c.height * 4, 0);
  return 2000;
}
function pushEntry(entry) {
  S.undo.push(entry); S.redo.length = 0;
  let total = S.undo.reduce((a, e) => a + entryBytes(e), 0);
  while (S.undo.length > 1 && (total > UNDO_BYTES || S.undo.length > UNDO_COUNT)) total -= entryBytes(S.undo.shift());
  setDirty(true); updateUndoButtons();
}
function swapEntry(e) {
  if (e.t === 'px') {
    const L = e.layer, [x0, y0, x1, y1] = e.box, cur = cropCanvas(L.cv, x0, y0, x1 - x0, y1 - y0);
    pasteReplace(L.ctx, e.img, x0, y0); e.img = cur;
  } else {
    const cur = captureState(e.heavy);
    restoreState(e);
    for (const k of Object.keys(e)) delete e[k];
    Object.assign(e, cur);
  }
}
function afterHistoryChange() { layoutView(); invalidate(); rebuildLayersUI(); setDirty(true); updateUndoButtons(); }
function doUndo() {
  if (S.stroke || S.pdrag) return;
  if (S.pend) { cancelPending(); return; }
  if (!S.undo.length) return;
  const e = S.undo.pop(); swapEntry(e); S.redo.push(e); afterHistoryChange();
}
function doRedo() {
  if (S.stroke || S.pend || !S.redo.length) return;
  const e = S.redo.pop(); swapEntry(e); S.undo.push(e); afterHistoryChange();
}
function updateUndoButtons() {
  const u = document.getElementById('btn-undo'), r = document.getElementById('btn-redo');
  if (u) u.disabled = !(S.undo.length || S.pend);
  if (r) r.disabled = !(S.redo.length && !S.pend);
}

/* ---------- vrstvy ---------- */
function ensureActiveVisible() {
  const L = curLayer();
  if (!L.visible) { L.visible = true; rebuildLayersUI(); invalidate(); }
}
function selectLayer(i) { if (S.stroke) return; commitPending(); S.active = i; refreshLayerStyles(); }
function toggleVisible(L) { L.visible = !L.visible; rebuildLayersUI(); invalidate(); setDirty(true); }
function addLayer() {
  if (S.stroke) return;
  commitPending();
  const st = captureState(), [w, h] = docSize();
  S.layerCounter++;
  S.layers.splice(S.active + 1, 0, blankLayer('Vrstva ' + S.layerCounter, w, h));
  S.active++; pushEntry(st); rebuildLayersUI(); invalidate();
}
function duplicateLayer() {
  if (S.stroke) return;
  commitPending();
  const st = captureState(), src = curLayer();
  S.layerCounter++;
  S.layers.splice(S.active + 1, 0, new Layer(src.name + ' – kópia', cloneCanvas(src.cv), src.visible, src.opacity));
  S.active++; pushEntry(st); rebuildLayersUI(); invalidate();
}
function deleteLayer() {
  if (S.stroke) return;
  commitPending();
  if (S.layers.length === 1) { toast(T('t.minLayer')); return; }
  const st = captureState();
  S.layers.splice(S.active, 1); S.active = Math.max(0, S.active - 1);
  pushEntry(st); rebuildLayersUI(); invalidate();
}
function moveLayer(d) {
  if (S.stroke) return;
  commitPending();
  const j = S.active + d;
  if (j < 0 || j >= S.layers.length) return;
  const st = captureState();
  [S.layers[S.active], S.layers[j]] = [S.layers[j], S.layers[S.active]];
  S.active = j; pushEntry(st); rebuildLayersUI(); invalidate();
}
function mergeDown() {
  if (S.stroke) return;
  commitPending();
  if (S.active === 0) { toast(T('t.noBelow')); return; }
  const st = captureState(true), upper = S.layers[S.active], lower = S.layers[S.active - 1];
  if (upper.visible) { const g = lower.ctx; g.globalAlpha = upper.opacity; g.drawImage(upper.cv, 0, 0); g.globalAlpha = 1; }
  S.layers.splice(S.active, 1); S.active--;
  pushEntry(st); rebuildLayersUI(); invalidate();
}
function onOpacity(v) {
  curLayer().opacity = v / 100;
  document.getElementById('opacity-label').textContent = Math.round(v) + ' %';
  invalidate(); setDirty(true);
}
function layerThumb(L, tw = 64, th = 40) {
  const c = mkCanvas(tw, th), g = c.getContext('2d');
  const k = Math.min(tw / L.cv.width, th / L.cv.height), w = Math.max(1, Math.round(L.cv.width * k)), h = Math.max(1, Math.round(L.cv.height * k));
  const x = Math.round((tw - w) / 2), y = Math.round((th - h) / 2);
  g.fillStyle = '#fff'; g.fillRect(x, y, w, h);
  g.fillStyle = '#dee1ea';
  for (let yy = 0; yy < h; yy += 6) for (let xx = 0; xx < w; xx += 6) if (((xx / 6 | 0) + (yy / 6 | 0)) % 2) g.fillRect(x + xx, y + yy, Math.min(6, w - xx), Math.min(6, h - yy));
  g.imageSmoothingQuality = 'medium';
  g.drawImage(L.cv, x, y, w, h);
  return c;
}
function updateThumb(L) {
  const el = document.querySelector('canvas[data-layer="' + S.layers.indexOf(L) + '"]');
  if (!el) return;
  const g = el.getContext('2d'); g.clearRect(0, 0, 64, 40); g.drawImage(layerThumb(L), 0, 0);
}
function rebuildLayersUI() {
  const list = document.getElementById('layer-list');
  if (!list) return;
  list.innerHTML = '';
  for (let i = S.layers.length - 1; i >= 0; i--) {
    const L = S.layers[i], row = document.createElement('div');
    row.className = 'layer-row' + (i === S.active ? ' active' : '');
    row.innerHTML = '<button class="eye icon-btn">' + icon(L.visible ? 'eye' : 'eyeoff', 20) + '</button>' +
      '<canvas width="64" height="40" data-layer="' + i + '"></canvas><span class="lname"></span>';
    row.querySelector('.lname').textContent = dispName(L.name);
    row.querySelector('canvas').getContext('2d').drawImage(layerThumb(L), 0, 0);
    row.querySelector('.eye').onclick = e => { e.stopPropagation(); toggleVisible(L); };
    row.onclick = () => selectLayer(i);
    list.appendChild(row);
  }
  refreshLayerStyles();
}
function refreshLayerStyles() {
  const rows = document.querySelectorAll('#layer-list .layer-row'), n = S.layers.length;
  rows.forEach((r, k) => r.classList.toggle('active', n - 1 - k === S.active));
  const p = Math.round(curLayer().opacity * 100);
  const sl = document.getElementById('opacity-slider'), lb = document.getElementById('opacity-label');
  if (sl) sl.value = p; if (lb) lb.textContent = p + ' %';
}

/* ---------- dokument ---------- */
function defaultDocSize() {
  const a = Math.max(screen.width, screen.height) * (window.devicePixelRatio || 1);
  const b = Math.min(screen.width, screen.height) * (window.devicePixelRatio || 1);
  let W = clamp(Math.round(a * 0.8), 640, 1920), H = clamp(Math.round(b * 0.8), 400, 1080);
  return [W - W % 2, H - H % 2];
}
function resetDocument(layers, name, active) {
  S.pend = null; S.pdrag = null; clearPendingUI();
  S.layers = layers;
  S.active = active === undefined ? layers.length - 1 : clamp(active, 0, layers.length - 1);
  S.name = name; S.saveFmt = null; S.layerCounter = layers.length;
  S.undo.length = 0; S.redo.length = 0; S.dirty = false;
  S.fit = true; S.comp = null;
  layoutView(); invalidate(); rebuildLayersUI(); updateDocLabel(); updateUndoButtons();
}
async function confirmDiscard() {
  commitPending();
  if (!S.dirty) return true;
  const r = await askSave(dispName(docTitle()));
  if (r === 'save') return await save();
  return r === 'discard';
}
async function newDrawing() {
  if (!(await confirmDiscard())) return;
  const [w, h] = defaultDocSize();
  resetDocument([blankLayer('Pozadie', w, h, true)], null);
}
async function openTemplates() {
  if (S.stroke) return;
  commitPending();
  const key = await templateDialog();
  if (!key || !(await confirmDiscard())) return;
  const [W, H] = docSize(), label = TEMPLATES.find(t => t[0] === key)[1];
  const lines = renderTemplate(key, W, H, 2);
  resetDocument([blankLayer('Pozadie', W, H, true), blankLayer('Vyfarbenie', W, H), new Layer('Šablóna', lines)], 'Šablóna – ' + label, 1);
  toast(T('t.tpl'));
}

function applyResize(w, h, stretch) {
  commitPending();
  if ([w, h].join() === docSize().join()) return;
  const st = captureState(true), bg0 = layerOpaque(S.layers[0]);
  S.layers.forEach((L, i) => {
    const n = mkCanvas(w, h), g = n.getContext('2d');
    if (stretch) { g.imageSmoothingQuality = 'high'; g.drawImage(L.cv, 0, 0, w, h); }
    else { if (i === 0 && bg0) { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); } g.drawImage(L.cv, 0, 0); }
    L.cv = n;
  });
  pushEntry(st); S.fit = true; S.comp = null; layoutView(); invalidate(); rebuildLayersUI();
}

/* ---------- súbory ---------- */
function safeFilename(n) { n = (n || '').replace(/[<>:"/\\|?*\x00-\x1f]/g, '').trim().replace(/[. ]+$/, ''); return (n || T('doc.mine')).slice(0, 80); }
function downloadBlob(blob, name) {
  const a = document.createElement('a'), url = URL.createObjectURL(blob);
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
async function doSave(name, fmt) {
  commitPending();
  try {
    let blob, ext, jpgLoss = false;
    if (fmt === 'crn') { blob = await saveCrnBlob(S.layers, S.active); ext = '.crn'; }
    else if (fmt === 'png') { blob = await toBlob(composeLayers(S.layers, true)); ext = '.png'; }
    else { jpgLoss = hasTransparency(composeLayers(S.layers, true)); blob = await toBlob(composeLayers(S.layers, false), 'image/jpeg', 0.95); ext = '.jpg'; }
    const fname = safeFilename(name) + ext;
    downloadBlob(blob, fname);
    S.name = safeFilename(name); S.saveFmt = fmt; setDirty(false); clearRecovery();
    S.settings.format = fmt; saveSettings();
    toast(jpgLoss ? T('t.jpg') : T('t.saved', fname), jpgLoss ? 3200 : 2400);
    return true;
  } catch (e) { toast(T('t.saveErr')); return false; }
}
async function save() {
  commitPending();
  if (S.name && S.saveFmt) return doSave(S.name, S.saveFmt);
  return saveAs();
}
async function saveAs() {
  if (S.stroke) return false;
  commitPending();
  const r = await saveAsDialog(S.name || T('doc.mine'), S.saveFmt || S.settings.format || 'crn');
  return r ? doSave(r.name, r.fmt) : false;
}
function openFileDialog() { const i = document.getElementById('fileinput'); i.value = ''; i.click(); }
async function loadFile(file) {
  try {
    const base = file.name.replace(/\.[^.]+$/, ''), ext = (file.name.split('.').pop() || '').toLowerCase();
    let layers, active;
    if (ext === 'crn' || ext === 'pstk') ({ layers, active } = await loadCrn(await file.arrayBuffer()));
    else {
      let cv = await blobToCanvas(file);
      if (cv.width * cv.height > MAX_PIXELS) {
        const k = Math.sqrt(MAX_PIXELS / (cv.width * cv.height)), n = mkCanvas(cv.width * k, cv.height * k);
        n.getContext('2d').drawImage(cv, 0, 0, n.width, n.height); cv = n; toast(T('t.big'));
      }
      layers = [new Layer('Pozadie', cv)]; active = 0;
    }
    resetDocument(layers, base, active);
  } catch (e) { toast(T('t.openErr') + ' ' + (e.message || '')); }
}

/* ---------- obnova (automatické ukladanie) ---------- */
function idb() {
  return new Promise((res, rej) => {
    const r = indexedDB.open('crayon', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('kv');
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
async function idbSet(k, v) { const db = await idb(); return new Promise((res, rej) => { const tx = db.transaction('kv', 'readwrite'); tx.objectStore('kv').put(v, k); tx.oncomplete = res; tx.onerror = () => rej(tx.error); }); }
async function idbGet(k) { const db = await idb(); return new Promise((res, rej) => { const r = db.transaction('kv').objectStore('kv').get(k); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }); }
async function idbDel(k) { const db = await idb(); return new Promise(res => { const tx = db.transaction('kv', 'readwrite'); tx.objectStore('kv').delete(k); tx.oncomplete = res; tx.onerror = res; }); }
async function clearRecovery() { try { await idbDel('recovery'); } catch (e) { } }
async function autosaveTick() {
  if (!S.autosave || !S.dirty || S.stroke || S.pdrag || S.pend) return;
  try { await idbSet('recovery', await saveCrnBlob(S.layers, S.active)); toast(T('t.autosaved'), 1400); } catch (e) { }
}
async function offerRecovery() {
  try {
    const blob = await idbGet('recovery');
    if (!blob) return;
    if (await confirmDialog(T('d.recover'))) {
      const { layers, active } = await loadCrn(await blob.arrayBuffer());
      resetDocument(layers, 'Obnovená kresba', active); setDirty(true);
    }
    await clearRecovery();
  } catch (e) { }
}
