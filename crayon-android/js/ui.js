'use strict';
/* Crayon (Android/PWA) – rozhranie, dialógy, ponuka, inicializácia */

const ICONS = {
  select: '<ellipse cx="12" cy="10" rx="8" ry="5.5" stroke-dasharray="3 2.5"/><path d="M9 15c-1 2-1 4 1 5"/>',
  rectsel: '<rect x="4" y="5" width="16" height="14" stroke-dasharray="3 2.5"/>',
  pencil: '<path d="M4 20l1.5-4.5L17 4l3 3L8.5 18.5z"/><path d="M15 6l3 3"/>',
  brush: '<path d="M20 4c-5 2-9 6-10 10"/><path d="M10 14c-3 0-4 2-4 4 0 1-1 2-2 2 5 1 9 0 9-4"/>',
  crayon: '<path d="M14 3l7 7-10 10H4v-7z"/><path d="M12 5l7 7"/>',
  marker: '<path d="M5 19l3-1 9-9-3-3-9 9z"/><path d="M14 6l3 3"/><path d="M4 21h9"/>',
  fixka: '<rect x="9" y="2" width="6" height="12" rx="1.5" transform="rotate(35 12 8)"/><path d="M7 15l-2.5 5 5-2.5z"/>',
  spray: '<rect x="6" y="10" width="8" height="11" rx="2"/><path d="M8 10V7h4v3"/><circle cx="17" cy="7" r=".8"/><circle cx="19.5" cy="10" r=".8"/><circle cx="17" cy="12" r=".8"/><circle cx="20" cy="5" r=".8"/>',
  eraser: '<path d="M3 16l9-10 8 7-6 7H8z"/><path d="M9 11l8 7"/>',
  fill: '<path d="M5 11l7-7 7 7-7 7z"/><path d="M19 15c1 2 2 3 2 4a2 2 0 01-4 0c0-1 1-2 2-4z"/>',
  picker: '<path d="M20 4a2.5 2.5 0 00-3.5 0L14 6.5 17.5 10 20 7.5a2.5 2.5 0 000-3.5z"/><path d="M14 7L5 16v3h3l9-9"/>',
  line: '<path d="M5 19L19 5"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="5" r="2"/>',
  curve: '<path d="M4 17C8 5 16 5 20 17"/><circle cx="4" cy="17" r="1.6"/><circle cx="20" cy="17" r="1.6"/>',
  rect: '<rect x="4" y="6" width="16" height="12" rx="1.5"/>',
  triangle: '<path d="M12 4l9 16H3z"/>',
  ellipse: '<ellipse cx="12" cy="12" rx="9" ry="7"/>',
  star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  text: '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
  undo: '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 010 12h-3"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="1.5"/><path d="M16 8V5a1 1 0 00-1-1H5a1 1 0 00-1 1v10a1 1 0 001 1h3"/>',
  up: '<path d="M6 15l6-6 6 6"/>', down: '<path d="M6 9l6 6 6-6"/>',
  merge: '<path d="M12 4v9M8 10l4 4 4-4"/><path d="M5 20h14"/>',
  trash: '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  eyeoff: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" opacity=".5"/><path d="M4 20L20 4"/>',
  layers: '<path d="M12 4l9 5-9 5-9-5z"/><path d="M3 14l9 5 9-5"/>',
  hand: '<path d="M8 13V6a1.5 1.5 0 013 0v5M11 11V4.5a1.5 1.5 0 013 0V11M14 11V6a1.5 1.5 0 013 0v7M8 13l-1.5-2a1.5 1.5 0 00-2.4 1.8L8 19c1 1.5 2.5 2 4 2h1.5a5 5 0 005-5v-3"/>',
  check: '<path d="M5 12l5 5 9-10"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>',
  alignleft: '<path d="M4 6h16M4 10h10M4 14h16M4 18h10"/>', aligncenter: '<path d="M4 6h16M7 10h10M4 14h16M7 18h10"/>', alignright: '<path d="M4 6h16M10 10h10M4 14h16M10 18h10"/>',
  zoomin: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5M11 8v6M8 11h6"/>',
};
function icon(name, size = 22) {
  return '<svg class="ic" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + (ICONS[name] || '') + '</svg>';
}
function el(tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; }
const $ = id => document.getElementById(id);

