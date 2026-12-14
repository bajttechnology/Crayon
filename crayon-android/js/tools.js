'use strict';
/* Crayon (Android/PWA) – nástroje, dotykové/perové ovládanie, tvary, výber, text, schránka */

const TOOLS = [['select', 'V'], ['rectsel', 'Q'], ['pencil', 'P'], ['brush', 'B'], ['crayon', 'C'], ['marker', 'M'], ['fixka', 'F'],
  ['spray', 'S'], ['eraser', 'E'], ['fill', 'G'], ['picker', 'I'], ['line', 'L'], ['curve', 'U'], ['rect', 'R'],
  ['triangle', 'T'], ['ellipse', 'O'], ['star', 'H'], ['text', 'A']];
const TOOL_GROUPS = [['select', 'rectsel'], ['pencil', 'brush', 'crayon', 'marker', 'fixka', 'spray', 'eraser'],
  ['fill', 'picker'], ['line', 'curve', 'rect', 'triangle', 'ellipse', 'star'], ['text']];
const FREEHAND = ['pencil', 'brush', 'crayon', 'marker', 'fixka', 'eraser'];
const SHAPES = ['line', 'curve', 'rect', 'triangle', 'ellipse', 'star'];
const RING_TOOLS = [...FREEHAND, 'spray'];
const ROT_DIST = 36, HANDLE_HALF = 7, MIN_BOX = 4, PAD = 3, MIN_TEXT_W = 30, MIN_PX = 6, MAX_PX = 1000;
const FONTS = [['Sans-serif', 'sans-serif'], ['Serif', 'serif'], ['Monospace', 'monospace'], ['Cursive', 'cursive'],
  ['Roboto', 'Roboto, sans-serif'], ['Noto Sans', '"Noto Sans", sans-serif'], ['Noto Serif', '"Noto Serif", serif'],
  ['Arial', 'Arial, sans-serif'], ['Verdana', 'Verdana, sans-serif'], ['Trebuchet MS', '"Trebuchet MS", sans-serif'],
  ['Georgia', 'Georgia, serif'], ['Times New Roman', '"Times New Roman", serif'], ['Courier New', '"Courier New", monospace'],
  ['Comic Sans MS', '"Comic Sans MS", cursive'], ['Impact', 'Impact, sans-serif']];

/* šírka ťahu v px kresby (Fixka = čistá 1:1 hrúbka, bez efektov) */
function effWidth(t) {
  const s = S.size;
  switch (t) {
    case 'pencil': return Math.max(1.5, s * 0.35);
    case 'brush': return s * 1.2;
    case 'crayon': return s * 1.3;
    case 'fixka': return s;
    case 'spray': return s * 3;
    case 'marker': return s * 2;
    case 'eraser': return s * 1.8;
    default: return Math.max(2, s * 0.6);
  }
}
function liveStyle(t) {
  if (t === 'eraser') return { color: '#ffffff', alpha: 1 };
  if (t === 'marker') return { color: css(S.color), alpha: 0.42 };
  if (t === 'crayon') return { color: css(blendC(S.color, 0.92)), alpha: 1 };
  return { color: css(S.color), alpha: 1 };
}

function setTool(t) {
  if (t !== S.tool) commitPending();
  if (t !== 'picker') S.prevTool = t;
  S.tool = t;
  updateToolButtons(); applyCursor(); updateOptions(); updateHint(); requestRender();
}
function applyCursor() {
  view.style.cursor = RING_TOOLS.includes(S.tool) ? 'none' : (S.tool === 'text' ? 'text' : 'crosshair');
}
function updateHint(key) {
  const el = document.getElementById('st-hint');
  if (!el) return;
  if (key) { el.textContent = key.indexOf('.') > 0 && STR[key] ? T(key) : key; return; }
  const k = 'hint.' + S.tool;
  el.textContent = STR[k] ? T(k) : (SHAPES.includes(S.tool) ? T('hint.shape') : T('hint.draw'));
}

/* ---------- vstup: dotyk / pero / myš ---------- */
const ptrs = new Map();
let gesture = null, panning = null, ignoreUntilUp = false;

const localXY = e => { const r = view.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };

function initInput() {
  view.addEventListener('pointerdown', e => {
    try { view.setPointerCapture(e.pointerId); } catch (_) { }
    const [x, y] = localXY(e);
    ptrs.set(e.pointerId, { x, y, type: e.pointerType });
    if (ptrs.size >= 2) { startGesture(); return; }
    if (ignoreUntilUp) return;
    if (e.button === 1 || S.spaceDown || (e.pointerType === 'touch' && S.touchMode === 'pan')) { panning = { x, y, ox: S.ox, oy: S.oy }; return; }
    if (e.button === 2) return;
    onPress(x, y);
  });
  view.addEventListener('pointermove', e => {
    const [x, y] = localXY(e), p = ptrs.get(e.pointerId);
    if (p) { p.x = x; p.y = y; }
    if (gesture) { gestureMove(); return; }
    if (panning && p) { S.ox = panning.ox + x - panning.x; S.oy = panning.oy + y - panning.y; clampView(); requestRender(); return; }
    if (!p) { if (e.pointerType !== 'touch') { S.hover = [x, y]; hoverCursor(x, y); requestRender(); } return; }
    if (ignoreUntilUp) return;
    if (e.pointerType !== 'touch') S.hover = [x, y];
    if (S.stroke || S.pdrag) {
      const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : null;
      if (evs && evs.length && S.stroke && FREEHAND.includes(S.stroke.tool)) for (const ce of evs) { const [cx, cy] = localXY(ce); onDrag(cx, cy); }
      else onDrag(x, y);
    } else if (e.pointerType !== 'touch') requestRender();
  });
  const up = e => {
    const [x, y] = localXY(e), had = ptrs.delete(e.pointerId);
    if (!had) return;
    if (gesture) { if (ptrs.size < 2) { gesture = null; ignoreUntilUp = true; } if (!ptrs.size) ignoreUntilUp = false; return; }
    if (panning) { panning = null; if (!ptrs.size) ignoreUntilUp = false; return; }
    if (ignoreUntilUp) { if (!ptrs.size) ignoreUntilUp = false; return; }
    if (e.type === 'pointercancel') cancelStroke(); else onRelease(x, y);
  };
  view.addEventListener('pointerup', up);
  view.addEventListener('pointercancel', up);
  view.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch' && !ptrs.size) { S.hover = null; requestRender(); } });
  view.addEventListener('contextmenu', e => e.preventDefault());
  view.addEventListener('wheel', e => {
    e.preventDefault();
    if (S.stroke || S.pdrag) return;
    const [x, y] = localXY(e), d = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY, steps = -d / 120;
    if (e.shiftKey) panBy(steps * 90, 0); else zoomBy(Math.pow(1.2, steps), x, y);
  }, { passive: false });
}
function startGesture() {
  cancelStroke(); S.pdrag = null; panning = null;
  const ps = [...ptrs.values()].slice(0, 2);
  const cx = (ps[0].x + ps[1].x) / 2, cy = (ps[0].y + ps[1].y) / 2, d = Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y) || 1;
  gesture = { d0: d, s0: S.scale, doc: toDoc(cx, cy) };
}
function gestureMove() {
  const ps = [...ptrs.values()].slice(0, 2);
  if (ps.length < 2) return;
  const cx = (ps[0].x + ps[1].x) / 2, cy = (ps[0].y + ps[1].y) / 2, d = Math.hypot(ps[0].x - ps[1].x, ps[0].y - ps[1].y) || 1;
  const ns = clamp(gesture.s0 * d / gesture.d0, MIN_ZOOM, MAX_ZOOM);
  S.scale = ns; S.fit = false; S.ox = cx - gesture.doc[0] * ns; S.oy = cy - gesture.doc[1] * ns;
  clampView(); updateStatus(); requestRender();
}
function cancelStroke() {
  if (S.stroke) { clearInterval(S.stroke.sprayJob); S.stroke = null; }
  requestRender();
}

