// Foreground app may request OS notifications via this service worker.
// This does NOT provide background GPS or push scheduling.
self.addEventListener('notificationclick', event => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(windows=>windows.length?windows[0].focus():self.clients.openWindow('/')));
});

// Cache only the static app shell. Never cache API responses or raw location.
const CACHE='htr-shell-v4-8';
const SHELL=['/','/responsive.css','/pwa.js','/mobile-v3.js','/nearby-v4.js','/manifest.webmanifest','/icon-192.png','/icon-512.png','/app-v2.js','/journey-core.js','/journey-live.js','/location-core.js','/location-v283.js','/vehicle-v27.js','/vehicle-alert-core.js','/traffic-v281.js','/preferences-v283.js','/followed-traffic.js','/place-search.js','/map-select.js','/map-first.js','/map-first.css'];
self.addEventListener('install', e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate', e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('htr-shell-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==self.location.origin||!SHELL.includes(u.pathname)||u.search)return;e.respondWith(fetch(e.request).then(async r=>{if(r.ok){const c=await caches.open(CACHE);await c.put(u.pathname,r.clone());}return r}).catch(async()=>{const r=await caches.match(u.pathname);return r||new Response('Chưa tải được tài nguyên ngoại tuyến.',{status:503})}));});
