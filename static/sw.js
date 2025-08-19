/**
 * Service Worker para Sistema de RH
 * Implementa cache offline e sincronização de dados
 */

const CACHE_NAME = 'hr-system-v1.0.0';
const OFFLINE_URL = '/offline/';

// Recursos essenciais para cache
const ESSENTIAL_RESOURCES = [
    '/',
    '/static/js/core.js',
    '/static/js/components.js',
    '/static/manifest.json',
    'https://cdn.tailwindcss.com',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css'
];

// Recursos de dados para cache
const DATA_CACHE_NAME = 'hr-data-v1.0.0';
const API_ENDPOINTS = [
    '/api/employees/',
    '/api/timerecords/',
    '/api/payroll/',
    '/api/vacations/'
];

// Install event - cache essential resources
self.addEventListener('install', event => {
    console.log('Service Worker: Installing...');
    
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => {
                console.log('Service Worker: Caching essential resources');
                return cache.addAll(ESSENTIAL_RESOURCES);
            })
            .then(() => {
                console.log('Service Worker: Installation complete');
                return self.skipWaiting();
            })
            .catch(error => {
                console.error('Service Worker: Installation failed', error);
            })
    );
});

// Activate event - clean up old caches
self.addEventListener('activate', event => {
    console.log('Service Worker: Activating...');
    
    event.waitUntil(
        caches.keys()
            .then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => {
                        if (cacheName !== CACHE_NAME && cacheName !== DATA_CACHE_NAME) {
                            console.log('Service Worker: Deleting old cache', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            })
            .then(() => {
                console.log('Service Worker: Activation complete');
                return self.clients.claim();
            })
    );
});

// Fetch event - implement caching strategies
self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);

    // Handle API requests
    if (url.pathname.startsWith('/api/')) {
        event.respondWith(handleApiRequest(request));
        return;
    }

    // Handle navigation requests
    if (request.mode === 'navigate') {
        event.respondWith(handleNavigationRequest(request));
        return;
    }

    // Handle static resources
    if (request.destination === 'style' || 
        request.destination === 'script' || 
        request.destination === 'image') {
        event.respondWith(handleStaticRequest(request));
        return;
    }

    // Default: network first, fallback to cache
    event.respondWith(
        fetch(request)
            .catch(() => caches.match(request))
    );
});

// Handle API requests with cache-first strategy for GET, network-only for others
async function handleApiRequest(request) {
    const cache = await caches.open(DATA_CACHE_NAME);
    
    if (request.method === 'GET') {
        try {
            // Try network first for fresh data
            const networkResponse = await fetch(request);
            
            if (networkResponse.ok) {
                // Cache successful responses
                cache.put(request, networkResponse.clone());
                return networkResponse;
            }
            
            // If network fails, try cache
            const cachedResponse = await cache.match(request);
            if (cachedResponse) {
                return cachedResponse;
            }
            
            return new Response(
                JSON.stringify({ error: 'Dados não disponíveis offline' }),
                { 
                    status: 503,
                    headers: { 'Content-Type': 'application/json' }
                }
            );
        } catch (error) {
            // Network error, try cache
            const cachedResponse = await cache.match(request);
            if (cachedResponse) {
                return cachedResponse;
            }
            
            return new Response(
                JSON.stringify({ error: 'Sem conexão com a internet' }),
                { 
                    status: 503,
                    headers: { 'Content-Type': 'application/json' }
                }
            );
        }
    } else {
        // For POST, PUT, DELETE - store for background sync if offline
        try {
            return await fetch(request);
        } catch (error) {
            // Store request for background sync
            await storeOfflineRequest(request);
            
            return new Response(
                JSON.stringify({ 
                    success: true, 
                    message: 'Dados salvos localmente. Serão sincronizados quando a conexão for restabelecida.' 
                }),
                { 
                    status: 202,
                    headers: { 'Content-Type': 'application/json' }
                }
            );
        }
    }
}

