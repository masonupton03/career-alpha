// CareerAlpha service worker. Everything is network-first: the saved copy is
// used only when the network fails or is too slow, so data is never stale
// while a connection works. scripts/build_site.py fills in the two values.
const VERSION = "__VERSION__";
const FILES = __FILES__;

const PREFIX = "careeralpha-";
const EARLIER_PREFIX = "financeradar-"; // the project's earlier name
const SHELL = `${PREFIX}shell-${VERSION}`;
const DATA = `${PREFIX}data-v1`;
const DATA_FILES = ["data/history.csv", "data/status.json"];
const TIMEOUT_MS = 8000;

const absolute = (path) => new URL(path, self.registration.scope).href;
const isData = (url) => DATA_FILES.some((f) => url === absolute(f));

self.addEventListener("install", (event) => {
  event.waitUntil((async () => {
    const shell = await caches.open(SHELL);
    await shell.addAll(FILES.map((f) => new Request(absolute(f), { cache: "reload" })));
    // Save the data too, so the first visit already works offline.
    const data = await caches.open(DATA);
    await Promise.allSettled(DATA_FILES.map((f) => data.add(new Request(absolute(f), { cache: "reload" }))));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    // Only this app's old caches: other sites can share the same origin.
    for (const name of await caches.keys()) {
      const ours = name.startsWith(PREFIX) || name.startsWith(EARLIER_PREFIX);
      if (ours && name !== SHELL && name !== DATA) await caches.delete(name);
    }
    await self.clients.claim();
  })());
});

async function markSaved(response) {
  const headers = new Headers(response.headers);
  headers.set("x-careeralpha-saved", "1");
  return new Response(await response.blob(), { status: response.status, statusText: response.statusText, headers });
}

async function networkFirst(event, url, cacheName) {
  const cache = await caches.open(cacheName);
  const saved = await cache.match(url);
  const network = fetch(url, { cache: "no-cache", credentials: "same-origin" }).then(async (response) => {
    if (response.ok) await cache.put(url, response.clone());
    return response;
  });
  event.waitUntil(network.catch(() => {}));
  if (!saved) return network;
  const slow = new Promise((resolve) => setTimeout(resolve, TIMEOUT_MS, null));
  try {
    const response = await Promise.race([network, slow]);
    if (response && response.ok) return response;
  } catch {
    // Offline: fall through to the saved copy.
  }
  return cacheName === DATA ? markSaved(saved) : saved;
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET" || !request.url.startsWith(self.registration.scope)) return;
  const parsed = new URL(request.url);
  parsed.search = "";
  parsed.hash = "";
  let url = parsed.href;
  if (url === self.registration.scope) url = absolute("index.html");
  event.respondWith(networkFirst(event, url, isData(url) ? DATA : SHELL));
});