function ensureLive() {
  const [W, H] = docSize();
  if (!S.live || S.live.width !== W || S.live.height !== H) S.live = mkCanvas(W, H);
  else S.live.getContext('2d').clearRect(0, 0, W, H);
}
function liveSeg(t, a, b) {
  const g = S.live.getContext('2d'), st = liveStyle(t);
  g.lineCap = g.lineJoin = 'round'; g.lineWidth = Math.max(1, effWidth(t)); g.strokeStyle = g.fillStyle = st.color;
  g.beginPath();
  if (!b) { g.arc(a[0], a[1], g.lineWidth / 2, 0, 6.2832); g.fill(); }
  else { g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
}

function onPress(x, y) {
  if (S.stroke || S.pdrag) return;
  if (S.pend) {
    const hit = pendHit(x, y);
    if (hit) { startPendDrag(hit, x, y); return; }
    if (S.pend.type === 'crop') return;
    commitPending();
  }
  const [dx, dy] = toDoc(x, y), t = S.tool;
  if (t === 'picker') {
    if (inside(dx, dy)) setColor(pixelAt(dx, dy));
    setTool(S.prevTool !== 'eraser' ? S.prevTool : 'brush');
    return;
  }
  ensureActiveVisible();
  if (t === 'fill') { doFill(dx, dy); return; }
  S.stroke = { tool: t, pts: [[dx, dy]], dots: [], start: [dx, dy], cur: [dx, dy], pos: [dx, dy] };
  if (FREEHAND.includes(t)) { ensureLive(); S.stroke.live = true; liveSeg(t, [dx, dy]); }
  else if (t === 'spray') {
    ensureLive(); S.stroke.live = true; sprayAt(dx, dy);
    S.stroke.sprayJob = setInterval(() => { if (S.stroke && S.stroke.tool === 'spray') { sprayAt(...S.stroke.pos); } }, 30);
  }
  requestRender();
}
function onDrag(x, y) {
  if (S.pdrag) { pendDragTo(x, y); return; }
  const s = S.stroke; if (!s) return;
  const [dx, dy] = toDoc(x, y), t = s.tool;
  s.cur = [dx, dy];
  if (FREEHAND.includes(t)) {
    const [lx, ly] = s.pts[s.pts.length - 1];
    if ((dx - lx) ** 2 + (dy - ly) ** 2 < 1) return;
    s.pts.push([dx, dy]); liveSeg(t, [lx, ly], [dx, dy]);
  } else if (t === 'select') {
    const [lx, ly] = s.pts[s.pts.length - 1];
    if ((dx - lx) ** 2 + (dy - ly) ** 2 < 1) return;
    s.pts.push([dx, dy]);
  } else if (t === 'spray') { s.pos = [dx, dy]; sprayAt(dx, dy); }
  requestRender();
}
function sprayAt(x, y) {
  const s = S.stroke; if (!s) return;
  const R = effWidth('spray') / 2, n = Math.min(140, Math.floor(R * 0.7) + 6), rr = Math.max(1, DOT_R * Math.max(1, R / 25));
  const g = S.live.getContext('2d'); g.fillStyle = css(S.color); g.beginPath();
  for (let i = 0; i < n; i++) {
    const rad = R * Math.sqrt(Math.random()), ang = Math.random() * 2 * Math.PI, px = x + rad * Math.cos(ang), py = y + rad * Math.sin(ang);
    s.dots.push([px, py]); g.moveTo(px + rr, py); g.arc(px, py, rr, 0, 6.2832);
  }
  g.fill(); requestRender();
}
function onRelease(x, y) {
  if (S.pdrag) { S.pdrag = null; requestRender(); return; }
  const s = S.stroke; if (!s) return;
  clearInterval(s.sprayJob);
  S.stroke = null;
  const [dx, dy] = toDoc(x, y), t = s.tool, [W, H] = docSize();
  let res = null;
  if (FREEHAND.includes(t)) {
    let pts = s.pts; if (pts.length > 1) pts = smoothPoints(pts, pts.length < 2500 ? 2 : 1);
    res = makeMask(W, H, 'line', pts, effWidth(t));
  } else if (t === 'spray') res = makeMask(W, H, 'dots', s.dots, effWidth('spray'));
  else if (t === 'select') { if (s.pts.length >= 4) makeSelection(s.pts); requestRender(); return; }
  else if (t === 'rectsel') { if (Math.abs(dx - s.start[0]) >= 2 && Math.abs(dy - s.start[1]) >= 2) makeRectSelection(s.start, [dx, dy]); requestRender(); return; }
  else if (t === 'text') { textRelease(s, dx, dy); return; }
  else if (SHAPES.includes(t)) { if (Math.abs(dx - s.start[0]) >= 2 || Math.abs(dy - s.start[1]) >= 2) beginPendingShape(t, s.start, [dx, dy]); requestRender(); return; }
  if (res) applyMask(t, res);
  requestRender();
}

/* ---------- maľovanie do vrstvy ---------- */
function paintOnLayer(L, mask, ox, oy, color, erase, alpha = 1) {
  const g = L.ctx;
  g.save(); g.globalAlpha = alpha;
  if (erase) { g.globalCompositeOperation = 'destination-out'; g.drawImage(mask, ox, oy); }
  else {
    const t = mkCanvas(mask.width, mask.height), tg = t.getContext('2d');
    tg.fillStyle = css(color); tg.fillRect(0, 0, t.width, t.height);
    tg.globalCompositeOperation = 'destination-in'; tg.drawImage(mask, 0, 0);
    g.drawImage(t, ox, oy);
  }
  g.restore();
}
function paintMask(L, mask, ox, oy, color, erase = false, alpha = 1) {
  const before = cropCanvas(L.cv, ox, oy, mask.width, mask.height);
  paintOnLayer(L, mask, ox, oy, color, erase, alpha);
  pushEntry({ t: 'px', layer: L, box: [ox, oy, ox + mask.width, oy + mask.height], img: before });
  invalidate(); updateThumb(L);
}
/* efekty podľa nástroja; Fixka a tvary sú bez efektov */
function applyMask(tool, res) {
  let cv = res.cv, alpha = 1, color = S.color, erase = false;
  if (tool === 'brush') cv = blurMask(cv, Math.max(0.6, effWidth('brush') * 0.10));
  else if (tool === 'crayon') cv = grainMask(cv);
  else if (tool === 'marker') alpha = 0.42;
  else if (tool === 'eraser') {
    if (S.active === 0 && layerOpaque(curLayer())) color = [255, 255, 255]; else erase = true;
  }
  paintMask(curLayer(), cv, res.x, res.y, color, erase, alpha);
}
function flatComp() {
  if (S.compDirty || !S.comp) rebuildComp();
  const [W, H] = docSize(), c = mkCanvas(W, H), g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.drawImage(S.comp, 0, 0);
  return c;
}
function pixelAt(dx, dy) {
  if (S.compDirty || !S.comp) rebuildComp();
  const c = mkCanvas(1, 1), g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, 1, 1); g.drawImage(S.comp, -Math.floor(dx), -Math.floor(dy));
  const d = g.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2]];
}
function doFill(dx, dy) {
  if (!inside(dx, dy)) return;
  const px = Math.floor(dx), py = Math.floor(dy), cur = pixelAt(dx, dy);
  if (cur[0] === S.color[0] && cur[1] === S.color[1] && cur[2] === S.color[2]) return;
  const flat = flatComp(), id = flat.getContext('2d').getImageData(0, 0, flat.width, flat.height);
  const m = floodMask(id, px, py, 40);
  if (m) paintMask(curLayer(), m.cv, m.x, m.y, S.color, false, 1);
}

