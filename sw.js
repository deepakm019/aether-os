const CACHE_NAME = 'astralsurge-os-v5.205';
const APP_SHELL = [
    new URL('./', self.location.href).href,
    new URL('./index.html', self.location.href).href,
    new URL('./index.html?storage=local', self.location.href).href,
    new URL('./standalone.html', self.location.href).href,
    new URL('./study.html', self.location.href).href,
    new URL('./study-cards.json', self.location.href).href,
    new URL('./study-docs/sdq.html', self.location.href).href,
    new URL('./study-docs/agx.html', self.location.href).href,
    new URL('./study-docs/dsa.html', self.location.href).href,
    new URL('./study-docs/dbml.html', self.location.href).href,
    new URL('./study-docs/checklists.html', self.location.href).href,
    new URL('./manifest.json', self.location.href).href,
    new URL('./manifest-study.json', self.location.href).href,
    new URL('./fonts/inter-latin-var.woff', self.location.href).href,
    new URL('./fonts/atkinson-hyperlegible-regular.woff2', self.location.href).href,
    new URL('./fonts/atkinson-hyperlegible-bold.woff2', self.location.href).href,
    new URL('./fonts/jetbrains-mono-regular.woff', self.location.href).href,
    new URL('./fonts/jetbrains-mono-bold.woff', self.location.href).href,
    new URL('./fonts/lora-latin-var.woff', self.location.href).href,
    new URL('./fonts/nunito-latin-var.woff', self.location.href).href
];
const CACHEABLE_URLS = new Set(APP_SHELL);
const OFFLINE_PAGE = new URL('./index.html', self.location.href).href;

self.addEventListener('install', event => {
    // Cache each file on its own so one missing file cannot stop the whole worker from installing.
    event.waitUntil((async () => {
        const cache = await caches.open(CACHE_NAME);
        await Promise.all(APP_SHELL.map(url => cache.add(url).catch(() => {})));
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(keys
            .filter(key => (key.startsWith('astralsurge-os-') || key.startsWith('aether-os-')) && key !== CACHE_NAME)
            .map(key => caches.delete(key)));
        await self.clients.claim();
    })());
});

self.addEventListener('fetch', event => {
    const request = event.request;
    const requestUrl = new URL(request.url);
    if (request.method !== 'GET' ||
        requestUrl.origin !== self.location.origin ||
        !CACHEABLE_URLS.has(requestUrl.href)) return;

    const isPage = request.mode === 'navigate' || /\.(html|json)$/.test(requestUrl.pathname) || requestUrl.pathname.endsWith('/');
    event.respondWith((async () => {
        // Pages and data are network-first so an update reaches the phone on the next load; the cache is the offline fallback.
        if (isPage) {
            try {
                const fresh = await fetch(request);
                if (fresh.ok && fresh.type === 'basic') {
                    const cache = await caches.open(CACHE_NAME);
                    await cache.put(request, fresh.clone());
                }
                return fresh;
            } catch (error) {
                const stored = await caches.match(request);
                if (stored) return stored;
                if (request.mode === 'navigate') {
                    const offlinePage = await caches.match(OFFLINE_PAGE);
                    if (offlinePage) return offlinePage;
                }
                throw error;
            }
        }
        const cached = await caches.match(request);
        if (cached) return cached;

        try {
            const response = await fetch(request);
            if (response.ok && response.type === 'basic') {
                const cache = await caches.open(CACHE_NAME);
                await cache.put(request, response.clone());
            }
            return response;
        } catch (error) {
            if (request.mode === 'navigate') {
                const offlinePage = await caches.match(OFFLINE_PAGE);
                if (offlinePage) return offlinePage;
            }
            throw error;
        }
    })());
});

// Tapping a notification opens the app at the link it carries (for example #/focus or #/plan).
// An open window is focused and moved to that hash; otherwise a window is opened.
self.addEventListener('notificationclick', event => {
    event.notification.close();
    const data = event.notification.data || {};
    const target = new URL(data.url || './', self.location.href);
    const hash = target.hash && /^#\/[a-z-]+$/.test(target.hash) ? target.hash : '';
    event.waitUntil((async () => {
        const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
        const open = windows.find(c => c.url.startsWith(self.registration.scope));
        if (open) {
            await open.focus();
            if (hash) open.postMessage({ hash });
            return;
        }
        await self.clients.openWindow(new URL('./' + hash, self.location.href).href);
    })());
});
