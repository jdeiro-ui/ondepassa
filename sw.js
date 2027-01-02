// Abre o app sem internet. Sempre tenta a rede primeiro, para nunca prender numa versão antiga.
// Só guarda arquivos deste site: nada do Simkl, do TMDB, do OMDb ou da conta Google passa por aqui.
const CACHE = "ondepassa-1", BASE = ["./", "manifest.webmanifest", "fonts/schibsted-grotesk.woff2", "icons/192.png"];
addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE)).then(() => skipWaiting())));
addEventListener("activate", e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => k.startsWith("ondepassa-") && k !== CACHE).map(k => caches.delete(k)))).then(() => clients.claim())));
addEventListener("fetch", e => {
  const u = new URL(e.request.url); if (e.request.method !== "GET" || u.origin !== location.origin || !u.href.startsWith(registration.scope)) return;
  const key = e.request.mode === "navigate" ? registration.scope : e.request;
  const net = fetch(e.request.mode === "navigate" ? new Request(u, { cache: "no-cache" }) : e.request).then(async r => { if (r.ok) await (await caches.open(CACHE)).put(key, r.clone()); return r; });
  const slow = new Promise((_, no) => setTimeout(no, 5000));
  e.waitUntil(net.catch(() => {}));
  e.respondWith(Promise.race([net, slow]).catch(async () => (await caches.match(key, { ignoreSearch: true })) || net));
});