// Handle navigation requests
async function handleNavigationRequest(request) {
    try {
        // Try network first
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            // Cache successful page responses
            const cache = await caches.open(CACHE_NAME);
            cache.put(request, networkResponse.clone());
            return networkResponse;
        }
        
        // If network response is not ok, try cache
        const cachedResponse = await caches.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Fallback to offline page
        return caches.match(OFFLINE_URL);
    } catch (error) {
        // Network error, try cache first
        const cachedResponse = await caches.match(request);
        if (cachedResponse) {
            return cachedResponse;
        }
        
        // Fallback to offline page
        return caches.match(OFFLINE_URL);
    }
}

// Handle static resources with cache-first strategy
async function handleStaticRequest(request) {
    const cache = await caches.open(CACHE_NAME);
    
    // Try cache first
    const cachedResponse = await cache.match(request);
    if (cachedResponse) {
        return cachedResponse;
    }
    
    // If not in cache, fetch from network and cache
    try {
        const networkResponse = await fetch(request);
        
        if (networkResponse.ok) {
            cache.put(request, networkResponse.clone());
        }
        
        return networkResponse;
    } catch (error) {
        console.error('Failed to fetch static resource:', request.url, error);
        
        // Return a fallback response for critical resources
        if (request.url.includes('tailwindcss')) {
            return new Response('/* Tailwind CSS offline fallback */', {
                headers: { 'Content-Type': 'text/css' }
            });
        }
        
        throw error;
    }
}

// Store offline requests for background sync
async function storeOfflineRequest(request) {
    const offlineRequests = await getOfflineRequests();
    
    const requestData = {
        id: generateUUID(),
        url: request.url,
        method: request.method,
        headers: Object.fromEntries(request.headers.entries()),
        body: request.method !== 'GET' ? await request.text() : null,
        timestamp: Date.now(),
        type: getRequestType(request.url),
        retryCount: 0,
        maxRetries: 3
    };
    
    offlineRequests.push(requestData);
    
    // Store in IndexedDB for better reliability
    await storeInIndexedDB('hr-offline-requests', offlineRequests);
    
    // Also store in localStorage as fallback
    localStorage.setItem('hr-offline-requests', JSON.stringify(offlineRequests));
    
    // Register background sync if supported
    if ('serviceWorker' in navigator && 'sync' in window.ServiceWorkerRegistration.prototype) {
        const registration = await navigator.serviceWorker.ready;
        await registration.sync.register('background-sync');
    }
    
    // Store time records separately for better management
    if (requestData.type === 'time-record') {
        await storeOfflineTimeRecord(requestData);
    }
}

// Get stored offline requests
async function getOfflineRequests() {
    try {
        // Try IndexedDB first
        const indexedDBData = await getFromIndexedDB('hr-offline-requests');
        if (indexedDBData) {
            return indexedDBData;
        }
    } catch (error) {
        console.warn('IndexedDB not available, falling back to localStorage');
    }
    
    // Fallback to localStorage
    const stored = localStorage.getItem('hr-offline-requests');
    return stored ? JSON.parse(stored) : [];
}

// Background sync event
self.addEventListener('sync', event => {
    if (event.tag === 'background-sync') {
        console.log('Service Worker: Background sync triggered');
        event.waitUntil(syncOfflineRequests());
    }
});

// Sync offline requests when connection is restored
async function syncOfflineRequests() {
    const offlineRequests = await getOfflineRequests();
    
    if (offlineRequests.length === 0) {
        return;
    }
    
    console.log(`Service Worker: Syncing ${offlineRequests.length} offline requests`);
    
    const syncPromises = offlineRequests.map(async (requestData, index) => {
        try {
            const request = new Request(requestData.url, {
                method: requestData.method,
                headers: requestData.headers,
                body: requestData.body
            });
            
            const response = await fetch(request);
            
            if (response.ok) {
                console.log('Service Worker: Successfully synced request', requestData.url);
                return index; // Return index of successfully synced request
            } else {
                console.error('Service Worker: Failed to sync request', requestData.url, response.status);
                return null;
            }
        } catch (error) {
            console.error('Service Worker: Error syncing request', requestData.url, error);
            return null;
        }
    });
    
    const results = await Promise.all(syncPromises);
    
    // Remove successfully synced requests
    const remainingRequests = offlineRequests.filter((_, index) => !results.includes(index));
    localStorage.setItem('hr-offline-requests', JSON.stringify(remainingRequests));
    
    // Notify clients about sync completion
    const clients = await self.clients.matchAll();
    clients.forEach(client => {
        client.postMessage({
            type: 'SYNC_COMPLETE',
            syncedCount: results.filter(r => r !== null).length,
            remainingCount: remainingRequests.length
        });
    });
}