/* ---------- dialógy ---------- */
function dialog({ title, body, buttons = [], width = 440, dismiss = true, onClose }) {
  const ov = el('div', 'overlay'), box = el('div', 'dialog');
  box.style.maxWidth = width + 'px';
  if (title) box.appendChild(el('h3', '', '')).textContent = title;
  const bd = el('div', 'dbody'); if (typeof body === 'string') bd.textContent = body; else if (body) bd.appendChild(body);
  box.appendChild(bd);
  const foot = el('div', 'dfoot');
  const close = () => { ov.remove(); if (onClose) onClose(); };
  buttons.forEach(b => {
    const btn = el('button', 'btn' + (b.primary ? ' primary' : ''));
    btn.textContent = b.text;
    btn.onclick = () => { if (b.fn && b.fn(close) === false) return; close(); };
    b.el = btn; foot.appendChild(btn);
  });
  box.appendChild(foot); ov.appendChild(box); $('modal-root').appendChild(ov);
  if (dismiss) ov.addEventListener('pointerdown', e => { if (e.target === ov) close(); });
  return { close, box, ov, buttons };
}
function askSave(name) {
  return new Promise(res => {
    let done = false; const fin = v => { if (!done) { done = true; res(v); } };
    const b = el('div'); b.appendChild(el('div', 'soft')).textContent = T('d.askBody');
    dialog({ title: T('d.askTitle', name), body: b, dismiss: false, onClose: () => fin('cancel'),
      buttons: [{ text: T('d.cancel') }, { text: T('d.dont'), fn: () => fin('discard') }, { text: T('d.save'), primary: true, fn: () => fin('save') }] });
  });
}
function confirmDialog(msg) {
  return new Promise(res => {
    let done = false; const fin = v => { if (!done) { done = true; res(v); } };
    const b = el('div'); b.style.whiteSpace = 'pre-line'; b.textContent = msg;
    dialog({ body: b, dismiss: false, onClose: () => fin(false), buttons: [{ text: T('d.no') }, { text: T('d.yes'), primary: true, fn: () => fin(true) }] });
  });
}
function saveAsDialog(name, fmt) {
  return new Promise(res => {
    let done = false; const fin = v => { if (!done) { done = true; res(v); } };
    const b = el('div');
    b.innerHTML = '<label class="fl"></label><input id="sa-name" class="field" type="text"><label class="fl" style="margin-top:12px"></label><select id="sa-fmt" class="field"></select>';
    const ls = b.querySelectorAll('label'); ls[0].textContent = T('d.fname'); ls[1].textContent = T('d.format');
    const sel = b.querySelector('select');
    [['crn', T('d.fmtCrn')], ['png', T('d.fmtPng')], ['jpg', T('d.fmtJpg')]].forEach(([v, t]) => { const o = el('option'); o.value = v; o.textContent = t; sel.appendChild(o); });
    sel.value = fmt; b.querySelector('input').value = safeFilename(dispName(name));
    dialog({ title: T('d.saveasTitle'), body: b, onClose: () => fin(null),
      buttons: [{ text: T('d.cancel') }, { text: T('d.save'), primary: true, fn: () => { fin({ name: b.querySelector('input').value || T('doc.mine'), fmt: sel.value }); } }] });
    setTimeout(() => b.querySelector('input').select(), 50);
  });
}
function templateDialog() {
  return new Promise(res => {
    let done = false; const fin = v => { if (!done) { done = true; res(v); } };
    const b = el('div'); b.appendChild(el('div', 'soft')).textContent = T('d.tplText');
    const grid = el('div', 'tplgrid'); b.appendChild(grid);
    let dlg;
    TEMPLATES.forEach(([key, label]) => {
      const card = el('button', 'tplcard'), c = mkCanvas(220, 154), g = c.getContext('2d');
      g.fillStyle = '#fff'; g.fillRect(0, 0, 220, 154); g.drawImage(renderTemplate(key, 440, 308, 1), 0, 0, 220, 154);
      card.appendChild(c); card.appendChild(el('span', '')).textContent = dispName(label);
      card.onclick = () => { fin(key); dlg.close(); };
      grid.appendChild(card);
    });
    dlg = dialog({ title: T('d.tplHead'), body: b, width: 760, onClose: () => fin(null), buttons: [{ text: T('d.close') }] });
  });
}
function resizeDialog() {
  commitPending();
  const [W0, H0] = docSize();
  let mode = 'pct';
  const b = el('div');
  b.innerHTML = '<div class="row"><span class="soft"></span><b></b></div>' +
    '<div class="seg"><button data-m="pct"></button><button data-m="px"></button></div>' +
    '<div id="rs-pct" class="row"><label></label><input class="field num" id="rs-p" value="100" inputmode="decimal"><span>%</span></div>' +
    '<div id="rs-px" style="display:none"><div class="row"><label id="rs-wl"></label><input class="field num" id="rs-w" inputmode="numeric"><span>px</span></div>' +
    '<div class="row"><label id="rs-hl"></label><input class="field num" id="rs-h" inputmode="numeric"><span>px</span></div>' +
    '<label class="chk"><input type="checkbox" id="rs-k" checked><span id="rs-kl"></span></label></div>' +
    '<div class="sep"></div><div class="soft" id="rs-wh" style="font-weight:700"></div>' +
    '<label class="chk"><input type="radio" name="rs-how" value="stretch" checked><span id="rs-s"></span></label>' +
    '<label class="chk"><input type="radio" name="rs-how" value="keep"><span id="rs-c"></span></label><div id="rs-info" class="info"></div>';
  const q = s => b.querySelector(s);
  q('.row .soft').textContent = T('d.curSize'); q('.row b').textContent = W0 + ' × ' + H0 + ' px';
  const segs = b.querySelectorAll('.seg button'); segs[0].textContent = T('d.pct'); segs[1].textContent = T('d.px');
  q('#rs-pct label').textContent = T('d.size'); q('#rs-wl').textContent = T('d.w'); q('#rs-hl').textContent = T('d.h');
  q('#rs-kl').textContent = T('d.keep'); q('#rs-wh').textContent = T('d.what'); q('#rs-s').textContent = T('d.stretch'); q('#rs-c').textContent = T('d.corner');
  q('#rs-w').value = W0; q('#rs-h').value = H0;
  const num = v => { const n = parseFloat(String(v).replace(',', '.')); return isNaN(n) ? null : n; };
  const target = () => {
    if (mode === 'pct') { const p = num(q('#rs-p').value); return p && p > 0 ? [Math.round(W0 * p / 100), Math.round(H0 * p / 100)] : null; }
    const w = num(q('#rs-w').value), h = num(q('#rs-h').value); return w && h ? [Math.round(w), Math.round(h)] : null;
  };
  const valid = t => t && t[0] >= 1 && t[1] >= 1 && t[0] <= MAX_SIDE && t[1] <= MAX_SIDE && t[0] * t[1] <= MAX_PIXELS;
  let dlg;
  const update = () => {
    const t = target(), ok = valid(t), info = q('#rs-info');
    info.textContent = ok ? T('d.newSize', t[0], t[1], (t[0] * t[1] / 1e6).toFixed(1)) : T('d.badSize', MAX_SIDE);
    info.classList.toggle('bad', !ok);
    if (dlg) dlg.buttons[1].el.disabled = !ok;
  };
  segs.forEach(s => s.onclick = () => {
    const t = target(); mode = s.dataset.m;
    segs.forEach(x => x.classList.toggle('on', x === s));
    q('#rs-pct').style.display = mode === 'pct' ? '' : 'none'; q('#rs-px').style.display = mode === 'px' ? '' : 'none';
    if (valid(t)) { if (mode === 'pct') q('#rs-p').value = (t[0] * 100 / W0).toFixed(1).replace(/\.0$/, ''); else { q('#rs-w').value = t[0]; q('#rs-h').value = t[1]; } }
    update();
  });
  segs[0].classList.add('on');
  q('#rs-p').oninput = update;
  q('#rs-w').oninput = () => { if (q('#rs-k').checked) { const w = num(q('#rs-w').value); if (w > 0) q('#rs-h').value = Math.round(w * H0 / W0); } update(); };
  q('#rs-h').oninput = () => { if (q('#rs-k').checked) { const h = num(q('#rs-h').value); if (h > 0) q('#rs-w').value = Math.round(h * W0 / H0); } update(); };
  dlg = dialog({ title: T('d.resizeTitle'), body: b, buttons: [{ text: T('d.cancel') }, { text: T('d.apply'), primary: true, fn: () => {
    const t = target(); if (!valid(t)) return false;
    applyResize(t[0], t[1], b.querySelector('input[name=rs-how]:checked').value === 'stretch');
  } }] });
  update();
}
function aboutDialog() {
  const b = el('div', 'about');
  b.innerHTML = '<img src="icons/icon-192.png" width="72" height="72" alt=""><h2></h2><div class="soft"></div><p></p>';
  b.querySelector('h2').textContent = APP_NAME; b.querySelector('.soft').textContent = T('d.version', APP_VERSION); b.querySelector('p').textContent = T('d.aboutText');
  dialog({ title: T('d.aboutTitle'), body: b, buttons: [{ text: T('d.close'), primary: true }] });
}

