'use strict';
/* Crayon (Android/PWA) – šablóny na vyfarbovanie (port z templates.py) */

function ellipsePts(cx, cy, rx, ry, deg = 0, n = 72) {
  const a = deg * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), pts = [];
  for (let i = 0; i < n; i++) {
    const t = 2 * Math.PI * i / n, x = rx * Math.cos(t), y = ry * Math.sin(t);
    pts.push([cx + x * ca - y * sa, cy + x * sa + y * ca]);
  }
  return pts;
}

class Pen {
  constructor(W, H, ss) {
    this.W = W; this.H = H;
    const k = Math.min(W / 1000, H / 700) * 0.94;
    this.k = k * ss;
    this.ox = (W * ss - 1000 * this.k) / 2;
    this.oy = (H * ss - 700 * this.k) / 2;
    this.cv = mkCanvas(W * ss, H * ss);
    this.d = this.cv.getContext('2d');
    this.d.fillStyle = '#fff';
    this.d.fillRect(0, 0, this.cv.width, this.cv.height);
    this.lw = Math.max(2, Math.round(7 * this.k));
  }
  P(x, y) { return [this.ox + x * this.k, this.oy + y * this.k]; }
  _path(tp, closed) {
    const d = this.d; d.beginPath();
    tp.forEach((p, i) => i ? d.lineTo(p[0], p[1]) : d.moveTo(p[0], p[1]));
    if (closed) d.closePath();
  }
  _stroke(tp, closed) {
    const d = this.d;
    d.strokeStyle = '#000'; d.lineWidth = this.lw; d.lineJoin = 'round'; d.lineCap = 'round';
    this._path(tp, closed); d.stroke();
  }
  poly(pts, fill = true) {
    const tp = pts.map(p => this.P(p[0], p[1]));
    if (fill) { this.d.fillStyle = '#fff'; this._path(tp, true); this.d.fill(); }
    this._stroke(tp, true);
  }
  line(pts) { this._stroke(pts.map(p => this.P(p[0], p[1])), false); }
  curve(pts) { this.line(smoothPoints(pts, 3)); }
  ellipse(cx, cy, rx, ry, deg = 0) { this.poly(ellipsePts(cx, cy, rx, ry, deg)); }
  circle(cx, cy, r) { this.ellipse(cx, cy, r, r); }
  dot(cx, cy, r) {
    const [x, y] = this.P(cx, cy), d = this.d;
    d.fillStyle = '#000'; d.beginPath(); d.arc(x, y, r * this.k, 0, 2 * Math.PI); d.fill();
  }
  blob(circles) {
    const h = this.lw / 2, d = this.d;
    d.fillStyle = '#000';
    for (const [cx, cy, r] of circles) { const [x, y] = this.P(cx, cy); d.beginPath(); d.arc(x, y, Math.max(0, r * this.k + h), 0, 2 * Math.PI); d.fill(); }
    d.fillStyle = '#fff';
    for (const [cx, cy, r] of circles) { const [x, y] = this.P(cx, cy); d.beginPath(); d.arc(x, y, Math.max(0, r * this.k - h), 0, 2 * Math.PI); d.fill(); }
  }
  star(cx, cy, r) { this.poly(starPoints(cx - r, cy - r, cx + r, cy + r).slice(0, -1)); }
  arc(cx, cy, rx, ry, a0, a1, n = 36) {
    const pts = [];
    for (let i = 0; i <= n; i++) {
      const t = (a0 + (a1 - a0) * i / n) * Math.PI / 180;
      pts.push([cx + rx * Math.cos(t), cy + ry * Math.sin(t)]);
    }
    this.line(pts);
  }
  rays(cx, cy, r0, r1, n = 12) {
    for (let i = 0; i < n; i++) {
      const a = 2 * Math.PI * i / n;
      this.line([[cx + r0 * Math.cos(a), cy + r0 * Math.sin(a)], [cx + r1 * Math.cos(a), cy + r1 * Math.sin(a)]]);
    }
  }
  result() {
    const out = mkCanvas(this.W, this.H), g = out.getContext('2d');
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
    g.drawImage(this.cv, 0, 0, this.W, this.H);
    const id = g.getImageData(0, 0, this.W, this.H), d = id.data;
    for (let i = 0; i < d.length; i += 4) { d[i + 3] = 255 - d[i]; d[i] = d[i + 1] = d[i + 2] = 0; }
    g.putImageData(id, 0, 0);
    return out;
  }
}

