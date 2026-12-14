const V = 'crayon-v1';
const FILES = ['./', 'index.html', 'style.css', 'manifest.webmanifest', 'js/i18n.js', 'js/gfx.js', 'js/templates.js',
  'js/crn.js', 'js/app.js', 'js/tools.js', 'js/ui.js', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(V).then(c => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).then(r => { const c = r.clone(); caches.open(V).then(ch => ch.put(e.request, c)); return r; })
    .catch(() => caches.match(e.request)));
});
