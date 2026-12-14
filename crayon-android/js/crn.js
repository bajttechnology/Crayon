'use strict';
/* Crayon (Android/PWA) – formát projektu .crn (ZIP: meta.json + PNG vrstvy), kompatibilný s Windows verziou */

const CRN_MAGIC = 'crayon-kresba', PSTK_MAGIC = 'pastelka-kresba', CRN_VERZIA = 3;

const CRC_T = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
function crc32(u8) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < u8.length; i++) c = CRC_T[(c ^ u8[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}

function zipStore(files) {
  const enc = new TextEncoder(), parts = [], cds = [];
  let off = 0;
  for (const f of files) {
    const nm = enc.encode(f.name), crc = crc32(f.data), h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true);
    h.setUint16(8, 0, true); h.setUint16(10, 0, true); h.setUint16(12, 0x21, true);
    h.setUint32(14, crc, true); h.setUint32(18, f.data.length, true); h.setUint32(22, f.data.length, true);
    h.setUint16(26, nm.length, true); h.setUint16(28, 0, true);
    parts.push(new Uint8Array(h.buffer), nm, f.data);
    cds.push({ nm, crc, size: f.data.length, off });
    off += 30 + nm.length + f.data.length;
  }
  let cdSize = 0;
  for (const c of cds) {
    const h = new DataView(new ArrayBuffer(46));
    h.setUint32(0, 0x02014b50, true); h.setUint16(4, 20, true); h.setUint16(6, 20, true); h.setUint16(8, 0x0800, true);
    h.setUint16(10, 0, true); h.setUint16(12, 0, true); h.setUint16(14, 0x21, true);
    h.setUint32(16, c.crc, true); h.setUint32(20, c.size, true); h.setUint32(24, c.size, true);
    h.setUint16(28, c.nm.length, true); h.setUint32(42, c.off, true);
    parts.push(new Uint8Array(h.buffer), c.nm);
    cdSize += 46 + c.nm.length;
  }
  const e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, cds.length, true); e.setUint16(10, cds.length, true);
  e.setUint32(12, cdSize, true); e.setUint32(16, off, true);
  parts.push(new Uint8Array(e.buffer));
  return new Blob(parts, { type: 'application/octet-stream' });
}

function readZip(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(buf), dec = new TextDecoder();
  let e = -1;
  for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) { if (dv.getUint32(i, true) === 0x06054b50) { e = i; break; } }
  if (e < 0) throw new Error('ZIP');
  const n = dv.getUint16(e + 10, true); let p = dv.getUint32(e + 16, true);
  const map = {};
  for (let i = 0; i < n; i++) {
    if (dv.getUint32(p, true) !== 0x02014b50) throw new Error('ZIP');
    const comp = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
    const nl = dv.getUint16(p + 28, true), el = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), lo = dv.getUint32(p + 42, true);
    map[dec.decode(u8.subarray(p + 46, p + 46 + nl))] = { comp, csize, lo };
    p += 46 + nl + el + cl;
  }
  return {
    has: n => n in map,
    async get(name) {
      const f = map[name]; if (!f) throw new Error('chýba ' + name);
      const nl = dv.getUint16(f.lo + 26, true), el = dv.getUint16(f.lo + 28, true), s = f.lo + 30 + nl + el;
      const raw = u8.subarray(s, s + f.csize);
      if (f.comp === 0) return raw;
      const ds = new DecompressionStream('deflate-raw');
      return new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(ds)).arrayBuffer());
    },
  };
}

async function blobToCanvas(blob) {
  const bmp = await createImageBitmap(blob);
  const c = mkCanvas(bmp.width, bmp.height);
  c.getContext('2d').drawImage(bmp, 0, 0);
  if (bmp.close) bmp.close();
  return c;
}

async function saveCrnBlob(layers, active) {
  const flat = composeLayers(layers, true);
  const thumb = mkCanvas(1, 1);
  const k = Math.min(1, 256 / Math.max(flat.width, flat.height));
  thumb.width = Math.max(1, Math.round(flat.width * k)); thumb.height = Math.max(1, Math.round(flat.height * k));
  const tg = thumb.getContext('2d'); tg.imageSmoothingQuality = 'high'; tg.drawImage(flat, 0, 0, thumb.width, thumb.height);
  const u8 = async cv => new Uint8Array(await (await toBlob(cv)).arrayBuffer());
  const meta = {
    format: CRN_MAGIC, verzia: CRN_VERZIA, aplikacia: 'Crayon ' + APP_VERSION + ' (Android)',
    sirka: layers[0].cv.width, vyska: layers[0].cv.height, aktivna: active | 0,
    vrstvy: layers.map((L, i) => ({ nazov: L.name, viditelna: !!L.visible, viditelnost: +L.opacity, subor: 'vrstva_' + i + '.png' })),
  };
  const files = [
    { name: 'meta.json', data: new TextEncoder().encode(JSON.stringify(meta, null, 2)) },
    { name: 'kresba.png', data: await u8(flat) },
    { name: 'nahlad.png', data: await u8(thumb) },
  ];
  for (let i = 0; i < layers.length; i++) files.push({ name: 'vrstva_' + i + '.png', data: await u8(layers[i].cv) });
  return zipStore(files);
}

/* -> {layers, active} */
async function loadCrn(buf) {
  const z = readZip(buf);
  const meta = JSON.parse(new TextDecoder().decode(await z.get('meta.json')));
  if (meta.format !== CRN_MAGIC && meta.format !== PSTK_MAGIC) throw new Error('Not a Crayon project');
  const defs = meta.vrstvy;
  if (defs && defs.length) {
    const layers = [];
    for (let i = 0; i < defs.length; i++) {
      const v = defs[i], cv = await blobToCanvas(new Blob([await z.get(v.subor)], { type: 'image/png' }));
      layers.push(new Layer(v.nazov || 'Vrstva ' + (i + 1), cv, v.viditelna !== false, clamp(parseFloat(v.viditelnost ?? 1), 0, 1)));
    }
    const w = layers[0].cv.width, h = layers[0].cv.height;
    for (const L of layers) {
      if (L.cv.width !== w || L.cv.height !== h) { const f = mkCanvas(w, h); f.getContext('2d').drawImage(L.cv, 0, 0); L.cv = f; }
    }
    return { layers, active: clamp(parseInt(meta.aktivna ?? layers.length - 1), 0, layers.length - 1) };
  }
  const img = await blobToCanvas(new Blob([await z.get('kresba.png')], { type: 'image/png' }));
  const bg = mkCanvas(img.width, img.height), g = bg.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, img.width, img.height); g.drawImage(img, 0, 0);
  return { layers: [new Layer('Pozadie', bg)], active: 0 };
}