function tplDom(p) {
  p.circle(850, 130, 60);
  p.rays(850, 130, 88, 122);
  p.blob([[170, 150, 40], [232, 120, 52], [300, 142, 44], [245, 172, 44]]);
  p.line([[30, 590], [970, 590]]);
  p.poly([[770, 430], [822, 430], [822, 590], [770, 590]]);
  p.blob([[796, 330, 86], [738, 392, 56], [854, 392, 56]]);
  p.circle(770, 318, 13);
  p.circle(826, 372, 13);
  p.poly([[540, 120], [602, 120], [602, 270], [540, 270]]);
  p.poly([[260, 300], [640, 300], [640, 590], [260, 590]]);
  p.poly([[215, 305], [450, 128], [685, 305]]);
  p.circle(450, 232, 40);
  p.line([[450, 192], [450, 272]]);
  p.line([[410, 232], [490, 232]]);
  p.poly([[402, 440], [498, 440], [498, 590], [402, 590]]);
  p.dot(474, 520, 9);
  for (const cx of [330, 570]) {
    p.poly([[cx - 42, 370], [cx + 42, 370], [cx + 42, 452], [cx - 42, 452]]);
    p.line([[cx, 370], [cx, 452]]);
    p.line([[cx - 42, 411], [cx + 42, 411]]);
  }
  p.poly([[402, 590], [498, 590], [570, 680], [330, 680]]);
}

function tplMotyl(p) {
  for (const sx of [1, -1]) {
    const X = x => sx === 1 ? x : 1000 - x;
    p.poly(ellipsePts(385, 450, 125, 88, -25).map(([x, y]) => [X(x), y]));
    p.circle(X(385), 455, 34);
  }
  for (const sx of [1, -1]) {
    const X = x => sx === 1 ? x : 1000 - x;
    p.poly(ellipsePts(340, 270, 182, 118, 28).map(([x, y]) => [X(x), y]));
    p.circle(X(320), 255, 54);
    p.circle(X(320), 255, 24);
  }
  p.ellipse(500, 340, 26, 152);
  p.circle(500, 182, 36);
  for (const sx of [1, -1]) {
    const X = x => sx === 1 ? x : 1000 - x;
    p.curve([[X(488), 152], [X(462), 100], [X(420), 78]]);
    p.circle(X(412), 74, 12);
  }
  p.dot(488, 180, 6);
  p.dot(512, 180, 6);
  for (const [x, y, r] of [[130, 130, 38], [875, 150, 30], [150, 580, 28], [860, 585, 38]]) p.star(x, y, r);
}

function flower(p, cx, cy, s, ground, petals = 8) {
  const w = 12 * s;
  p.poly([[cx - w, cy], [cx + w, cy], [cx + w, ground], [cx - w, ground]]);
  const my = (cy + ground) / 2;
  p.ellipse(cx - 85 * s, my + 10 * s, 80 * s, 26 * s, 28);
  p.ellipse(cx + 85 * s, my - 30 * s, 80 * s, 26 * s, -28);
  for (let i = 0; i < petals; i++) {
    const a = 2 * Math.PI * i / petals, d = 100 * s;
    p.ellipse(cx + d * Math.cos(a), cy + d * Math.sin(a), 62 * s, 38 * s, a * 180 / Math.PI);
  }
  p.circle(cx, cy, 66 * s);
}
function tplKvetina(p) {
  p.circle(140, 120, 55);
  p.rays(140, 120, 80, 112, 10);
  p.blob([[820, 130, 40], [880, 105, 52], [940, 135, 40], [885, 155, 40]]);
  p.line([[30, 640], [970, 640]]);
  flower(p, 215, 470, 0.42, 640, 7);
  flower(p, 800, 440, 0.48, 640, 7);
  flower(p, 500, 250, 1.0, 640, 8);
  for (const x of [80, 330, 650, 930]) {
    p.curve([[x - 20, 640], [x - 8, 600], [x, 570]]);
    p.curve([[x + 20, 640], [x + 8, 600], [x, 570]]);
  }
}