// Push notification event
self.addEventListener('push', event => {
    if (!event.data) {
        return;
    }
    
    const data = event.data.json();
    
    const options = {
        body: data.body,
        icon: '/static/icons/icon-192x192.png',
        badge: '/static/icons/badge-72x72.png',
        vibrate: [200, 100, 200],
        data: data.data || {},
        actions: data.actions || [],
        requireInteraction: data.requireInteraction || false,
        silent: data.silent || false
    };
    
    event.waitUntil(
        self.registration.showNotification(data.title, options)
    );
});

// Notification click event
self.addEventListener('notificationclick', event => {
    event.notification.close();
    
    const urlToOpen = event.notification.data.url || '/';
    
    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then(clientList => {
                // Check if there's already a window/tab open with the target URL
                for (const client of clientList) {
                    if (client.url === urlToOpen && 'focus' in client) {
                        return client.focus();
                    }
                }
                
                // If no window/tab is open, open a new one
                if (clients.openWindow) {
                    return clients.openWindow(urlToOpen);
                }
            })
    );
});

// Message event - handle messages from main thread
self.addEventListener('message', event => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
    
    if (event.data && event.data.type === 'GET_VERSION') {
        event.ports[0].postMessage({ version: CACHE_NAME });
    }
    
    if (event.data && event.data.type === 'CLEAR_CACHE') {
        event.waitUntil(
            caches.keys().then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => caches.delete(cacheName))
                );
            })
        );
    }
});

// Error event
self.addEventListener('error', event => {
    console.error('Service Worker error:', event.error);
});

// Unhandled rejection event
self.addEventListener('unhandledrejection', event => {
    console.error('Service Worker unhandled rejection:', event.reason);
    event.preventDefault();
});

// ===== OFFLINE TIME TRACKING FUNCTIONALITY =====

// IndexedDB helper functions
async function initIndexedDB() {
    return new Promise((resolve, reject) => {
        const request = indexedDB.open('HRSystemDB', 1);
        
        request.onerror = () => reject(request.error);
        request.onsuccess = () => resolve(request.result);
        
        request.onupgradeneeded = (event) => {
            const db = event.target.result;
            
            // Create object stores
            if (!db.objectStoreNames.contains('offlineRequests')) {
                db.createObjectStore('offlineRequests', { keyPath: 'id' });
            }
            
            if (!db.objectStoreNames.contains('timeRecords')) {
                const timeRecordsStore = db.createObjectStore('timeRecords', { keyPath: 'id' });
                timeRecordsStore.createIndex('timestamp', 'timestamp');
                timeRecordsStore.createIndex('employeeId', 'employeeId');
                timeRecordsStore.createIndex('syncStatus', 'syncStatus');
            }
            
            if (!db.objectStoreNames.contains('employeeData')) {
                db.createObjectStore('employeeData', { keyPath: 'id' });
            }
        };
    });
}

async function storeInIndexedDB(storeName, data) {
    try {
        const db = await initIndexedDB();
        const transaction = db.transaction([storeName], 'readwrite');
        const store = transaction.objectStore(storeName);
        
        if (Array.isArray(data)) {
            // Clear existing data and store new array
            await store.clear();
            for (const item of data) {
                await store.add(item);
            }
        } else {
            await store.put(data);
        }
        
        return true;
    } catch (error) {
        console.error('IndexedDB store error:', error);
        return false;
    }
}

