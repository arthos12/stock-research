const C = "zhixing-v1";
const ASSETS = ["./", "./index.html", "./manifest.json", "./assets/zhixing-icon.svg", "./assets/zhixing-logo-h-light.svg", "./assets/zhixing-logo-h-dark.svg"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(C).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(clients.claim());
});
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    caches.match(e.request).then(hit => hit || fetch(e.request).then(r => {
      const copy = r.clone();
      caches.open(C).then(c => c.put(e.request, copy));
      return r;
    }).catch(() => caches.match("./index.html")))
  );
});