function tplRybka(p) {
  p.poly([[380, 215], [450, 112], [570, 205]]);
  p.poly([[430, 500], [485, 575], [550, 495]]);
  p.poly([[680, 350], [880, 205], [835, 350], [880, 495]]);
  p.ellipse(470, 350, 250, 160);
  p.circle(320, 310, 36);
  p.dot(322, 310, 15);
  p.arc(285, 388, 34, 20, 30, 150);
  p.arc(440, 350, 66, 138, 118, 242);
  for (const [x, y] of [[500, 290], [500, 400], [580, 345], [420, 440]]) p.arc(x + 25, y, 38, 38, 110, 250);
  p.circle(190, 230, 28);
  p.circle(140, 150, 18);
  p.circle(240, 125, 13);
  p.blob([[90, 650, 55], [170, 660, 45], [830, 650, 65], [920, 660, 50]]);
  for (const [x, top] of [[300, 400], [680, 450]]) {
    const pts = [], pts2 = [];
    for (let y = 640; y > top; y -= 10) pts.push([x + 22 * Math.sin((640 - y) / 28), y]);
    p.line(pts);
    for (let y = 640; y > top + 40; y -= 10) pts2.push([x + 40 + 22 * Math.sin((640 - y) / 28 + 1), y]);
    p.line(pts2);
  }
}

function tplRaketa(p) {
  for (const sx of [1, -1]) {
    const X = x => sx === 1 ? x : 1000 - x;
    p.poly([[X(395), 390], [X(295), 480], [X(295), 590], [X(395), 510]]);
  }
  const left = [], right = [];
  for (let y = 60; y <= 300; y += 10) {
    const w = 112 * Math.pow(1 - (300 - y) / 240, 0.7);
    left.push([500 - w, y]); right.push([500 + w, y]);
  }
  p.poly(left.concat([[388, 520], [612, 520]], right.reverse()));
  p.poly([[440, 520], [560, 520], [582, 575], [418, 575]]);
  p.poly([[450, 575], [500, 685], [550, 575]]);
  p.poly([[478, 575], [500, 635], [522, 575]]);
  p.circle(500, 275, 62);
  p.circle(500, 275, 38);
  p.line([[389, 400], [611, 400]]);
  p.line([[389, 450], [611, 450]]);
  for (const [x, y, r] of [[140, 130, 34], [860, 230, 28], [190, 360, 22], [820, 90, 24], [880, 500, 32]]) p.star(x, y, r);
  p.circle(165, 560, 60);
  p.circle(145, 545, 14);
  p.circle(190, 585, 10);
  p.circle(850, 360, 42);
}

function crenelPts(x0, x1, top, bottom, n, mwGap = 0.55, depth = 24) {
  const total = x1 - x0, mw = total / (n + (n - 1) * mwGap), gap = mw * mwGap;
  const pts = [[x0, bottom], [x0, top]];
  for (let i = 0; i < n; i++) {
    const xs = x0 + i * (mw + gap);
    pts.push([xs, top], [xs + mw, top]);
    if (i < n - 1) pts.push([xs + mw, top + depth], [xs + mw + gap, top + depth], [xs + mw + gap, top]);
  }
  pts.push([x1, top], [x1, bottom]);
  return pts;
}
function archPts(cx, top, bottom, halfW, steps = 18) {
  const cy = top + halfW, pts = [[cx - halfW, bottom], [cx - halfW, cy]];
  for (let i = 1; i < steps; i++) {
    const t = Math.PI + Math.PI * i / steps;
    pts.push([cx + halfW * Math.cos(t), cy + halfW * Math.sin(t)]);
  }
  pts.push([cx + halfW, cy], [cx + halfW, bottom]);
  return pts;
}

