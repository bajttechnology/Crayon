'use strict';
/* Crayon (Android/PWA) – grafické pomôcky bez stavu aplikácie (port z graphics.py) */

const MIN_ZOOM = 0.05, MAX_ZOOM = 32, MAX_SIZE = 400, DOT_R = 0.9;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

function mkCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
}
function cloneCanvas(c) { const n = mkCanvas(c.width, c.height); n.getContext('2d').drawImage(c, 0, 0); return n; }
function cropCanvas(c, x, y, w, h) {
  const n = mkCanvas(w, h);
  n.getContext('2d').drawImage(c, x, y, w, h, 0, 0, w, h);
  return n;
}
/* vloží obrázok so zámenou pôvodného obsahu (paste) */
function pasteReplace(g, img, x, y) { g.clearRect(x, y, img.width, img.height); g.drawImage(img, x, y); }

const css = c => 'rgb(' + (c[0] | 0) + ',' + (c[1] | 0) + ',' + (c[2] | 0) + ')';
const hexc = c => '#' + c.map(v => ('0' + (v | 0).toString(16)).slice(-2)).join('');
const rgbOf = h => { h = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(h.substr(i, 2), 16)); };
const blendC = (c, a, bg = 255) => c.map(v => Math.round(v * a + bg * (1 - a)));

function hsv2rgb(h, s, v) {
  const i = Math.floor(h * 6), f = h * 6 - i, p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
  const [r, g, b] = [[v, t, p], [q, v, p], [p, v, t], [p, q, v], [t, p, v], [v, p, q]][i % 6];
  return [Math.floor(r * 255), Math.floor(g * 255), Math.floor(b * 255)];
}

/* ---------- geometria ---------- */
function smoothPoints(pts, rounds = 2) {
  pts = pts.slice();
  for (let r = 0; r < rounds; r++) {
    if (pts.length < 3) break;
    const n = [pts[0]];
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      n.push([0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1], [0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1]);
    }
    n.push(pts[pts.length - 1]);
    pts = n;
  }
  return pts;
}
function starPoints(l, t, r, b) {
  const cx = (l + r) / 2, cy = (t + b) / 2, rx = (r - l) / 2, ry = (b - t) / 2, pts = [];
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + i * Math.PI / 5, k = i % 2 === 0 ? 1 : 0.42;
    pts.push([cx + rx * k * Math.cos(a), cy + ry * k * Math.sin(a)]);
  }
  pts.push(pts[0]);
  return pts;
}
function trianglePoints(l, t, r, b) { const mx = (l + r) / 2; return [[mx, t], [r, b], [l, b], [mx, t]]; }
function arcApex(p0, p1, k) {
  const [x0, y0] = p0, [x1, y1] = p1, dx = x1 - x0, dy = y1 - y0, c = Math.hypot(dx, dy);
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  if (c < 1e-6) return [mx, my];
  const h = clamp(k, -1, 1) * c / 2;
  return [mx - dy / c * h, my + dx / c * h];
}
function arcPoints(p0, p1, k = 1) {
  const [x0, y0] = p0, [x1, y1] = p1, dx = x1 - x0, dy = y1 - y0, c = Math.hypot(dx, dy);
  k = clamp(k, -1, 1);
  if (c < 1 || Math.abs(k) < 0.03) return [p0, p1];
  const nx = -dy / c, ny = dx / c, sgn = k > 0 ? 1 : -1, h = Math.abs(k) * c / 2;
  const R = (c * c / 4 + h * h) / (2 * h), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
  const cx = mx + sgn * nx * (h - R), cy = my + sgn * ny * (h - R);
  const aApex = Math.atan2(sgn * ny, sgn * nx), phi = Math.atan2(c / 2, R - h);
  const n = Math.floor(Math.min(240, Math.max(24, R * 2 * phi / 4)));
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = aApex - phi + 2 * phi * i / n;
    pts.push([cx + R * Math.cos(a), cy + R * Math.sin(a)]);
  }
  const d0 = (pts[0][0] - x0) ** 2 + (pts[0][1] - y0) ** 2, d1 = (pts[0][0] - x1) ** 2 + (pts[0][1] - y1) ** 2;
  if (d0 > d1) pts.reverse();
  pts[0] = [x0, y0];
  pts[pts.length - 1] = [x1, y1];
  return pts;
}
function segDist(px, py, ax, ay, bx, by) {
  const vx = bx - ax, vy = by - ay, L = vx * vx + vy * vy;
  const t = L === 0 ? 0 : clamp(((px - ax) * vx + (py - ay) * vy) / L, 0, 1);
  return Math.hypot(px - (ax + t * vx), py - (ay + t * vy));
}
function shapePoints(kind, p0, p1) {
  const [x0, y0] = p0, [x1, y1] = p1;
  if (kind === 'line') return [p0, p1];
  if (kind === 'curve') return arcPoints(p0, p1, 1);
  const l = Math.min(x0, x1), r = Math.max(x0, x1), t = Math.min(y0, y1), b = Math.max(y0, y1);
  if (kind === 'rect') return [[l, t], [r, t], [r, b], [l, b], [l, t]];
  if (kind === 'ellipse') {
    const cx = (l + r) / 2, cy = (t + b) / 2, rx = (r - l) / 2, ry = (b - t) / 2;
    const n = Math.floor(Math.min(360, Math.max(48, Math.max(rx, ry)))), out = [];
    for (let i = 0; i <= n; i++) out.push([cx + rx * Math.cos(2 * Math.PI * i / n), cy + ry * Math.sin(2 * Math.PI * i / n)]);
    return out;
  }
  if (kind === 'star') return starPoints(l, t, r, b);
  if (kind === 'triangle') return trianglePoints(l, t, r, b);
  return [p0, p1];
}

