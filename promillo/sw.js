/* Service Worker: hält die App-Dateien für den Offline-Betrieb vor.
 * Die Daten selbst speichert Firebase offline zwischen; Anfragen an Firebase laufen hier nicht durch. */
const VERSION = "promillo-v10";
const DATEIEN = [
  "./", "./index.html", "./manifest.webmanifest", "./css/style.css",
  "./js/logik.js", "./js/lib/fflate.js", "./js/excel.js", "./js/app.js", "./js/firebase-config.js",
  "./vorlage/alkoholreiche_Tage.xlsx",
  "./icons/icon.svg", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png",
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(DATEIEN)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Netz zuerst (damit Änderungen, z. B. neue Zugangsdaten, sofort ankommen), ohne Netz aus dem Cache
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(
    fetch(e.request).then((antwort) => {
      if (antwort && antwort.ok) {
        const kopie = antwort.clone();
        caches.open(VERSION).then((c) => c.put(e.request, kopie));
      }
      return antwort;
    }).catch(() => caches.match(e.request, { ignoreSearch: true }))
  );
});
