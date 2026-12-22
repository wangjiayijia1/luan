// Service Worker - 潞安化工多单位价格看板 PWA
// v5 策略（针对性提速，同时保住"上传新版本要能看到"）：
//   HTML           : network-first + 1.6s 超时回落缓存（正常网络总是最新版，慢网不干等）
//   CSS/JS/图标字体 : stale-while-revalidate（先用缓存秒开，后台静默更新）
//   价格数据 JSON   : network-first + 2.6s 超时回落缓存（价格必须取最新，超时才用旧值并标记）

const CACHE_VERSION = 'th-priceboard-v5';
const OFFLINE_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './assets/luan-icon.png'
];
const DATA_RE = /(?:^|\/)(data[-A-Za-z0-9_]*\.json|price_history[-A-Za-z0-9_]*\.json)$/;
const STATIC_RE = /\.(?:css|js|png|jpe?g|webp|gif|ico|svg|woff2?|ttf)$/;

function putCache(req, res) {
  try {
    if (res && res.ok && res.type === 'basic') {
      const clone = res.clone();
      caches.open(CACHE_VERSION).then(c => c.put(req, clone)).catch(() => {});
    }
  } catch (e) {}
}

// 给网络请求加一个上限时间，超时返回 null（由调用方回落缓存），避免慢网一直转圈
function withTimeout(promise, ms) {
  return new Promise(resolve => {
    let done = false;
    const timer = setTimeout(() => { if (!done) { done = true; resolve(null); } }, ms);
    promise.then(v => { if (!done) { done = true; clearTimeout(timer); resolve(v); } },
                 () => { if (!done) { done = true; clearTimeout(timer); resolve(null); } });
  });
}

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_VERSION)
      .then(cache => Promise.allSettled(OFFLINE_ASSETS.map(url => cache.add(url))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE_VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // ---- 价格数据：网络优先，2.6s 超时回落缓存 ----
  if (DATA_RE.test(url.pathname)) {
    event.respondWith((async () => {
      const fresh = await withTimeout(fetch(req), 2600);
      if (fresh && fresh.ok) { putCache(req, fresh); return fresh; }
      const cached = await caches.match(req, { ignoreSearch: true });
      if (cached) {
        const headers = new Headers(cached.headers);
        headers.set('X-Served-From', 'cache');
        const body = await cached.blob();
        return new Response(body, { status: 200, headers });
      }
      return new Response('{"error":"offline"}', {
        status: 503, headers: { 'Content-Type': 'application/json' }
      });
    })());
    return;
  }

  // ---- 页面：网络优先，1.6s 超时回落缓存 ----
  const isHTML = req.mode === 'navigate' || /\.html$/.test(url.pathname) || url.pathname.endsWith('/');
  if (isHTML) {
    event.respondWith((async () => {
      const fresh = await withTimeout(fetch(req), 1600);
      if (fresh && fresh.ok) { putCache(req, fresh); return fresh; }
      const cached = await caches.match(req, { ignoreSearch: true });
      if (cached) return cached;
      return fresh || new Response('', { status: 504, statusText: 'offline' });
    })());
    return;
  }

  // ---- 静态资源：先用缓存秒开，后台静默更新 ----
  if (STATIC_RE.test(url.pathname)) {
    event.respondWith((async () => {
      const cached = await caches.match(req, { ignoreSearch: true });
      const network = fetch(req).then(res => { putCache(req, res); return res; });
      if (cached) {
        event.waitUntil(network.catch(() => {}));
        return cached;
      }
      const res = await network.catch(() => null);
      return res || new Response('', { status: 504, statusText: 'offline' });
    })());
    return;
  }
});

self.addEventListener('message', event => {
  if (event.data === 'SKIP_WAITING') self.skipWaiting();
});