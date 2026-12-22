const VERSAO = "oficina-mec-nica-site-de-apresenta-o-4a386db7";
const ARQUIVOS = ["./", "index.html", "manifest.webmanifest", "icone.png"];
self.addEventListener("install", (e) => e.waitUntil(caches.open(VERSAO).then((c) => c.addAll(ARQUIVOS)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n !== VERSAO && n.startsWith(VERSAO.slice(0, -8))).map((n) => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => { if (e.request.method === "GET" && new URL(e.request.url).origin === location.origin) e.respondWith(caches.open(VERSAO).then((c) => c.match(e.request)).then((r) => r || fetch(e.request))); });
