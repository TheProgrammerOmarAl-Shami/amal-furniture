// يجعل الموقع يفتح دون إنترنت بعد أول زيارة.
// كل ملف يُحفظ مرة واحدة باسمه دون «?v=…»، فلا يكبر التخزين في هاتف الزائر مع التحديث التلقائي.
const C = "amal-v7";
const SKIP = /\/(bg|admin)\b|\.(mp4|mov|webm|zip|onnx|wasm|mjs)$/i; // ملفات كبيرة أو للوحة التحكم فقط
self.addEventListener("install", e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(["./", "index.html", "manifest.json", "icon-192.png"]))); });
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  const u = new URL(e.request.url);
  if (u.origin !== location.origin || SKIP.test(u.pathname)) return; // يمرّ مباشرة إلى الشبكة دون تخزين
  const key = u.origin + u.pathname; // نفس الملف بنفس المفتاح مهما تغيّر «?v=»
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok && r.type === "basic") { const cp = r.clone(); caches.open(C).then(c => c.put(key, cp)); }
    return r;
  }).catch(() => caches.match(key).then(m => m || caches.match(e.request, {ignoreSearch: true}))));
});