function tplHrad(p) {
  const ground = 620;
  p.circle(100, 105, 44);
  p.rays(100, 105, 66, 94, 12);
  p.blob([[860, 215, 30], [905, 195, 40], [950, 220, 30], [905, 235, 30]]);
  p.line([[30, ground], [970, ground]]);
  p.poly(crenelPts(392, 608, 205, ground, 5, 0.55, 26));
  p.line([[392, 262], [608, 262]]);
  for (const cx of [452, 548]) p.poly(archPts(cx, 290, 380, 20));
  p.line([[500, 205], [500, 108]]);
  p.poly([[500, 108], [572, 130], [500, 152]]);
  p.poly(crenelPts(258, 742, 405, ground, 11, 0.55, 22));
  for (const y of [480, 545]) { p.line([[262, y], [440, y]]); p.line([[560, y], [738, y]]); }
  for (const x of [320, 385]) p.line([[x, 480], [x, 545]]);
  for (const x of [350, 415]) p.line([[x, 545], [x, ground]]);
  for (const x of [615, 680]) p.line([[x, 480], [x, 545]]);
  for (const x of [585, 650]) p.line([[x, 545], [x, ground]]);
  p.poly(archPts(500, 468, ground, 56));
  for (const x of [468, 500, 532]) p.line([[x, 524], [x, ground]]);
  for (const y of [556, 590]) p.line([[446, y], [554, y]]);
  p.poly([[446, ground], [554, ground], [606, 692], [394, 692]]);
  p.line([[500, ground], [500, 692]]);
  for (const sx of [1, -1]) {
    const X = x => sx === 1 ? x : 1000 - x;
    p.poly([[X(158), 320], [X(282), 320], [X(282), ground], [X(158), ground]]);
    p.line([[X(158), 372], [X(282), 372]]);
    p.poly([[X(138), 322], [X(220), 168], [X(302), 322]]);
    p.poly([[X(204), 430], [X(236), 430], [X(236), 500], [X(204), 500]]);
    p.poly([[X(204), 540], [X(236), 540], [X(236), 600], [X(204), 600]]);
  }
  for (const x0 of [220, 780]) {
    p.line([[x0, 168], [x0, 96]]);
    p.poly([[x0, 96], [x0 + 62, 116], [x0, 136]]);
  }
  for (const tx of [70, 930]) {
    p.poly([[tx - 9, 560], [tx + 9, 560], [tx + 9, ground], [tx - 9, ground]]);
    p.blob([[tx, 515, 38], [tx - 26, 548, 28], [tx + 26, 548, 28]]);
  }
}

function stadiumPts(x0, y0, x1, y1, n = 18) {
  const r = (y1 - y0) / 2, cy = (y0 + y1) / 2, pts = [];
  for (let i = 0; i <= n; i++) { const a = -Math.PI / 2 + Math.PI * i / n; pts.push([x1 - r + r * Math.cos(a), cy + r * Math.sin(a)]); }
  for (let i = 0; i <= n; i++) { const a = Math.PI / 2 + Math.PI * i / n; pts.push([x0 + r + r * Math.cos(a), cy + r * Math.sin(a)]); }
  return pts;
}
function beamPts(a, b, wa, wb) {
  const [ax, ay] = a, [bx, by] = b, d = Math.hypot(bx - ax, by - ay) || 1;
  const nx = -(by - ay) / d, ny = (bx - ax) / d;
  return [[ax + nx * wa, ay + ny * wa], [bx + nx * wb, by + ny * wb], [bx - nx * wb, by - ny * wb], [ax - nx * wa, ay - ny * wa]];
}
function onBeam(a, b, wa, wb, t, side) {
  const [ax, ay] = a, [bx, by] = b, d = Math.hypot(bx - ax, by - ay) || 1;
  const nx = -(by - ay) / d, ny = (bx - ax) / d, w = (wa + (wb - wa) * t) * side;
  return [ax + (bx - ax) * t + nx * w, ay + (by - ay) * t + ny * w];
}

