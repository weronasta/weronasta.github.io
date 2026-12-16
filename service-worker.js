// The previous version of this site installed a caching service worker.
// This replacement removes it: it clears its caches, unregisters itself and
// reloads open tabs, so returning visitors see the current site.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) await caches.delete(key);
    await self.registration.unregister();
    for (const client of await self.clients.matchAll({ type: 'window' })) client.navigate(client.url);
  })());
});