/* ---------- masky ťahov ---------- */
/* Vráti {cv, x, y}: maska (biela s alfou) len pre oblasť okolo ťahu. kind: 'line' | 'dots' */
function makeMask(W, H, kind, pts, width, filled = false) {
  if (!pts.length) return null;
  const pad = width / 2 + 8;
  let minx = 1e12, miny = 1e12, maxx = -1e12, maxy = -1e12;
  for (const p of pts) { if (p[0] < minx) minx = p[0]; if (p[0] > maxx) maxx = p[0]; if (p[1] < miny) miny = p[1]; if (p[1] > maxy) maxy = p[1]; }
  const x0 = Math.max(0, Math.floor(minx - pad)), y0 = Math.max(0, Math.floor(miny - pad));
  const x1 = Math.min(W, Math.ceil(maxx + pad)), y1 = Math.min(H, Math.ceil(maxy + pad));
  if (x1 <= x0 || y1 <= y0) return null;
  const cv = mkCanvas(x1 - x0, y1 - y0), g = cv.getContext('2d');
  g.translate(-x0, -y0);
  g.fillStyle = g.strokeStyle = '#fff';
  if (kind === 'dots') {
    const r = Math.max(DOT_R, DOT_R * (width / 2) / 25);
    g.beginPath();
    for (const p of pts) { g.moveTo(p[0] + r, p[1]); g.arc(p[0], p[1], r, 0, 2 * Math.PI); }
    g.fill();
  } else {
    g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = Math.max(1, width);
    if (filled && pts.length >= 3) {
      g.beginPath();
      pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
      g.closePath(); g.fill();
    }
    g.beginPath();
    if (pts.length === 1) { g.arc(pts[0][0], pts[0][1], width / 2, 0, 2 * Math.PI); g.fill(); }
    else { pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke(); }
  }
  return { cv, x: x0, y: y0 };
}

/* štetec: zjemnenie okrajov (Gaussovo rozmazanie) */
function blurMask(cv, sigma) {
  const out = mkCanvas(cv.width, cv.height), g = out.getContext('2d');
  if (!('filter' in g)) return cv;
  g.filter = 'blur(' + sigma + 'px)';
  g.drawImage(cv, 0, 0);
  return out;
}
/* pastelka: zrnitá textúra voskovky (maska × zrno) */
function grainMask(cv) {
  const w = cv.width, h = cv.height, sw = (w >> 1) + 2, sh = (h >> 1) + 2;
  const small = mkCanvas(sw, sh), sg = small.getContext('2d'), id = sg.createImageData(sw, sh), d = id.data;
  for (let i = 0; i < sw * sh; i++) {
    const u = Math.random() || 1e-9, v = Math.random();
    const val = clamp(128 + 70 * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v), 0, 255) | 0;
    d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = val; d[i * 4 + 3] = 255;
  }
  sg.putImageData(id, 0, 0);
  const big = mkCanvas(w, h), bg = big.getContext('2d');
  bg.imageSmoothingEnabled = true; bg.imageSmoothingQuality = 'high';
  bg.drawImage(small, 0, 0, w, h);
  const gd = bg.getImageData(0, 0, w, h).data;
  const g = cv.getContext('2d'), md = g.getImageData(0, 0, w, h), m = md.data, low = 70 / 255;
  for (let i = 0; i < w * h; i++) m[i * 4 + 3] = m[i * 4 + 3] * (gd[i * 4] > 92 ? 1 : low);
  g.putImageData(md, 0, 0);
  return cv;
}