/* ---------- náhľady počas ťahania ---------- */
function antsStroke(g, pts, closed = true) {
  g.save(); g.lineJoin = 'round'; g.beginPath();
  pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
  if (closed) g.closePath();
  g.setLineDash([]); g.strokeStyle = '#fff'; g.lineWidth = 3; g.stroke();
  g.setLineDash([8, 6]); g.lineDashOffset = -S.antsOff; g.strokeStyle = '#5c5c5c'; g.lineWidth = 1; g.stroke();
  g.restore();
}
function drawShapeItems(g, kind, pts, filled) {
  const sp = pts.map(p => toCanvas(p[0], p[1])), w = Math.max(1, effWidth(kind) * S.scale), col = css(S.color);
  g.save(); g.lineJoin = g.lineCap = 'round'; g.lineWidth = w; g.strokeStyle = g.fillStyle = col;
  g.beginPath(); sp.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
  if (filled && kind !== 'line' && sp.length >= 3) { g.closePath(); g.fill(); }
  g.stroke(); g.restore();
}
function drawStrokePreview(g) {
  const s = S.stroke; if (!s) return;
  const t = s.tool;
  if (t === 'select') antsStroke(g, s.pts.map(p => toCanvas(p[0], p[1])), false);
  else if (t === 'rectsel' || t === 'text') {
    const a = toCanvas(...s.start), b = toCanvas(...s.cur);
    antsStroke(g, [a, [b[0], a[1]], b, [a[0], b[1]]]);
  } else if (SHAPES.includes(t)) drawShapeItems(g, t, shapePoints(t, s.start, s.cur), S.filled);
}

/* ---------- rozpracovaný objekt (tvar / výber / text / orezanie) ---------- */
const rotPt = (x, y, cx, cy, a) => { const ca = Math.cos(a), sa = Math.sin(a), dx = x - cx, dy = y - cy; return [cx + dx * ca - dy * sa, cy + dx * sa + dy * ca]; };
function pendRot(p = S.pend) { if (p && p.box && (p.type === 'sel' || p.type === 'shape')) { const a = p.rot || 0; return Math.abs(a) > 1e-4 ? a : 0; } return 0; }
const pendCanRotate = () => !!S.pend && !!S.pend.box && (S.pend.type === 'sel' || S.pend.type === 'shape');
const pendLinear = () => !!S.pend && S.pend.type === 'shape' && (S.pend.kind === 'line' || S.pend.kind === 'curve');

