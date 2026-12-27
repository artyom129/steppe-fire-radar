/* Keeps the radar usable with no signal: the page itself, the last data and the map tiles already seen. */
const SHELL = "sfr-shell-__BUILD__", DATA = "sfr-data", TILES = "sfr-tiles";
const FILES = __FILES__;
const TILE_LIMIT = 1500, WAIT_MS = 8000, FIRST_MS = 60000;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => c.addAll(FILES.map((f) => new Request(f, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    for (const name of await caches.keys()) if (name.startsWith("sfr-shell-") && name !== SHELL) await caches.delete(name);
    await self.clients.claim();
  })());
});

/* Fresh when there is a network, the last copy when there is none. The page is told which one it got. */
async function fresh(req) {
  const cache = await caches.open(DATA), old = await cache.match(req);
  try {
    const res = await fetch(req, { signal: AbortSignal.timeout(old ? WAIT_MS : FIRST_MS) }); // with no copy to show instead, a slow answer is worth the wait
    if (res.ok) await cache.put(req, res.clone());
    return res;
  } catch (err) {
    if (!old) throw err;
    const headers = new Headers(old.headers);
    headers.set("x-from-device", "1");
    return new Response(old.body, { status: old.status, headers });
  }
}

/* The ground grid changes only with a release, so the copy on the device is the answer. */
async function keep(req) {
  const cache = await caches.open(DATA);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req).catch(() => null);
  if (!res) return (await cache.match(req, { ignoreSearch: true })) || Response.error(); // an older grid beats none
  if (res.ok) {
    const path = new URL(req.url).pathname;
    for (const old of await cache.keys()) if (new URL(old.url).pathname === path) await cache.delete(old);
    await cache.put(req, res.clone());
  }
  return res;
}

async function tile(req) {
  const cache = await caches.open(TILES);
  const hit = await cache.match(req);
  if (hit) return hit;
  const res = await fetch(req);
  if (res.ok) {
    await cache.put(req, res.clone());
    if (Math.random() < 0.02) {
      const keys = await cache.keys();
      for (const k of keys.slice(0, Math.max(0, keys.length - TILE_LIMIT))) await cache.delete(k);
    }
  }
  return res;
}

self.addEventListener("fetch", (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET") return;
  if (url.origin === location.origin) {
    if (url.pathname.startsWith("/api/offline/")) e.respondWith(keep(req));
    else if (url.pathname === "/api/check" || url.pathname === "/api/health") return; // about right now: never from a copy
    else if (url.pathname.startsWith("/api/")) e.respondWith(fresh(req));
    else if (req.mode === "navigate" && url.pathname === "/") e.respondWith(caches.match("/", { cacheName: SHELL }).then((r) => r || fetch(req)));
    else e.respondWith(caches.match(req, { cacheName: SHELL, ignoreSearch: true }) // the map library adds ?v= to its worker
      .then((r) => r || fetch(req)));
  } else if (url.hostname === "tiles.openfreemap.org") {
    e.respondWith(url.pathname === "/planet" ? fresh(req) : tile(req));
  }
});
