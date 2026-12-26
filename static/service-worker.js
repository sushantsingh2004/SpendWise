"use strict";

// Change this number (v2, v3...) when you want to clear the old cache
const CACHE_NAME = "spendwise-v1";

const CHART_JS = "https://cdn.jsdelivr.net/npm/chart.js@4";

// Files and data saved as soon as the service worker is installed
const FILES_TO_CACHE = [
    "/",
    "/static/style.css",
    "/static/script.js",
    "/static/manifest.json",
    CHART_JS,
    "/api/categories",
    "/api/dashboard",
    "/api/summary/monthly",
    "/api/transactions?"
];

// Install: save the files
self.addEventListener("install", (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(FILES_TO_CACHE))
            .then(() => self.skipWaiting())   // Use the new version right away
    );
});

// Activate: delete old SpendWise caches
self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys()
            .then((names) => Promise.all(
                names
                    .filter((name) => name.startsWith("spendwise-") && name !== CACHE_NAME)
                    .map((name) => caches.delete(name))
            ))
            .then(() => self.clients.claim())
    );
});

// Fetch: try the server first, and use the saved copy only if that fails
self.addEventListener("fetch", (event) => {
    const request = event.request;
    const url = new URL(request.url);
    const isOurs = url.origin === self.location.origin;

    // Adding, editing and deleting always need the server
    if (request.method !== "GET") return;

    // Ignore other websites, and never cache the CSV download
    if (!isOurs && request.url !== CHART_JS) return;
    if (url.pathname === "/api/export/csv") return;

    event.respondWith(networkFirst(request, isOurs));
});

async function networkFirst(request, isOurs) {
    const cache = await caches.open(CACHE_NAME);

    try {
        // "no-cache" makes the browser check for a newer copy of our files
        const response = await fetch(request, isOurs ? { cache: "no-cache" } : {});

        if (response.ok) {
            await cache.put(request, response.clone());
        }
        return response;
    } catch (error) {
        const saved = await cache.match(request);
        if (saved) return saved;

        return new Response(
            JSON.stringify({ detail: "You are offline and this data is not saved yet." }),
            { status: 503, headers: { "Content-Type": "application/json" } }
        );
    }
}