function setPend(p) {
  S.pend = p; S.pdrag = null;
  updateActionBar(); updateUndoButtons(); requestRender();
}
function pendPoints(p = S.pend) {
  if (p.kind === 'curve') return arcPoints(p.p0, p.p1, p.k);
  if (p.kind === 'line') return [p.p0, p.p1];
  const [l, t, r, b] = p.box;
  let pts = shapePoints(p.kind, [l, t], [r, b]);
  const a = pendRot(p);
  if (a) { const cx = (l + r) / 2, cy = (t + b) / 2; pts = pts.map(([x, y]) => rotPt(x, y, cx, cy, a)); }
  return pts;
}
function pendBox() {
  const p = S.pend;
  if (p.box) return p.box;
  const pts = pendPoints(), xs = pts.map(q => q[0]), ys = pts.map(q => q[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
function pendPad() {
  const p = S.pend;
  if (p.type === 'crop') return 0;
  if (p.type === 'sel') return 8 / S.scale;
  if (p.type === 'text') return 14 / S.scale;
  return effWidth(p.kind) / 2 + 9 / S.scale;
}
function pendOutlineScreen() {
  const [l, t, r, b] = pendBox(), pad = pendPad();
  const [x0, y0] = toCanvas(l - pad, t - pad), [x1, y1] = toCanvas(r + pad, b + pad);
  return [x0, y0, x1, y1];
}
function pendCorners() {
  const [x0, y0, x1, y1] = pendOutlineScreen(), a = pendRot(), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => a ? rotPt(x, y, mx, my, a) : [x, y]);
}
function pendHandles() {
  const p = S.pend;
  if (pendLinear()) {
    const hs = { p0: toCanvas(...p.p0), p1: toCanvas(...p.p1) };
    if (p.kind === 'curve') hs.bend = toCanvas(...arcApex(p.p0, p.p1, p.k));
    return hs;
  }
  const [x0, y0, x1, y1] = pendOutlineScreen(), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  let hs = { nw: [x0, y0], n: [mx, y0], ne: [x1, y0], e: [x1, my], se: [x1, y1], s: [mx, y1], sw: [x0, y1], w: [x0, my] };
  const a = pendRot();
  if (a) for (const k of Object.keys(hs)) hs[k] = rotPt(hs[k][0], hs[k][1], mx, my, a);
  if (pendCanRotate()) hs.rot = rotPt(mx, y0 - ROT_DIST, mx, my, a);
  return hs;
}
function pendHit(sx, sy) {
  const p = S.pend; if (!p) return null;
  const [x0, y0, x1, y1] = pendOutlineScreen();
  const R = clamp(Math.min(Math.abs(x1 - x0), Math.abs(y1 - y0)) / 3, 12, 24);
  for (const [name, [hx, hy]] of Object.entries(pendHandles())) if ((sx - hx) ** 2 + (sy - hy) ** 2 <= R * R) return name;
  const a = pendRot();
  if (a) [sx, sy] = rotPt(sx, sy, (x0 + x1) / 2, (y0 + y1) / 2, -a);
  if (p.type === 'text') {
    const [l, t, r, b] = p.box, [a0, b0] = toCanvas(l, t), [a1, b1] = toCanvas(r, b);
    if (sx >= a0 && sx <= a1 && sy >= b0 && sy <= b1) return 'caret';
    if (sx >= x0 - 6 && sx <= x1 + 6 && sy >= y0 - 6 && sy <= y1 + 6) return 'move';
    return null;
  }
  if (pendLinear()) {
    const pts = pendPoints().map(q => toCanvas(...q)), tol = Math.max(16, effWidth(p.kind) * S.scale / 2 + 10);
    for (let i = 0; i < pts.length - 1; i++) if (segDist(sx, sy, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) <= tol) return 'move';
    return null;
  }
  return (sx >= x0 && sx <= x1 && sy >= y0 && sy <= y1) ? 'move' : null;
}
function hoverCursor(x, y) {
  if (S.stroke || S.pdrag) return;
  if (!S.pend) { applyCursor(); return; }
  const h = pendHit(x, y), m = { nw: 'nwse-resize', se: 'nwse-resize', ne: 'nesw-resize', sw: 'nesw-resize', n: 'ns-resize', s: 'ns-resize', e: 'ew-resize', w: 'ew-resize', move: 'move', caret: 'text', rot: 'grab', p0: 'pointer', p1: 'pointer', bend: 'pointer' };
  if (h) view.style.cursor = m[h]; else applyCursor();
}
function startPendDrag(hit, x, y) {
  const p = S.pend;
  if (hit === 'caret') { document.getElementById('ta').focus(); return; }
  const [dx, dy] = toDoc(x, y);
  const orig = p.box ? { box: p.box.slice(), rot: p.rot || 0 } : { p0: p.p0.slice(), p1: p.p1.slice() };
  S.pdrag = { hit, start: [dx, dy], orig };
  if (hit === 'rot') { const [l, t, r, b] = p.box; S.pdrag.a0 = Math.atan2(dy - (t + b) / 2, dx - (l + r) / 2); }
}
function bendK(p, x, y) {
  const [x0, y0] = p.p0, [x1, y1] = p.p1, c = Math.hypot(x1 - x0, y1 - y0);
  if (c < 1e-6) return p.k;
  const nx = -(y1 - y0) / c, ny = (x1 - x0) / c, h = (x - (x0 + x1) / 2) * nx + (y - (y0 + y1) / 2) * ny;
  let k = clamp(h / (c / 2), -1, 1);
  if (Math.abs(k) > 0.92) k = k > 0 ? 1 : -1; else if (Math.abs(k) < 0.07) k = 0;
  return k;
}
function clampCrop(p, move = false) {
  const [W, H] = docSize();
  let [l, t, r, b] = p.box;
  if (move) { const w = r - l, h = b - t; l = Math.min(Math.max(0, l), Math.max(0, W - w)); t = Math.min(Math.max(0, t), Math.max(0, H - h)); p.box = [l, t, l + w, t + h]; }
  else p.box = [Math.max(0, l), Math.max(0, t), Math.min(W, r), Math.min(H, b)];
}
function pendDragTo(x, y) {
  const d = S.pdrag, p = S.pend;
  if (!p) { S.pdrag = null; return; }
  const [px, py] = toDoc(x, y), hit = d.hit, o = d.orig;
  if (hit === 'move') {
    const mx = px - d.start[0], my = py - d.start[1];
    if (o.box) { const [l, t, r, b] = o.box; p.box = [l + mx, t + my, r + mx, b + my]; if (p.type === 'crop') clampCrop(p, true); }
    else { p.p0 = [o.p0[0] + mx, o.p0[1] + my]; p.p1 = [o.p1[0] + mx, o.p1[1] + my]; }
  } else if (hit === 'p0' || hit === 'p1') p[hit] = [px, py];
  else if (hit === 'bend') p.k = bendK(p, px, py);
  else if (hit === 'rot') {
    const [l, t, r, b] = o.box, ang = Math.atan2(py - (t + b) / 2, px - (l + r) / 2);
    let rot = o.rot + ang - d.a0;
    rot = ((rot + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    for (let k = -2; k <= 2; k++) if (Math.abs(rot - k * Math.PI / 2) < 4 * Math.PI / 180) rot = k * Math.PI / 2;
    p.rot = rot;
  } else {
    const [l, t, r, b] = p.box, pad = pendPad(), m = p.type === 'text' ? 30 : MIN_BOX, a = pendRot(p);
    const cx = (l + r) / 2, cy = (t + b) / 2;
    let [qx, qy] = a ? rotPt(px, py, cx, cy, -a) : [px, py];
    qx -= cx; qy -= cy;
    let L = l - cx, R = r - cx, T = t - cy, B = b - cy;
    if (hit.includes('w')) L = Math.min(qx + pad, R - m);
    if (hit.includes('e')) R = Math.max(qx - pad, L + m);
    if (hit.includes('n')) T = Math.min(qy + pad, B - m);
    if (hit.includes('s')) B = Math.max(qy - pad, T + m);
    let ox = (L + R) / 2, oy = (T + B) / 2;
    if (a) [ox, oy] = [ox * Math.cos(a) - oy * Math.sin(a), ox * Math.sin(a) + oy * Math.cos(a)];
    const ncx = cx + ox, ncy = cy + oy, hw = (R - L) / 2, hh = (B - T) / 2;
    p.box = [ncx - hw, ncy - hh, ncx + hw, ncy + hh];
    if (p.type === 'crop') clampCrop(p);
    if (p.type === 'text') p.h0 = Math.max(1, p.box[3] - p.box[1]);
  }
  requestRender();
}

function drawPending(g) {
  const p = S.pend;
  if (!p) { hideTextArea(); return; }
  const s = S.scale;
  if (p.type === 'sel') {
    const [l, t, r, b] = p.box, [sx, sy] = toCanvas((l + r) / 2, (t + b) / 2), rot = pendRot(p);
    g.save(); g.translate(sx, sy); g.rotate(rot); g.imageSmoothingEnabled = true;
    g.drawImage(p.img, -(r - l) * s / 2, -(b - t) * s / 2, (r - l) * s, (b - t) * s); g.restore();
    const cxd = (l + r) / 2, cyd = (t + b) / 2, pts = p.poly.map(([nx, ny]) => {
      let X = l + nx * (r - l), Y = t + ny * (b - t);
      if (rot) [X, Y] = rotPt(X, Y, cxd, cyd, rot);
      return toCanvas(X, Y);
    });
    antsStroke(g, pts);
  } else if (p.type === 'text') {
    textLayoutPending(p); syncTextArea(p);
    antsStroke(g, pendCorners());
  } else if (p.type === 'crop') {
    const [l, t, r, b] = p.box, [W, H] = docSize(), [dx0, dy0] = toCanvas(0, 0), [dx1, dy1] = toCanvas(W, H), [x0, y0] = toCanvas(l, t), [x1, y1] = toCanvas(r, b);
    g.save(); g.fillStyle = 'rgba(0,0,0,.5)'; g.beginPath(); g.rect(dx0, dy0, dx1 - dx0, dy1 - dy0); g.rect(x0, y0, x1 - x0, y1 - y0); g.fill('evenodd'); g.restore();
    antsStroke(g, [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]);
    updateHint(T('hint.crop', Math.max(1, Math.round(r - l)), Math.max(1, Math.round(b - t))));
  } else {
    drawShapeItems(g, p.kind, pendPoints(), S.filled);
    antsStroke(g, pendCorners());
  }
  const hs = pendHandles(), hh = HANDLE_HALF;
  if (hs.rot) { g.save(); g.strokeStyle = '#5c5c5c'; g.lineWidth = 1; g.beginPath(); g.moveTo(hs.n[0], hs.n[1]); g.lineTo(hs.rot[0], hs.rot[1]); g.stroke(); g.restore(); }
  for (const [name, [hx, hy]] of Object.entries(hs)) {
    g.save(); g.lineWidth = 1; g.strokeStyle = '#5c5c5c';
    if (name === 'rot') { g.fillStyle = '#fff'; g.beginPath(); g.arc(hx, hy, hh + 2, 0, 6.2832); g.fill(); g.stroke(); }
    else { g.fillStyle = name === 'bend' ? '#5c5c5c' : '#fff'; g.fillRect(hx - hh, hy - hh, hh * 2, hh * 2); g.strokeRect(hx - hh, hy - hh, hh * 2, hh * 2); }
    g.restore();
  }
}

function beginPendingShape(kind, p0, p1) {
  const p = { type: 'shape', kind };
  if (kind === 'line' || kind === 'curve') { p.p0 = p0; p.p1 = p1; p.k = 1; }
  else { const l = Math.min(p0[0], p1[0]), r = Math.max(p0[0], p1[0]), t = Math.min(p0[1], p1[1]), b = Math.max(p0[1], p1[1]); p.box = [l, t, r, b]; p.rot = 0; }
  setPend(p); updateHint('hint.pendShape');
}
function commitShape(p) {
  const kind = p.kind, [W, H] = docSize();
  let pts = pendPoints(p);
  const filled = S.filled && kind !== 'line';
  if (filled && kind === 'curve') pts = pts.concat([pts[0]]);
  const res = makeMask(W, H, 'line', pts, effWidth(kind), filled);
  if (res) applyMask(kind, res);
}

function refreshPending() { if (S.pend && (S.pend.type === 'shape' || S.pend.type === 'text')) requestRender(); }

function clearPendingUI() { hideTextArea(); updateActionBar(); updateHint(); }
function commitPending() {
  const p = S.pend; if (!p) return;
  S.pend = null; S.pdrag = null; clearPendingUI(); applyCursor();
  if (p.type === 'sel') commitSelection(p);
  else if (p.type === 'text') commitText(p);
  else if (p.type === 'shape') commitShape(p);
  updateUndoButtons(); requestRender();
}
function cancelPending() {
  const p = S.pend; if (!p) return;
  S.pend = null; S.pdrag = null; clearPendingUI(); applyCursor();
  if (p.type === 'sel') { pasteReplace(p.layer.ctx, p.src, p.box0[0], p.box0[1]); invalidate(); updateThumb(p.layer); }
  updateUndoButtons(); requestRender();
}
function confirmPending() { if (S.pend && S.pend.type === 'crop') applyCrop(); else commitPending(); }

/* ---------- výber ---------- */
function makeSelection(pts) {
  const [W, H] = docSize();
  pts = pts.map(([x, y]) => [clamp(x, 0, W - 1), clamp(y, 0, H - 1)]);
  if (pts.length > 1500) { const step = Math.floor(pts.length / 1500) + 1, last = pts[pts.length - 1]; pts = pts.filter((_, i) => i % step === 0); pts.push(last); }
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  const l = Math.floor(Math.min(...xs)), t = Math.floor(Math.min(...ys)), r = Math.min(W, Math.ceil(Math.max(...xs)) + 1), b = Math.min(H, Math.ceil(Math.max(...ys)) + 1);
  if (r - l < 3 || b - t < 3) return;
  const w = r - l, h = b - t, mask = mkCanvas(w, h), g = mask.getContext('2d');
  g.fillStyle = '#fff'; g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x - l, y - t) : g.moveTo(x - l, y - t)); g.closePath(); g.fill();
  beginSelection([l, t, r, b], mask, pts.map(([x, y]) => [(x - l) / w, (y - t) / h]));
}
function makeRectSelection(p0, p1) {
  const [W, H] = docSize();
  const l = Math.max(0, Math.floor(Math.min(p0[0], p1[0]))), t = Math.max(0, Math.floor(Math.min(p0[1], p1[1])));
  const r = Math.min(W, Math.ceil(Math.max(p0[0], p1[0]))), b = Math.min(H, Math.ceil(Math.max(p0[1], p1[1])));
  if (r - l < 3 || b - t < 3) return;
  const m = mkCanvas(r - l, b - t), g = m.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, m.width, m.height);
  beginSelection([l, t, r, b], m, [[0, 0], [1, 0], [1, 1], [0, 1]]);
}
function selectAll() {
  if (S.stroke || S.pdrag) return;
  if (S.pend && S.pend.type === 'text') { const ta = document.getElementById('ta'); ta.focus(); ta.select(); return; }
  commitPending(); setTool('select');
  const [W, H] = docSize(), m = mkCanvas(W, H), g = m.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, W, H);
  beginSelection([0, 0, W, H], m, [[0, 0], [1, 0], [1, 1], [0, 1]]);
}
function beginSelection(box, mask, poly) {
  const [l, t, r, b] = box, L = curLayer(), w = r - l, h = b - t;
  const region = cropCanvas(L.cv, l, t, w, h), floating = cloneCanvas(region), fg = floating.getContext('2d');
  fg.globalCompositeOperation = 'destination-in'; fg.drawImage(mask, 0, 0);
  const white = S.active === 0 && layerOpaque(L);
  paintOnLayer(L, mask, l, t, [255, 255, 255], !white, 1);
  invalidate(); updateThumb(L);
  setPend({ type: 'sel', layer: L, img: floating, src: region, box0: [l, t, r, b], box: [l, t, r, b], poly, rot: 0 });
  updateHint('hint.pendSel');
}
function commitSelection(p, drop = false) {
  const L = p.layer, [x0, y0, x1, y1] = p.box0, W = L.cv.width, H = L.cv.height;
  const [l, t, r, b] = p.box, rot = pendRot(p);
  let dw = Math.max(1, Math.round(r - l)), dh = Math.max(1, Math.round(b - t)), dx = Math.round(l), dy = Math.round(t);
  let dest = null, img = null;
  if (!drop) {
    if (!rot && !p.paste && dw === x1 - x0 && dh === y1 - y0 && dx === x0 && dy === y0) {
      pasteReplace(L.ctx, p.src, x0, y0); invalidate(); updateThumb(L); return;
    }
    if (dw === p.img.width && dh === p.img.height) img = p.img;
    else { img = mkCanvas(dw, dh); const g = img.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(p.img, 0, 0, dw, dh); }
    if (rot) {
      const ca = Math.abs(Math.cos(rot)), sa = Math.abs(Math.sin(rot));
      const rw = Math.max(1, Math.ceil(dw * ca + dh * sa)), rh = Math.max(1, Math.ceil(dw * sa + dh * ca));
      const rc = mkCanvas(rw, rh), g = rc.getContext('2d');
      g.imageSmoothingQuality = 'high'; g.translate(rw / 2, rh / 2); g.rotate(rot); g.drawImage(img, -dw / 2, -dh / 2);
      dx = Math.round((l + r) / 2 - rw / 2); dy = Math.round((t + b) / 2 - rh / 2); dw = rw; dh = rh; img = rc;
    }
    const cx0 = Math.max(0, dx), cy0 = Math.max(0, dy), cx1 = Math.min(W, dx + dw), cy1 = Math.min(H, dy + dh);
    if (cx1 > cx0 && cy1 > cy0) dest = [cx0, cy0, cx1, cy1];
  }
  let ub = [x0, y0, x1, y1];
  if (dest) ub = [Math.min(ub[0], dest[0]), Math.min(ub[1], dest[1]), Math.max(ub[2], dest[2]), Math.max(ub[3], dest[3])];
  const before = cropCanvas(L.cv, ub[0], ub[1], ub[2] - ub[0], ub[3] - ub[1]);
  pasteReplace(before.getContext('2d'), p.src, x0 - ub[0], y0 - ub[1]);
  if (img && dest) L.ctx.drawImage(img, dx, dy);
  pushEntry({ t: 'px', layer: L, box: ub, img: before });
  invalidate(); updateThumb(L);
}
function deleteSelection() {
  const p = S.pend;
  if (!p || p.type !== 'sel') return;
  if (p.paste) { cancelPending(); return; }
  S.pend = null; S.pdrag = null; clearPendingUI(); applyCursor();
  commitSelection(p, true); updateUndoButtons(); requestRender();
}

