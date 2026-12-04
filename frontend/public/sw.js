// ShiftLog Pro Service Worker v2 — Desktop PWA Support
// Never caches /api/* requests so live shift data and auth sessions stay real-time.

const CACHE_NAME = 'shiftlog-pro-static-v6';
const PRECACHE_ASSETS = [
  '/shiftlogbook/',
  '/shiftlogbook/boschtab_logo.png?v=3',
  '/shiftlogbook/pwa-192x192.png?v=4',
  '/shiftlogbook/pwa-512x512.png?v=4',
  '/shiftlogbook/bosch-logo.svg',
  '/shiftlogbook/manifest.webmanifest?v=4',
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((k) => k.startsWith('shiftlog-pro-') && k !== CACHE_NAME)
          .map((k) => caches.delete(k))
      )
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (
    url.pathname.startsWith('/shiftlogbook/api/') ||
    url.pathname === '/shiftlogbook/api' ||
    url.pathname.startsWith('/api/') ||
    url.pathname === '/api' ||
    url.pathname.endsWith('/manifest.webmanifest')
  ) {
    return;
  }

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).catch(() => caches.match('/shiftlogbook/'))
    );
    return;
  }

  if (
    url.pathname.startsWith('/shiftlogbook/assets/') ||
    url.pathname.startsWith('/assets/') ||
    url.pathname.endsWith('.png') ||
    url.pathname.endsWith('.svg')
  ) {
    event.respondWith(
      caches.match(req).then((cached) => {
        const networkFetch = fetch(req)
          .then((res) => {
            if (res && res.status === 200) {
              const copy = res.clone();
              caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
            }
            return res;
          })
          .catch(() => cached);
        return cached || networkFetch;
      })
    );
  }
});
