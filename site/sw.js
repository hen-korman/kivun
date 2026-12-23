// Offline support.
// - Page + search index: try the network first (max 3 s) so updates arrive on the next open; fall back to the saved copy.
// - Street files and libraries: answer from the saved copy at once, refresh it in the background.
// - Map tiles: saved as the user browses, so areas seen once work without signal.
// Network requests use cache: "no-cache" so the browser revalidates instead of reusing GitHub Pages' 10-minute HTTP cache.
const APP = "app-v5", TILES = "tiles-v2";
const FILES = ["./", "data/index.json", "vendor/leaflet.min.js", "vendor/leaflet.min.css",
  "manifest.webmanifest", "favicon.png", "icon-192.png", "apple-touch-icon.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(APP).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "no-cache" })))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== APP && k !== TILES).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// One cache key per file, whatever the query string; "index.html" and "./" are the same page.
function cacheKey(url) {
  let path = url.pathname;
  if (path.endsWith("/index.html")) path = path.slice(0, -"index.html".length);
  return url.origin + path;
}
function fromNetwork(c, key, req) {
  return fetch(req.url, { cache: "no-cache", credentials: "same-origin" }).then(res => {
    if (res.ok) c.put(key, res.clone());
    return res;
  });
}

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET") return;

  if (url.hostname.endsWith("tile.openstreetmap.fr") || url.hostname === "server.arcgisonline.com") {
    e.respondWith(caches.open(TILES).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const res = await fetch(e.request);
      if (res.ok) c.put(e.request, res.clone());
      return res;
    }));
    return;
  }
  if (url.origin !== location.origin) return;

  const key = cacheKey(url);
  const networkFirst = e.request.mode === "navigate" || key.endsWith("/") || key.endsWith("/data/index.json");
  e.respondWith(caches.open(APP).then(async c => {
    const hit = await c.match(key);
    const net = fromNetwork(c, key, e.request);
    if (networkFirst) {
      const timeout = new Promise(r => setTimeout(r, hit ? 3000 : 30000));
      const res = await Promise.race([net.catch(() => null), timeout]);
      if (res && res.ok) return res;
      if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
      return net;
    }
    if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
    return net;
  }));
});
