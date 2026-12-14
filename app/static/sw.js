// Çevrimdışı açılış için statik varlıkları önbelleğe alır.
// API yanıtları bilinçli olarak önbelleğe alınmaz: her zaman taze veri gelsin.

const CACHE = "karbon-v3";
const ASSETS = [
  "/",
  "/static/style.css?v=3",
  "/static/app.js?v=5",
  "/static/manifest.webmanifest",
  "/static/icons/icon-192.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;

  const url = new URL(request.url);
  if (url.pathname.startsWith("/api/")) return; // API önbelleğe girmez

  // Sayfa gezinmesi: önce ağ, olmazsa önbellekteki iskelet
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match("/")));
    return;
  }

  // Statik varlıklar: önce önbellek, yoksa ağ
  event.respondWith(
    caches.match(request).then((hit) => hit || fetch(request))
  );
});