/* ---------- orezanie ---------- */
function startCrop() {
  if (S.stroke || S.pdrag) return;
  commitPending();
  const [W, H] = docSize();
  setTool('select');
  setPend({ type: 'crop', box: [W * 0.1, H * 0.1, W * 0.9, H * 0.9] });
}
function applyCrop() {
  const p = S.pend; if (!p || p.type !== 'crop') return;
  const [W, H] = docSize();
  let [l, t, r, b] = p.box;
  l = Math.max(0, Math.round(l)); t = Math.max(0, Math.round(t)); r = Math.min(W, Math.round(r)); b = Math.min(H, Math.round(b));
  S.pend = null; S.pdrag = null; clearPendingUI(); updateUndoButtons();
  if (r - l < 1 || b - t < 1) { requestRender(); return; }
  if (l === 0 && t === 0 && r === W && b === H) { requestRender(); toast(T('t.cropFull')); return; }
  const st = captureState(true);
  for (const L of S.layers) L.cv = cropCanvas(L.cv, l, t, r - l, b - t);
  pushEntry(st); S.fit = true; S.comp = null; layoutView(); invalidate(); rebuildLayersUI();
  toast(T('t.cropped', r - l, b - t));
}

/* ---------- text ---------- */
const fontCss = px => (S.text.italic ? 'italic ' : '') + (S.text.bold ? 'bold ' : '') + px + 'px ' + fontFamilyCss(S.text.family);
const fontFamilyCss = k => { const f = FONTS.find(x => x[0] === k); return f ? f[1] : 'sans-serif'; };
let _mctx = null;
const mctx = () => _mctx || (_mctx = mkCanvas(1, 1).getContext('2d'));