/* ---------- vedro: vyplnenie oblasti ---------- */
/* ImageData (na bielom podklade) -> {cv, x, y} maska oblasti s mäkkými okrajmi, alebo null */
function floodMask(id, x, y, tol = 40) {
  const W = id.width, H = id.height, d = id.data, N = W * H;
  const i0 = (y * W + x) * 4, tr = d[i0], tg = d[i0 + 1], tb = d[i0 + 2];
  const dmax = new Uint8Array(N), m = new Uint8Array(N);
  for (let p = 0, q = 0; p < N; p++, q += 4) {
    const a = Math.abs(d[q] - tr), b = Math.abs(d[q + 1] - tg), c = Math.abs(d[q + 2] - tb);
    const v = a > b ? (a > c ? a : c) : (b > c ? b : c);
    dmax[p] = v; m[p] = v <= tol ? 1 : 0;
  }
  const fill = new Uint8Array(N), st = [x, y];
  let minX = W, minY = H, maxX = -1, maxY = -1;
  while (st.length) {
    const cy = st.pop(), cx = st.pop(), row = cy * W;
    if (!m[row + cx]) continue;
    let l = cx; while (l > 0 && m[row + l - 1]) l--;
    let r = cx; while (r < W - 1 && m[row + r + 1]) r++;
    for (let i = l; i <= r; i++) { m[row + i] = 0; fill[row + i] = 255; }
    if (l < minX) minX = l; if (r > maxX) maxX = r; if (cy < minY) minY = cy; if (cy > maxY) maxY = cy;
    for (const ny of [cy - 1, cy + 1]) {
      if (ny < 0 || ny >= H) continue;
      const nr = ny * W; let run = false;
      for (let i = l; i <= r; i++) {
        if (m[nr + i]) { if (!run) { st.push(i, ny); run = true; } } else run = false;
      }
    }
  }
  if (maxX < 0) return null;
  const x0 = Math.max(0, minX - 1), y0 = Math.max(0, minY - 1), x1 = Math.min(W - 1, maxX + 1), y1 = Math.min(H - 1, maxY + 1);
  const w = x1 - x0 + 1, h = y1 - y0 + 1, out = new ImageData(w, h), od = out.data;
  for (let yy = y0; yy <= y1; yy++) {
    for (let xx = x0; xx <= x1; xx++) {
      const p = yy * W + xx; let a = fill[p];
      if (!a) {
        let near = false;
        for (let dy = -1; dy <= 1 && !near; dy++) {
          const ny = yy + dy; if (ny < 0 || ny >= H) continue;
          for (let dx = -1; dx <= 1; dx++) {
            const nx = xx + dx; if (nx < 0 || nx >= W) continue;
            if (fill[ny * W + nx]) { near = true; break; }
          }
        }
        if (near) a = 255 - dmax[p];
      }
      const q = ((yy - y0) * w + (xx - x0)) * 4;
      od[q] = od[q + 1] = od[q + 2] = 255; od[q + 3] = a;
    }
  }
  const cv = mkCanvas(w, h);
  cv.getContext('2d').putImageData(out, 0, 0);
  return { cv, x: x0, y: y0 };
}

/* hranice nepriehľadných pixelov: [l,t,r,b] alebo null */
function alphaBBox(cv) {
  const w = cv.width, h = cv.height, d = cv.getContext('2d').getImageData(0, 0, w, h).data;
  let minX = w, minY = h, maxX = -1, maxY = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (d[(y * w + x) * 4 + 3]) { if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y; }
    }
  }
  return maxX < 0 ? null : [minX, minY, maxX + 1, maxY + 1];
}
function minAlpha(cv) {
  const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
  let m = 255;
  for (let i = 3; i < d.length; i += 4) { if (d[i] < m) { m = d[i]; if (m === 0) break; } }
  return m;
}
function hasTransparency(cv) { return minAlpha(cv) < 255; }
function toBlob(cv, type = 'image/png', q) {
  return new Promise((res, rej) => cv.toBlob(b => b ? res(b) : rej(new Error('toBlob')), type, q));
}