/* ---------- ponuka (šuplík) ---------- */
let installEvt = null;
function menuSections() {
  const sel = !!(S.pend && S.pend.type === 'sel');
  return [
    ['m.file', [['f.new', newDrawing], ['f.open', openFileDialog], ['f.save', save], ['f.saveas', saveAs],
      ['f.autosave', toggleAutosave, true, S.autosave]]],
    ['m.edit', [['e.undo', doUndo, !!(S.undo.length || S.pend)], ['e.redo', doRedo, !!(S.redo.length && !S.pend)],
      ['e.cut', () => doCopy(true), sel], ['e.copy', () => doCopy()], ['e.paste', () => doPaste()],
      ['e.pasteLayer', () => doPaste(true)], ['e.all', selectAll], ['e.delete', deleteSelection, sel]]],
    ['m.image', [['i.size', resizeDialog], ['i.crop', startCrop], ['i.tpl', openTemplates]]],
    ['m.view', [['v.in', () => zoomBy(1.25)], ['v.out', () => zoomBy(0.8)], ['v.fit', zoomFit], ['v.actual', () => zoomTo(1)],
      ['v.grid', toggleGrid, true, S.showGrid], ['v.dark', () => setTheme('dark'), true, S.mode === 'dark'],
      ['v.light', () => setTheme('light'), true, S.mode === 'light'],
      ['Slovenčina', () => setLang('sk'), true, LANG === 'sk', true], ['English', () => setLang('en'), true, LANG === 'en', true]]],
    ['m.help', [['h.about', aboutDialog]].concat(installEvt ? [['h.install', async () => { installEvt.prompt(); installEvt = null; }]] : [])],
  ];
}
function openMenu() {
  const ov = el('div', 'overlay left'), dr = el('div', 'drawer');
  const close = () => ov.remove();
  for (const [hk, items] of menuSections()) {
    dr.appendChild(el('div', 'mhead')).textContent = T(hk);
    for (const [k, fn, enabled = true, checked, raw] of items) {
      const b = el('button', 'mitem'); b.disabled = !enabled;
      b.innerHTML = '<span class="ck">' + (checked ? icon('check', 16) : '') + '</span><span></span>';
      b.lastChild.textContent = raw ? k : T(k);
      b.onclick = () => { close(); setTimeout(fn, 20); };
      dr.appendChild(b);
    }
  }
  ov.appendChild(dr); $('modal-root').appendChild(ov);
  ov.addEventListener('pointerdown', e => { if (e.target === ov) close(); });
}
function toggleAutosave() { S.autosave = !S.autosave; S.settings.autosave = S.autosave; saveSettings(); toast(T(S.autosave ? 't.autoOn' : 't.autoOff')); }
function toggleGrid() { S.showGrid = !S.showGrid; S.settings.grid = S.showGrid; saveSettings(); requestRender(); }
function setTheme(m) {
  S.mode = m; document.documentElement.dataset.theme = m; S.settings.mode = m; saveSettings();
  document.querySelector('meta[name=theme-color]').content = m === 'dark' ? '#323232' : '#f8f8f8'; requestRender();
}
function setLang(l) {
  LANG = l; S.settings.lang = l; saveSettings(); document.documentElement.lang = l;
  buildUI(); updateAll(); toast(T('t.lang'));
}