function layoutText(text, width) {
  const g = mctx(), px = S.text.px;
  g.font = fontCss(px);
  let asc = px * 0.9, desc = px * 0.25;
  const m = g.measureText('Mg');
  if (m.fontBoundingBoxAscent) { asc = m.fontBoundingBoxAscent; desc = m.fontBoundingBoxDescent; }
  const lh = Math.max(1, Math.floor((asc + desc) * 1.04));
  width = Math.max(4, width);
  const len = s => s ? g.measureText(s).width : 0;
  const wrap = (para, pos) => {
    if (!para) return [[pos, pos]];
    const out = []; let start = 0, cur = '', i = 0;
    for (const tok of para.match(/\s+|\S+/g)) {
      if (/^\s/.test(tok)) { cur += tok; i += tok.length; continue; }
      if (cur.trim() && len(cur + tok) > width) { out.push([start, i]); start = i; cur = ''; }
      if (len(cur + tok) <= width) { cur += tok; i += tok.length; }
      else for (const ch of tok) {
        if (cur && len(cur + ch) > width) { out.push([start, i]); start = i; cur = ''; }
        cur += ch; i += ch.length;
      }
    }
    out.push([start, i]);
    return out.map(([a, b]) => [pos + a, pos + b]);
  };
  const lines = []; let pos = 0;
  for (const para of text.split('\n')) { wrap(para, pos).forEach(([s, e]) => lines.push({ s, e })); pos += para.length + 1; }
  for (const ln of lines) {
    ln.str = text.slice(ln.s, ln.e).replace(/ +$/, ''); ln.w = len(ln.str);
    ln.x = S.text.align === 'center' ? (width - ln.w) / 2 : S.text.align === 'right' ? width - ln.w : 0;
  }
  return { lines, lh, asc, desc, height: lines.length * lh };
}
function textLayoutPending(p) {
  const ta = document.getElementById('ta');
  if (ta.value !== p.text) ta.value = p.text;
  let [l, t, r, b] = p.box;
  if (r - l < MIN_TEXT_W) r = l + MIN_TEXT_W;
  const lay = layoutText(p.text, r - l - 2 * PAD), need = lay.height + 2 * PAD;
  b = t + Math.max(p.h0 || (b - t), need);
  p.box = [l, t, r, b]; p.lay = lay;
}
function syncTextArea(p) {
  const ta = document.getElementById('ta'), [l, t, r, b] = p.box, s = S.scale, [sx, sy] = toCanvas(l, t), lay = p.lay;
  ta.style.display = 'block';
  Object.assign(ta.style, {
    left: sx + 'px', top: sy + 'px', width: (r - l) * s + 'px', height: (b - t) * s + 'px',
    padding: PAD * s + 'px', fontSize: S.text.px * s + 'px', lineHeight: lay.lh * s + 'px',
    fontFamily: fontFamilyCss(S.text.family), fontWeight: S.text.bold ? '700' : '400', fontStyle: S.text.italic ? 'italic' : 'normal',
    textDecoration: S.text.underline ? 'underline' : 'none', textAlign: S.text.align, color: css(S.color),
  });
}
function hideTextArea() { const ta = document.getElementById('ta'); if (ta && ta.style.display !== 'none') { ta.style.display = 'none'; ta.blur(); } }
function drawTextMask(lay, w, h) {
  const cv = mkCanvas(w, h), g = cv.getContext('2d'), px = S.text.px;
  g.font = fontCss(px); g.fillStyle = '#fff'; g.textBaseline = 'alphabetic';
  const half = (lay.lh - (lay.asc + lay.desc)) / 2, th = Math.max(1, Math.round(px / 16));
  lay.lines.forEach((ln, k) => {
    if (!ln.str.trim()) return;
    const y0 = PAD + k * lay.lh, base = y0 + half + lay.asc;
    g.fillText(ln.str, PAD + ln.x, base);
    if (S.text.underline) g.fillRect(PAD + ln.x, base + Math.max(1, Math.round(px / 14)), ln.w, th);
  });
  return cv;
}
function commitText(p) {
  if (!p.text.trim()) return;
  textLayoutPending(p);
  const [l, t, r, b] = p.box, w = Math.max(1, Math.round(r - l)), h = Math.max(1, Math.round(b - t));
  const ox = Math.round(l), oy = Math.round(t), L = p.layer, W = L.cv.width, H = L.cv.height;
  const cx0 = Math.max(0, ox), cy0 = Math.max(0, oy), cx1 = Math.min(W, ox + w), cy1 = Math.min(H, oy + h);
  if (cx1 <= cx0 || cy1 <= cy0) return;
  const full = drawTextMask(p.lay, w, h), mask = cropCanvas(full, cx0 - ox, cy0 - oy, cx1 - cx0, cy1 - cy0);
  paintMask(L, mask, cx0, cy0, S.color, false, 1);
}
function textRelease(s, x, y) {
  const [W, H] = docSize(), [x0, y0] = s.start;
  if (!inside(x0, y0)) { requestRender(); return; }
  let l, t, r, b;
  if (Math.abs(x - x0) * S.scale < 6 && Math.abs(y - y0) * S.scale < 6) { l = x0; t = y0; r = l + Math.max(200, S.text.px * 10); b = t + 1; }
  else { l = Math.min(x0, x); r = Math.max(x0, x); t = Math.min(y0, y); b = Math.max(y0, y); }
  l = Math.max(0, l); t = Math.max(0, t); r = Math.min(W, r); b = Math.min(H, b);
  if (r - l < MIN_TEXT_W) { l = Math.max(0, Math.min(l, W - MIN_TEXT_W)); r = l + MIN_TEXT_W; }
  ensureActiveVisible();
  const ta = document.getElementById('ta'); ta.value = '';
  setPend({ type: 'text', layer: curLayer(), text: '', box: [l, t, r, Math.max(b, t + 1)], h0: Math.max(b - t, 1) });
  updateHint('hint.text');
  setTimeout(() => ta.focus(), 0);
}
function textChanged() {
  const t = S.text;
  S.settings.text = Object.assign({}, t); saveSettings();
  updateOptions(); refreshPending();
}

