// Only the generic offline page belongs in Cache Storage. Never persist job or account responses.
const cacheName = "jobfinder-offline-v1";
const fallback = "/offline.html";

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(cacheName).then(cache => cache.add(new Request(fallback, {
    credentials: "omit", cache: "reload", redirect: "error",
  }))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(k => k.startsWith("jobfinder-offline-") && k !== cacheName)
    .map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (event) => {
  const req=event.request, url=new URL(req.url);
  if(req.mode!=="navigate" || req.method!=="GET" || url.origin!==self.location.origin ||
      /^\/(api|_next|health)(\/|$)/.test(url.pathname)) return;
  event.respondWith(fetch(req).catch(async () =>
    (await (await caches.open(cacheName)).match(fallback)) || Response.error()));
});
