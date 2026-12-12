
const CACHE_NAME = "wearandcamp-v3";

// Ресурси для кешування
const STATIC_FILES = [
    "/static/css/style.css",
    "/static/js/main.js",
    "/static/manifest.json",
    "/static/icons/icon-192.png",
    "/static/icons/icon-512.png",
    "/offline"
];

// Встановлення Service Worker
self.addEventListener("install", event => {

    event.waitUntil(
        caches.open(CACHE_NAME).then(async cache => {

            const requests = STATIC_FILES.map(
                url => new Request(url, { cache: "reload" })
            );

            await cache.addAll(requests);
            await self.skipWaiting();
        })
    );
});

// Видалення застарілих версій кешу
self.addEventListener("activate", event => {

    event.waitUntil((async () => {

        const keys = await caches.keys();

        await Promise.all(
            keys
                .filter(key =>
                    key.startsWith("wearandcamp-") &&
                    key !== CACHE_NAME
                )
                .map(key => caches.delete(key))
        );

        await self.clients.claim();

    })());
});

// Обробка HTTP-запитів
self.addEventListener("fetch", event => {

    const request = event.request;
    const url = new URL(request.url);

    // Обробляємо лише GET-запити до нашого сайту
    if (
        request.method !== "GET" ||
        url.origin !== self.location.origin
    ) {
        return;
    }

    // Динамічні сторінки отримуємо із сервера
    // Особисті дані користувачів не кешуємо
    if (request.mode === "navigate") {

        event.respondWith(
            fetch(request, { cache: "no-store" })
                .catch(async () => {

                    const cache = await caches.open(CACHE_NAME);

                    return await cache.match("/offline")
                        || Response.error();
                })
        );

        return;
    }

    // Статичні ресурси спочатку отримуємо із сервера
    if (url.pathname.startsWith("/static/")) {

        event.respondWith((async () => {

            const cache = await caches.open(CACHE_NAME);

            try {

                const response = await fetch(
                    request,
                    { cache: "no-cache" }
                );

                // Оновлюємо кеш актуальною версією ресурсу
                if (response.ok) {

                    await cache.put(
                        request,
                        response.clone()
                    );
                }

                return response;

            } catch (error) {

                // За відсутності мережі використовуємо кеш
                const cached = await cache.match(request);

                return cached || Response.error();
            }

        })());
    }
});
