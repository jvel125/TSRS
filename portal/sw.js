// Network-first: users always get the latest portal; cache is only an offline fallback.
const CACHE = 'tsrs-portal-v34';
const SHELL = ['/portal/', '/portal/manifest.json', '/portal/gages.css', '/portal/gage-data.js', '/portal/gage-sheet.js', '/portal/gages.js', '/portal/shop.css', '/portal/shop-data.js', '/portal/shop.js', '/portal/reference.css', '/portal/reference.js', '/portal/users.css', '/portal/users.js', '/portal/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL).catch(() => {})));
  self.skipWaiting();
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
  ).then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || !url.pathname.startsWith('/portal/')) return;
  e.respondWith(
    fetch(e.request).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); }
      return res;
    }).catch(() => caches.match(e.request).then(r => r || caches.match('/portal/')))
  );
});
