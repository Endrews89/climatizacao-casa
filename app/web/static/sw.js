// Necessário para o Chrome oferecer "Instalar app". Não guarda nada em cache:
// a tela sempre mostra o estado atual dos ares.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", e => e.respondWith(fetch(e.request)));
