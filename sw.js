/* Time for Kids 학습 앱 서비스 워커
   - 앱 껍데기와 정적 파일(쪽 이미지·음원·데이터)은 캐시에서 먼저 꺼낸다.
   - Supabase·LanguageTool·CDN 처럼 다른 곳으로 가는 요청은 건드리지 않는다. */
var TFK_CACHE = 'tfk-app-v23';
var TFK_CORE = [
  './',
  'index.html',
  'css/style.css',
  'js/config.js',
  'js/app.js',
  'data/issues.json',
  'manifest.webmanifest',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/icon-512-maskable.png',
  'apple-touch-icon.png',
  'favicon.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(TFK_CACHE).then(function (cache) {
      return cache.addAll(TFK_CORE);
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k.indexOf('tfk-app-') === 0 && k !== TFK_CACHE) return caches.delete(k);
        return null;
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return; /* Supabase, LanguageTool, CDN 등 */

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(TFK_CACHE).then(function (c) { c.put('index.html', copy); });
        return res;
      }).catch(function () {
        return caches.match('index.html');
      })
    );
    return;
  }

  event.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.status === 200 && res.type === 'basic') {
          var copy = res.clone();
          caches.open(TFK_CACHE).then(function (c) { c.put(req, copy); });
        }
        return res;
      });
    })
  );
});