/* ---------- schránka ---------- */
async function clipboardSetImage(cv) {
  try { if (navigator.clipboard && window.ClipboardItem) await navigator.clipboard.write([new ClipboardItem({ 'image/png': await toBlob(cv) })]); } catch (e) { }
}
async function getClipboardImage() {
  try {
    if (navigator.clipboard && navigator.clipboard.read) {
      for (const it of await navigator.clipboard.read()) {
        const ty = it.types.find(x => x.startsWith('image/'));
        if (ty) return await blobToCanvas(await it.getType(ty));
      }
    }
  } catch (e) { }
  return S.clip ? cloneCanvas(S.clip) : null;
}
function doCopy(cut = false) {
  if (S.stroke || S.pdrag) return;
  if (S.pend && S.pend.type === 'text') { const ta = document.getElementById('ta'); ta.focus(); document.execCommand(cut ? 'cut' : 'copy'); return; }
  if (S.pend && S.pend.type !== 'sel') commitPending();
  let img;
  if (S.pend) {
    const [l, t, r, b] = S.pend.box, w = Math.max(1, Math.round(r - l)), h = Math.max(1, Math.round(b - t));
    img = cloneCanvas(S.pend.img);
    if (img.width !== w || img.height !== h) { const n = mkCanvas(w, h); n.getContext('2d').drawImage(S.pend.img, 0, 0, w, h); img = n; }
  } else {
    if (cut) { toast(T('t.selFirst')); return; }
    const bb = alphaBBox(curLayer().cv);
    if (!bb) { toast(T('t.layerEmpty')); return; }
    img = cropCanvas(curLayer().cv, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]);
  }
  S.clip = img; clipboardSetImage(img);
  if (cut) deleteSelection();
  toast(T(cut ? 't.cutDone' : 't.copied', img.width, img.height));
}
async function doPaste(newLayer = false) {
  if (S.stroke || S.pdrag) return;
  if (!newLayer && S.pend && S.pend.type === 'text') {
    try { const tx = await navigator.clipboard.readText(); const ta = document.getElementById('ta'); ta.focus(); document.execCommand('insertText', false, tx); } catch (e) { }
    return;
  }
  const img = await getClipboardImage();
  if (!img) { toast(T('t.noClip')); return; }
  pasteImage(img, newLayer);
}
function pasteImage(img, newLayer) {
  commitPending();
  if (newLayer) addLayer();
  const [Wd, Hd] = docSize();
  let note = '';
  if (img.width > Wd || img.height > Hd) {
    const k = Math.min(Wd / img.width, Hd / img.height), n = mkCanvas(Math.max(1, Math.floor(img.width * k)), Math.max(1, Math.floor(img.height * k)));
    const g = n.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(img, 0, 0, n.width, n.height); img = n; note = T('t.shrunk');
  }
  const w = img.width, h = img.height, [cw, ch] = viewSize(), [vx0, vy0] = toDoc(0, 0), [vx1, vy1] = toDoc(cw, ch);
  const cx = (Math.max(0, vx0) + Math.min(Wd, vx1)) / 2, cy = (Math.max(0, vy0) + Math.min(Hd, vy1)) / 2;
  const x = clamp(Math.round(cx - w / 2), 0, Wd - w), y = clamp(Math.round(cy - h / 2), 0, Hd - h);
  setTool('select'); ensureActiveVisible();
  const L = curLayer(), box = [x, y, x + w, y + h];
  setPend({ type: 'sel', layer: L, img, src: cropCanvas(L.cv, x, y, w, h), box0: box, box: box.slice(), poly: [[0, 0], [1, 0], [1, 1], [0, 1]], rot: 0, paste: true });
  updateHint('hint.paste'); toast(T('t.pasted', w, h, note));
}
async function onPasteEvent(e) {
  const t = e.target;
  if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA')) return;
  const items = e.clipboardData ? [...e.clipboardData.items] : [];
  const it = items.find(i => i.type.startsWith('image/'));
  if (it) { e.preventDefault(); pasteImage(await blobToCanvas(it.getAsFile()), e.shiftKey); }
  else if (S.clip) { e.preventDefault(); pasteImage(cloneCanvas(S.clip), false); }
}