/* ---------- farby, veľkosť ---------- */
function setColor(c, remember = true) {
  S.color = c.slice(0, 3).map(v => v | 0);
  const h = hexc(S.color);
  document.querySelectorAll('.cur-color').forEach(e => e.style.background = h);
  const hl = $('hex-label'), rl = $('rgb-label');
  if (hl) hl.textContent = h.toUpperCase(); if (rl) rl.textContent = 'RGB  ' + S.color.join(', ');
  document.querySelectorAll('.swatch-p').forEach(e => e.classList.toggle('sel', e.dataset.h === h));
  const ci = $('colorin'); if (ci) ci.value = h;
  if (remember) { S.recent = S.recent.filter(x => x !== h); S.recent.unshift(h); S.recent.length = Math.min(S.recent.length, 12); refreshRecent(); }
  refreshPending();
}
function refreshRecent() {
  const f = $('recent'); if (!f) return;
  f.innerHTML = '';
  S.recent.forEach(h => { const b = el('button', 'swatch-p'); b.style.background = h; b.dataset.h = h; b.onclick = () => onSwatch(h); f.appendChild(b); });
}
function onSwatch(h) { setColor(rgbOf(h)); if (S.tool === 'eraser' || S.tool === 'picker') setTool('brush'); }
const sizeToT = s => Math.sqrt(Math.max(0, (s - 1) / (MAX_SIZE - 1)));
const tToSize = t => Math.round(1 + (MAX_SIZE - 1) * t * t);
function setSize(v) {
  S.size = clamp(Math.round(v), 1, MAX_SIZE);
  const sl = $('size-slider'), en = $('size-entry');
  if (sl) sl.value = sizeToT(S.size); if (en && document.activeElement !== en) en.value = S.size;
  refreshPending(); requestRender();
}