async function getFromIndexedDB(storeName, key = null) {
    try {
        const db = await initIndexedDB();
        const transaction = db.transaction([storeName], 'readonly');
        const store = transaction.objectStore(storeName);
        
        if (key) {
            const request = store.get(key);
            return new Promise((resolve, reject) => {
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        } else {
            const request = store.getAll();
            return new Promise((resolve, reject) => {
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        }
    } catch (error) {
        console.error('IndexedDB get error:', error);
        return null;
    }
}

// Utility functions
function generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c == 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

function getRequestType(url) {
    if (url.includes('/api/time-records/') || url.includes('/api/quick-record/')) {
        return 'time-record';
    } else if (url.includes('/api/')) {
        return 'api-request';
    }
    return 'other';
}

// Store offline time records with enhanced metadata
async function storeOfflineTimeRecord(requestData) {
    try {
        const body = requestData.body ? JSON.parse(requestData.body) : {};
        
        const timeRecord = {
            id: requestData.id,
            employeeId: body.employee_id || 'current-user',
            recordType: body.record_type || 'auto',
            timestamp: body.timestamp || new Date().toISOString(),
            location: body.location || '',
            source: 'offline',
            syncStatus: 'pending',
            originalRequest: requestData,
            createdAt: new Date().toISOString(),
            metadata: {
                userAgent: navigator.userAgent,
                connectionType: navigator.connection?.effectiveType || 'unknown',
                batteryLevel: await getBatteryLevel()
            }
        };
        
        await storeInIndexedDB('timeRecords', timeRecord);
        
        // Notify clients about new offline record
        const clients = await self.clients.matchAll();
        clients.forEach(client => {
            client.postMessage({
                type: 'OFFLINE_RECORD_STORED',
                record: timeRecord
            });
        });
        
        console.log('Offline time record stored:', timeRecord.id);
        
    } catch (error) {
        console.error('Error storing offline time record:', error);
    }
}

// Get battery level if available
async function getBatteryLevel() {
    try {
        if ('getBattery' in navigator) {
            const battery = await navigator.getBattery();
            return Math.round(battery.level * 100);
        }
    } catch (error) {
        console.warn('Battery API not available');
    }
    return null;
}

// Enhanced sync with conflict resolution
async function syncOfflineRequests() {
    const offlineRequests = await getOfflineRequests();
    
    if (offlineRequests.length === 0) {
        return;
    }
    
    console.log(`Service Worker: Syncing ${offlineRequests.length} offline requests`);
    
    const syncResults = [];
    
    for (const requestData of offlineRequests) {
        try {
            const result = await syncSingleRequest(requestData);
            syncResults.push(result);
            
            if (result.success) {
                // Remove from offline storage
                await removeOfflineRequest(requestData.id);
                
                // Update time record sync status if applicable
                if (requestData.type === 'time-record') {
                    await updateTimeRecordSyncStatus(requestData.id, 'synced', result.response);
                }
            } else {
                // Update retry count
                requestData.retryCount = (requestData.retryCount || 0) + 1;
                
                if (requestData.retryCount >= requestData.maxRetries) {
                    // Mark as failed after max retries
                    if (requestData.type === 'time-record') {
                        await updateTimeRecordSyncStatus(requestData.id, 'failed', result.error);
                    }
                    await removeOfflineRequest(requestData.id);
                } else {
                    // Update request with new retry count
                    await updateOfflineRequest(requestData);
                }
            }
            
        } catch (error) {
            console.error('Error syncing request:', requestData.id, error);
            syncResults.push({
                id: requestData.id,
                success: false,
                error: error.message
            });
        }
    }
    
    // Notify clients about sync completion
    const clients = await self.clients.matchAll();
    const successCount = syncResults.filter(r => r.success).length;
    const failedCount = syncResults.filter(r => !r.success).length;
    
    clients.forEach(client => {
        client.postMessage({
            type: 'SYNC_COMPLETE',
            syncedCount: successCount,
            failedCount: failedCount,
            remainingCount: offlineRequests.length - successCount - failedCount,
            results: syncResults
        });
    });
}

async function syncSingleRequest(requestData) {
    try {
        // Handle potential conflicts for time records
        if (requestData.type === 'time-record') {
            const conflictResolution = await checkForConflicts(requestData);
            if (conflictResolution.hasConflict) {
                return await resolveConflict(requestData, conflictResolution);
            }
        }
        
        const request = new Request(requestData.url, {
            method: requestData.method,
            headers: requestData.headers,
            body: requestData.body
        });
        
        const response = await fetch(request);
        
        if (response.ok) {
            const responseData = await response.json();
            return {
                id: requestData.id,
                success: true,
                response: responseData
            };
        } else {
            const errorData = await response.text();
            return {
                id: requestData.id,
                success: false,
                error: `HTTP ${response.status}: ${errorData}`
            };
        }
        
    } catch (error) {
        return {
            id: requestData.id,
            success: false,
            error: error.message
        };
    }
}

// Conflict detection and resolution
async function checkForConflicts(requestData) {
    try {
        const body = JSON.parse(requestData.body);
        const timestamp = new Date(body.timestamp || requestData.timestamp);
        const employeeId = body.employee_id;
        
        // Check if there are existing records around the same time
        const checkUrl = `/api/time-records/?employee_id=${employeeId}&start_date=${timestamp.toISOString().split('T')[0]}&end_date=${timestamp.toISOString().split('T')[0]}`;
        
        const response = await fetch(checkUrl);
        if (response.ok) {
            const existingRecords = await response.json();
            
            // Look for records within 5 minutes of the offline record
            const conflictWindow = 5 * 60 * 1000; // 5 minutes in milliseconds
            const conflicts = existingRecords.results?.filter(record => {
                const recordTime = new Date(record.timestamp);
                return Math.abs(recordTime.getTime() - timestamp.getTime()) < conflictWindow;
            }) || [];
            
            return {
                hasConflict: conflicts.length > 0,
                conflicts: conflicts,
                offlineRecord: body
            };
        }
        
    } catch (error) {
        console.error('Error checking for conflicts:', error);
    }
    
    return { hasConflict: false };
}

async function resolveConflict(requestData, conflictResolution) {
    // Simple conflict resolution: prefer the offline record if it's more recent
    // In a real implementation, you might want to present options to the user
    
    const offlineTimestamp = new Date(conflictResolution.offlineRecord.timestamp);
    const latestConflict = conflictResolution.conflicts.reduce((latest, current) => {
        return new Date(current.timestamp) > new Date(latest.timestamp) ? current : latest;
    });
    
    if (offlineTimestamp > new Date(latestConflict.timestamp)) {
        // Offline record is more recent, proceed with sync
        return await syncSingleRequest(requestData);
    } else {
        // Server record is more recent, mark offline record as resolved
        return {
            id: requestData.id,
            success: true,
            response: { 
                message: 'Conflict resolved: server record is more recent',
                conflictResolution: 'server-wins',
                serverRecord: latestConflict
            }
        };
    }
}

// Helper functions for managing offline data
async function removeOfflineRequest(requestId) {
    try {
        const offlineRequests = await getOfflineRequests();
        const updatedRequests = offlineRequests.filter(req => req.id !== requestId);
        
        await storeInIndexedDB('hr-offline-requests', updatedRequests);
        localStorage.setItem('hr-offline-requests', JSON.stringify(updatedRequests));
        
    } catch (error) {
        console.error('Error removing offline request:', error);
    }
}

async function updateOfflineRequest(requestData) {
    try {
        const offlineRequests = await getOfflineRequests();
        const index = offlineRequests.findIndex(req => req.id === requestData.id);
        
        if (index !== -1) {
            offlineRequests[index] = requestData;
            await storeInIndexedDB('hr-offline-requests', offlineRequests);
            localStorage.setItem('hr-offline-requests', JSON.stringify(offlineRequests));
        }
        
    } catch (error) {
        console.error('Error updating offline request:', error);
    }
}

async function updateTimeRecordSyncStatus(recordId, status, data = null) {
    try {
        const db = await initIndexedDB();
        const transaction = db.transaction(['timeRecords'], 'readwrite');
        const store = transaction.objectStore(timeRecords);
        
        const record = await store.get(recordId);
        if (record) {
            record.syncStatus = status;
            record.syncedAt = new Date().toISOString();
            if (data) {
                record.syncData = data;
            }
            await store.put(record);
        }
        
    } catch (error) {
        console.error('Error updating time record sync status:', error);
    }
}

// Get offline time records for display
async function getOfflineTimeRecords(employeeId = null) {
    try {
        const allRecords = await getFromIndexedDB('timeRecords');
        
        if (employeeId) {
            return allRecords.filter(record => record.employeeId === employeeId);
        }
        
        return allRecords || [];
        
    } catch (error) {
        console.error('Error getting offline time records:', error);
        return [];
    }
}