function tplBager(p) {
  const dx = -30;
  const poly = pts => p.poly(pts.map(([x, y]) => [x + dx, y]));
  const line = pts => p.line(pts.map(([x, y]) => [x + dx, y]));
  const circ = (x, y, r) => p.circle(x + dx, y, r);
  const pin = (x, y, r = 13) => { p.circle(x + dx, y, r); p.dot(x + dx, y, r * 0.38); };
  const ground = 620;
  p.circle(110, 105, 46);
  p.rays(110, 105, 68, 98, 12);
  p.blob([[330, 125, 34], [380, 100, 46], [436, 124, 36], [386, 146, 36]]);
  p.blob([[855, 95, 26], [898, 78, 36], [944, 98, 26], [900, 114, 26]]);
  p.line([[30, ground], [970, ground]]);
  const mound = [];
  for (let i = 0; i <= 40; i++) mound.push([700 + 270 * i / 40, ground - 96 * Math.pow(Math.sin(Math.PI * i / 40), 1.3)]);
  p.poly(mound);
  p.circle(800, 560, 11); p.circle(868, 578, 9); p.circle(745, 596, 8); p.circle(620, 604, 11); p.circle(582, 610, 7);
  poly(stadiumPts(115, 500, 510, 618));
  for (const cx of [174, 451]) { circ(cx, 559, 33); pin(cx, 559, 33); }
  for (const cx of [254, 312, 370]) circ(cx, 586, 14);
  for (const cx of [254, 312, 370]) p.dot(cx + dx, 586, 4);
  poly([[138, 466], [548, 466], [548, 502], [138, 502]]);
  line([[138, 484], [548, 484]]);
  poly([[138, 466], [138, 392], [150, 356], [178, 336], [330, 336], [330, 466]]);
  for (const y of [372, 400, 428]) line([[172, y], [296, y]]);
  poly([[182, 336], [198, 336], [198, 290], [182, 290]]);
  poly([[176, 290], [204, 290], [204, 278], [176, 278]]);
  poly([[330, 466], [330, 304], [350, 262], [478, 262], [498, 304], [498, 466]]);
  poly([[350, 306], [364, 278], [466, 278], [480, 306], [480, 394], [350, 394]]);
  line([[414, 278], [414, 394]]);
  poly([[334, 250], [494, 250], [494, 264], [334, 264]]);
  poly([[398, 236], [430, 236], [430, 250], [398, 250]]);
  p.dot(414 + dx, 424, 8);
  line([[350, 440], [480, 440]]);
  const boom1 = [[486, 446], [650, 250], 30, 22], boom2 = [[650, 250], [800, 216], 22, 17], arm = [[800, 216], [908, 452], 20, 14];
  const cylinder = (a, b, wBody = 8, wRod = 4.5, split = 0.5) => {
    const m = [a[0] + (b[0] - a[0]) * split, a[1] + (b[1] - a[1]) * split];
    poly(beamPts(a, m, wBody, wBody));
    poly(beamPts(m, b, wRod, wRod));
  };
  const c0 = [524, 458], c1 = onBeam(...boom1, 0.5, 1.0);
  cylinder(c0, c1, 9, 5, 0.52);
  poly(beamPts(...boom1));
  poly(beamPts(...boom2));
  pin(650, 250, 22);
  pin(486, 446, 17);
  pin(c0[0], c0[1], 9);
  pin(c1[0], c1[1], 8);
  poly(beamPts(...arm));
  pin(800, 216, 17);
  const d0 = onBeam(...boom1, 0.88, -1.0), d1 = onBeam(...arm, 0.2, -1.0);
  cylinder(d0, d1, 8, 4.5, 0.5);
  pin(d0[0], d0[1], 8);
  pin(d1[0], d1[1], 8);
  const e0 = onBeam(...arm, 0.42, -1.0), e1 = [878, 452];
  cylinder(e0, e1, 7, 4, 0.5);
  pin(e0[0], e0[1], 7);
  poly([[874, 446], [908, 430], [990, 492], [982, 522], [964, 546], [912, 552], [880, 518], [868, 480]]);
  for (const t of [[990, 492, 1006, 498, 986, 508], [986, 508, 1002, 516, 982, 524], [982, 524, 996, 534, 974, 538]]) {
    poly([[t[0], t[1]], [t[2], t[3]], [t[4], t[5]]]);
  }
  pin(908, 452, 13);
  pin(870, 452, 8);
  p.dot(560, 604, 5);
  p.dot(530, 612, 4);
}

const TEMPLATES = [
  ['dom', 'Domček', tplDom], ['motyl', 'Motýľ', tplMotyl], ['kvetina', 'Kvetinky', tplKvetina],
  ['rybka', 'Rybka', tplRybka], ['raketa', 'Raketa', tplRaketa], ['hrad', 'Stredoveký hrad', tplHrad],
  ['bager', 'Bager', tplBager],
];

/* čierne čiary šablóny na priehľadnom podklade (canvas W × H) */
function renderTemplate(key, W, H, ss = 2) {
  const t = TEMPLATES.find(x => x[0] === key);
  const pen = new Pen(W, H, ss);
  t[2](pen);
  return pen.result();
}