/* ---------- postavenie rozhrania ---------- */
function updateToolButtons() {
  document.querySelectorAll('#tools .tbtn').forEach(b => b.classList.toggle('sel', b.dataset.t === S.tool));
}
function updateOptions() {
  const o = $('optbar'); if (!o) return;
  o.innerHTML = '';
  const t = S.tool, key = TOOLS.find(x => x[0] === t)[1];
  const name = el('div', 'optname', icon(t, 20) + '<b></b>'); name.querySelector('b').textContent = T('tool.' + t) + '  (' + key + ')';
  o.appendChild(name);
  if (['fill', 'picker', 'select', 'rectsel'].includes(t)) return;
  o.appendChild(el('span', 'vsep'));
  if (t === 'text') {
    const sel = el('select', 'field fontsel');
    FONTS.forEach(([n]) => { const op = el('option'); op.value = n; op.textContent = n; sel.appendChild(op); });
    sel.value = S.text.family; sel.onchange = () => { S.text.family = sel.value; textChanged(); };
    o.appendChild(sel);
    const mk = (cls, html, tip, fn, on) => { const b = el('button', 'icon-btn' + (on ? ' on' : ''), html); b.title = tip; b.onclick = fn; return b; };
    o.appendChild(mk('', '<b>−</b>', T('o.smaller'), () => { S.text.px = clamp(S.text.px - Math.max(1, Math.round(S.text.px * 0.1)), MIN_PX, MAX_PX); textChanged(); }));
    const ne = el('input', 'field num'); ne.type = 'number'; ne.inputMode = 'numeric'; ne.value = S.text.px; ne.style.width = '64px';
    ne.onchange = () => { S.text.px = clamp(parseInt(ne.value) || S.text.px, MIN_PX, MAX_PX); textChanged(); };
    o.appendChild(ne);
    o.appendChild(mk('', '<b>+</b>', T('o.bigger'), () => { S.text.px = clamp(S.text.px + Math.max(1, Math.round(S.text.px * 0.1)), MIN_PX, MAX_PX); textChanged(); }));
    o.appendChild(el('span', 'soft', 'px'));
    o.appendChild(el('span', 'vsep'));
    o.appendChild(mk('', '<b>B</b>', T('o.bold'), () => { S.text.bold = !S.text.bold; textChanged(); }, S.text.bold));
    o.appendChild(mk('', '<i>I</i>', T('o.italic'), () => { S.text.italic = !S.text.italic; textChanged(); }, S.text.italic));
    o.appendChild(mk('', '<u>U</u>', T('o.underline'), () => { S.text.underline = !S.text.underline; textChanged(); }, S.text.underline));
    o.appendChild(el('span', 'vsep'));
    [['left', 'alignleft', 'o.left'], ['center', 'aligncenter', 'o.center'], ['right', 'alignright', 'o.right']].forEach(([a, ic, tk]) =>
      o.appendChild(mk('', icon(ic, 18), T(tk), () => { S.text.align = a; textChanged(); }, S.text.align === a)));
    return;
  }
  const box = el('div', 'sizebox');
  box.appendChild(el('span', 'soft')).textContent = SHAPES.includes(t) ? T('o.thick') : T('o.size');
  const sl = el('input'); sl.type = 'range'; sl.id = 'size-slider'; sl.min = 0; sl.max = 1; sl.step = 0.001; sl.value = sizeToT(S.size);
  sl.oninput = () => setSize(tToSize(parseFloat(sl.value)));
  const en = el('input', 'field num'); en.id = 'size-entry'; en.type = 'number'; en.inputMode = 'numeric'; en.value = S.size; en.style.width = '70px';
  en.onchange = () => { setSize(parseFloat(en.value) || S.size); en.value = S.size; };
  box.appendChild(sl); box.appendChild(en); box.appendChild(el('span', 'soft', 'px'));
  o.appendChild(box);
  if (['curve', 'rect', 'triangle', 'ellipse', 'star'].includes(t)) {
    const l = el('label', 'chk'); l.innerHTML = '<input type="checkbox"><span></span>';
    l.querySelector('span').textContent = T('o.fill'); const cb = l.querySelector('input'); cb.checked = S.filled;
    cb.onchange = () => { S.filled = cb.checked; refreshPending(); requestRender(); };
    o.appendChild(l);
  }
}
function updateActionBar() {
  const bar = $('actionbar'); if (!bar) return;
  bar.innerHTML = '';
  const p = S.pend;
  if (!p) { bar.style.display = 'none'; return; }
  bar.style.display = 'flex';
  const add = (ic, tip, fn, cls) => { const b = el('button', 'abtn ' + (cls || ''), icon(ic, 20) + '<span></span>'); b.lastChild.textContent = tip; b.onpointerdown = e => e.preventDefault(); b.onclick = fn; bar.appendChild(b); };
  add('check', T('a.ok'), confirmPending, 'ok');
  add('close', T('a.cancel'), cancelPending);
  if (p.type === 'sel') { add('copy', T('a.copy'), () => doCopy()); add('trash', T('a.del'), deleteSelection); }
}
function updateTouchButton() {
  const b = $('btn-touch'); if (!b) return;
  b.classList.toggle('on', S.touchMode === 'pan');
  b.title = S.touchMode === 'pan' ? T('p.touchPan') : T('p.touchDraw');
}
function showTab(k) {
  S.tab = k;
  ['layers', 'colors'].forEach(x => { $('tab-' + x).style.display = x === k ? '' : 'none'; $('tb-' + x).classList.toggle('sel', x === k); });
}