/* ---------- klávesnica (tablet s klávesnicou) ---------- */
function onKeyDown(e) {
  const tg = e.target, typing = tg && (tg.tagName === 'INPUT' || tg.tagName === 'TEXTAREA' || tg.tagName === 'SELECT');
  const ctrl = e.ctrlKey || e.metaKey, k = e.key;
  if (tg && tg.id === 'ta') {
    if (k === 'Escape') { e.preventDefault(); cancelPending(); }
    else if (k === 'Enter' && ctrl) { e.preventDefault(); commitPending(); }
    return;
  }
  if (typing) return;
  const kl = k.toLowerCase();
  if (k === ' ') { S.spaceDown = true; e.preventDefault(); return; }
  if (ctrl) {
    if (kl === 'z' && !e.shiftKey) doUndo(); else if (kl === 'y' || (kl === 'z' && e.shiftKey)) doRedo();
    else if (kl === 's') { e.shiftKey ? saveAs() : save(); }
    else if (kl === 'o') openFileDialog(); else if (kl === 'n') newDrawing();
    else if (kl === 'j') duplicateLayer(); else if (kl === 'x') doCopy(true); else if (kl === 'c') doCopy();
    else if (kl === 'a') selectAll(); else if (kl === '0') zoomFit(); else if (kl === '1') zoomTo(1);
    else if (k === '+' || k === '=') zoomBy(1.25); else if (k === '-') zoomBy(0.8);
    else return;
    e.preventDefault(); return;
  }
  if (k === 'Escape') cancelPending();
  else if (k === 'Enter') confirmPending();
  else if (k === 'Delete') deleteSelection();
  else if (k === '[') setSize(S.size - Math.max(2, Math.round(S.size * 0.12)));
  else if (k === ']') setSize(S.size + Math.max(2, Math.round(S.size * 0.12)));
  else { const t = TOOLS.find(x => x[1].toLowerCase() === kl); if (t) setTool(t[0]); }
}
function onKeyUp(e) { if (e.key === ' ') S.spaceDown = false; }
