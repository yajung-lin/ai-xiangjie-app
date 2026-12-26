// 網頁版（iPhone「加入主畫面」）的離線快取。Android App 不會用到這個檔案。
// 做法：同網站的檔案先上網拿最新的，拿到就順手存一份；沒網路時改用存好的那份。
// 只處理本網站的 GET；連到 Claude API（api.anthropic.com）的要求完全不經過這裡、也不會被存下來。
const CACHE = 'ai-xiangjie-web-v1';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'katex/katex.min.css', 'katex/katex.min.js', 'icons/apple-touch-icon.png', 'icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('ai-xiangjie-web-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  e.respondWith(fetch(req).then(res => {
    if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
    return res;
  }).catch(() => caches.match(req, { ignoreSearch: true })
    .then(hit => hit || (req.mode === 'navigate' ? caches.match('index.html') : Response.error()))));
});