function buildUI() {
  /* horná lišta */
  const top = $('topbar'); top.innerHTML = '';
  const mb = el('button', 'icon-btn', icon('menu', 24)); mb.title = T('p.menu'); mb.onclick = openMenu; top.appendChild(mb);
  top.appendChild(el('img', 'logo')).src = 'icons/icon-192.png';
  top.appendChild(el('b', 'appname', APP_NAME));
  top.appendChild(el('span', 'sp'));
  const dl = el('span', 'soft'); dl.id = 'doclabel'; dl.style.cssText = 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;min-width:0'; top.appendChild(dl);
  const tb = el('button', 'icon-btn', icon('hand', 22)); tb.id = 'btn-touch'; tb.onclick = () => { S.touchMode = S.touchMode === 'draw' ? 'pan' : 'draw'; S.settings.touchMode = S.touchMode; saveSettings(); updateTouchButton(); }; top.appendChild(tb);
  const ub = el('button', 'icon-btn', icon('undo', 22)); ub.id = 'btn-undo'; ub.onclick = doUndo; top.appendChild(ub);
  const rb = el('button', 'icon-btn flip', icon('undo', 22)); rb.id = 'btn-redo'; rb.onclick = doRedo; top.appendChild(rb);
  const fg = el('button', 'swatch cur-color'); fg.title = T('p.color'); fg.onclick = () => $('colorin').click(); top.appendChild(fg);
  const pb = el('button', 'icon-btn', icon('layers', 22)); pb.title = T('p.panel'); pb.onclick = () => $('side').classList.toggle('hidden'); top.appendChild(pb);

  /* nástroje */
  const tools = $('tools'); tools.innerHTML = '';
  TOOL_GROUPS.forEach((grp, gi) => {
    if (gi) tools.appendChild(el('div', 'hsep'));
    grp.forEach(id => {
      const b = el('button', 'tbtn', icon(id, 24)); b.dataset.t = id; b.title = T('tool.' + id) + '  (' + TOOLS.find(x => x[0] === id)[1] + ')';
      b.onclick = () => setTool(id); tools.appendChild(b);
    });
  });

  /* pravý panel */
  const side = $('side'); side.innerHTML = '';
  const tabs = el('div', 'tabs');
  ['layers', 'colors'].forEach(k => { const b = el('button', 'tab'); b.id = 'tb-' + k; b.textContent = T('p.' + k); b.onclick = () => showTab(k); tabs.appendChild(b); });
  side.appendChild(tabs);
  const tl = el('div', 'tabbody'); tl.id = 'tab-layers';
  tl.innerHTML = '<div id="layer-list"></div><div class="lctrl"><div class="row"><span class="soft"></span><b id="opacity-label">100 %</b></div>' +
    '<input type="range" id="opacity-slider" min="5" max="100" value="100"><div class="lbtns"></div></div>';
  tl.querySelector('.soft').textContent = T('p.opacity');
  tl.querySelector('#opacity-slider').oninput = e => onOpacity(parseFloat(e.target.value));
  const lb = tl.querySelector('.lbtns');
  [['plus', 'l.new', addLayer], ['copy', 'l.dup', duplicateLayer], ['up', 'l.up', () => moveLayer(1)], ['down', 'l.down', () => moveLayer(-1)],
    ['merge', 'l.merge', mergeDown], ['trash', 'l.del', deleteLayer]].forEach(([ic, tk, fn]) => { const b = el('button', 'icon-btn', icon(ic, 22)); b.title = T(tk); b.onclick = fn; lb.appendChild(b); });
  side.appendChild(tl);
  const tc = el('div', 'tabbody'); tc.id = 'tab-colors';
  tc.innerHTML = '<div class="curcol"><button class="swatch big cur-color"></button><div><div id="hex-label" class="hex"></div><div id="rgb-label" class="soft"></div>' +
    '<button class="btn" id="custom-btn"></button></div></div><div class="soft sh"></div><div id="palette"></div><div class="soft sh"></div><div id="recent"></div>';
  tc.querySelector('.cur-color').onclick = () => $('colorin').click();
  tc.querySelector('#custom-btn').textContent = T('p.custom'); tc.querySelector('#custom-btn').onclick = () => $('colorin').click();
  const shs = tc.querySelectorAll('.sh'); shs[0].textContent = T('p.palette'); shs[1].textContent = T('p.recent');
  const pal = tc.querySelector('#palette');
  PALETTE.forEach(c => { const h = hexc(c), b = el('button', 'swatch-p'); b.style.background = h; b.dataset.h = h; b.onclick = () => onSwatch(h); pal.appendChild(b); });
  side.appendChild(tc);
  showTab(S.tab || 'layers');

  /* stavový riadok */
  const st = $('status'); st.innerHTML = '';
  const hint = el('span', 'hint'); hint.id = 'st-hint'; st.appendChild(hint);
  const z = el('div', 'zoombox');
  const zb = (txt, fn, cls) => { const b = el('button', 'zbtn ' + (cls || ''), txt); b.onclick = fn; return b; };
  z.appendChild(zb('Celé', zoomFit, 'wide')); z.lastChild.textContent = LANG === 'sk' ? 'Celé' : 'Fit';
  z.appendChild(zb('−', () => zoomBy(0.8)));
  const zs = el('input'); zs.type = 'range'; zs.id = 'zoom-slider'; zs.min = 0; zs.max = 1; zs.step = 0.001;
  zs.oninput = () => { let s = zoomFromT(parseFloat(zs.value)); if (Math.abs(s - 1) < 0.04) s = 1; zoomTo(s); };
  z.appendChild(zs); z.appendChild(zb('+', () => zoomBy(1.25)));
  const zl = el('span', 'soft'); zl.id = 'st-zoom'; zl.style.width = '48px'; z.appendChild(zl);
  const sz = el('span', 'soft'); sz.id = 'st-size'; z.appendChild(sz);
  st.appendChild(z);
}
function updateAll() {
  updateToolButtons(); updateOptions(); updateHint(); updateTouchButton(); rebuildLayersUI(); refreshRecent();
  setColor(S.color, false); updateStatus(); updateUndoButtons(); updateActionBar();
}

/* ---------- štart ---------- */
function init() {
  S.settings = loadSettings();
  const st = S.settings;
  LANG = st.lang || ((navigator.language || '').toLowerCase().startsWith('sk') ? 'sk' : 'en');
  document.documentElement.lang = LANG;
  S.mode = st.mode === 'light' ? 'light' : 'dark'; setTheme(S.mode);
  S.showGrid = st.grid !== false; S.autosave = st.autosave !== false; S.touchMode = st.touchMode === 'pan' ? 'pan' : 'draw';
  if (st.text) Object.assign(S.text, st.text);

  view = $('view'); vctx = view.getContext('2d'); work = $('work');
  const [w, h] = defaultDocSize();
  S.layers = [blankLayer('Pozadie', w, h, true)]; S.active = 0;
  buildUI();
  new ResizeObserver(onResize).observe(work);
  window.addEventListener('orientationchange', () => setTimeout(onResize, 200));
  onResize();
  initInput();

  const ta = $('ta');
  ta.addEventListener('input', () => { if (S.pend && S.pend.type === 'text') { S.pend.text = ta.value; requestRender(); } });
  $('colorin').addEventListener('input', e => { setColor(rgbOf(e.target.value)); if (S.tool === 'eraser' || S.tool === 'picker') setTool('brush'); });
  $('fileinput').addEventListener('change', e => { const f = e.target.files[0]; if (f) confirmDiscard().then(ok => ok && loadFile(f)); });
  window.addEventListener('dragover', e => e.preventDefault());
  window.addEventListener('drop', e => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) confirmDiscard().then(ok => ok && loadFile(f)); });
  document.addEventListener('keydown', onKeyDown); document.addEventListener('keyup', onKeyUp);
  document.addEventListener('paste', onPasteEvent);
  window.addEventListener('beforeunload', e => { if (S.dirty) { e.preventDefault(); e.returnValue = ''; } });
  window.addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvt = e; });
  if (window.innerWidth < 900) $('side').classList.add('hidden');

  setColor(S.color, false); setSize(S.size); setTool('brush'); updateAll(); updateDocLabel();
  setInterval(() => { if (S.pend && !S.pdrag) { S.antsOff = (S.antsOff + 1) % 14; requestRender(); } }, 60);
  setInterval(autosaveTick, AUTOSAVE_MS);
  setTimeout(offerRecovery, 1200);
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => { });
}
document.addEventListener('DOMContentLoaded', init);
