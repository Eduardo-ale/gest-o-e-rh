/**
 * Offline Time Tracking Module
 * Handles offline time record functionality with automatic synchronization
 */

class OfflineTimeTracking {
    constructor() {
        this.isOnline = navigator.onLine;
        this.syncInProgress = false;
        this.offlineRecords = [];
        this.employeeId = null;
        
        this.init();
    }

    async init() {
        this.setupEventListeners();
        await this.loadOfflineRecords();
        this.setupServiceWorkerMessaging();
        this.startPeriodicSync();
        this.updateUI();
    }

    setupEventListeners() {
        // Connection status changes
        window.addEventListener('online', () => {
            this.isOnline = true;
            this.updateConnectionStatus();
            this.attemptSync();
        });

        window.addEventListener('offline', () => {
            this.isOnline = false;
            this.updateConnectionStatus();
        });

        // Form submissions
        document.addEventListener('submit', (e) => {
            if (e.target.matches('.time-record-form')) {
                this.handleTimeRecordSubmission(e);
            }
        });

        // Quick record buttons
        document.addEventListener('click', (e) => {
            if (e.target.matches('.quick-record-btn')) {
                e.preventDefault();
                this.handleQuickRecord(e.target);
            }
        });

        // Sync button
        document.addEventListener('click', (e) => {
            if (e.target.matches('.sync-offline-records')) {
                e.preventDefault();
                this.attemptSync();
            }
        });

        // View offline records
        document.addEventListener('click', (e) => {
            if (e.target.matches('.view-offline-records')) {
                e.preventDefault();
                this.showOfflineRecords();
            }
        });
    }

    setupServiceWorkerMessaging() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.addEventListener('message', (event) => {
                const { type, data } = event.data;

                switch (type) {
                    case 'OFFLINE_RECORD_STORED':
                        this.handleOfflineRecordStored(data.record);
                        break;
                    case 'SYNC_COMPLETE':
                        this.handleSyncComplete(data);
                        break;
                    case 'SYNC_PROGRESS':
                        this.handleSyncProgress(data);
                        break;
                }
            });
        }
    }

    async handleTimeRecordSubmission(event) {
        event.preventDefault();
        
        const form = event.target;
        const formData = new FormData(form);
        const recordData = Object.fromEntries(formData.entries());

        // Add timestamp if not provided
        if (!recordData.timestamp) {
            recordData.timestamp = new Date().toISOString();
        }

        // Add employee ID if available
        if (this.employeeId) {
            recordData.employee_id = this.employeeId;
        }

        try {
            if (this.isOnline) {
                // Try online submission first
                await this.submitOnline(recordData);
                this.showSuccess('Ponto registrado com sucesso!');
                form.reset();
            } else {
                // Store offline
                await this.storeOffline(recordData);
                this.showSuccess('Ponto salvo offline. Será sincronizado quando a conexão for restabelecida.');
                form.reset();
            }
        } catch (error) {
            if (this.isOnline) {
                // Online submission failed, store offline as fallback
                await this.storeOffline(recordData);
                this.showWarning('Erro na conexão. Ponto salvo offline para sincronização posterior.');
                form.reset();
            } else {
                this.showError('Erro ao salvar ponto offline: ' + error.message);
            }
        }

        this.updateUI();
    }

    async handleQuickRecord(button) {
        const recordType = button.dataset.recordType || 'auto';
        const location = await this.getCurrentLocation();

        const recordData = {
            record_type: recordType,
            timestamp: new Date().toISOString(),
            location: location,
            source: 'web'
        };

        if (this.employeeId) {
            recordData.employee_id = this.employeeId;
        }

        try {
            button.disabled = true;
            button.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Registrando...';

            if (this.isOnline) {
                await this.submitOnline(recordData, '/api/quick-record/');
                this.showSuccess('Ponto registrado com sucesso!');
            } else {
                await this.storeOffline(recordData);
                this.showSuccess('Ponto salvo offline. Será sincronizado automaticamente.');
            }
        } catch (error) {
            if (this.isOnline) {
                // Fallback to offline storage
                await this.storeOffline(recordData);
                this.showWarning('Erro na conexão. Ponto salvo offline.');
            } else {
                this.showError('Erro ao registrar ponto: ' + error.message);
            }
        } finally {
            button.disabled = false;
            button.innerHTML = button.dataset.originalText || 'Registrar Ponto';
            this.updateUI();
        }
    }

    async submitOnline(recordData, endpoint = '/api/time-records/') {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            },
            body: JSON.stringify(recordData)
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Erro na submissão');
        }

        return await response.json();
    }

    async storeOffline(recordData) {
        const offlineRecord = {
            id: this.generateUUID(),
            ...recordData,
            storedAt: new Date().toISOString(),
            syncStatus: 'pending'
        };

        // Store in service worker
        if ('serviceWorker' in navigator) {
            const registration = await navigator.serviceWorker.ready;
            registration.active.postMessage({
                type: 'STORE_OFFLINE_RECORD',
                record: offlineRecord
            });
        }

        // Also store locally for immediate UI updates
        this.offlineRecords.push(offlineRecord);
        this.saveOfflineRecordsToStorage();

        return offlineRecord;
    }

    async loadOfflineRecords() {
        try {
            // Try to get from service worker first
            if ('serviceWorker' in navigator) {
                const registration = await navigator.serviceWorker.ready;
                registration.active.postMessage({
                    type: 'GET_OFFLINE_RECORDS',
                    employeeId: this.employeeId
                });
            }

            // Also load from localStorage as fallback
            const stored = localStorage.getItem('offline-time-records');
            if (stored) {
                this.offlineRecords = JSON.parse(stored);
            }
        } catch (error) {
            console.error('Error loading offline records:', error);
        }
    }

    saveOfflineRecordsToStorage() {
        try {
            localStorage.setItem('offline-time-records', JSON.stringify(this.offlineRecords));
        } catch (error) {
            console.error('Error saving offline records to storage:', error);
        }
    }

    async attemptSync() {
        if (!this.isOnline || this.syncInProgress) {
            return;
        }

        this.syncInProgress = true;
        this.updateSyncStatus('Sincronizando registros offline...');

        try {
            if ('serviceWorker' in navigator) {
                const registration = await navigator.serviceWorker.ready;
                await registration.sync.register('background-sync');
            }
        } catch (error) {
            console.error('Error triggering sync:', error);
            this.showError('Erro ao sincronizar registros offline');
        } finally {
            this.syncInProgress = false;
        }
    }

    startPeriodicSync() {
        // Attempt sync every 30 seconds when online
        setInterval(() => {
            if (this.isOnline && this.offlineRecords.length > 0) {
                this.attemptSync();
            }
        }, 30000);
    }

    handleOfflineRecordStored(record) {
        // Update local records list
        const existingIndex = this.offlineRecords.findIndex(r => r.id === record.id);
        if (existingIndex === -1) {
            this.offlineRecords.push(record);
        } else {
            this.offlineRecords[existingIndex] = record;
        }

        this.saveOfflineRecordsToStorage();
        this.updateUI();
    }

    handleSyncComplete(data) {
        const { syncedCount, failedCount, remainingCount } = data;

        if (syncedCount > 0) {
            this.showSuccess(`${syncedCount} registro(s) sincronizado(s) com sucesso!`);
            
            // Remove synced records from local storage
            this.offlineRecords = this.offlineRecords.filter(record => 
                record.syncStatus !== 'synced'
            );
            this.saveOfflineRecordsToStorage();
        }

        if (failedCount > 0) {
            this.showWarning(`${failedCount} registro(s) falharam na sincronização.`);
        }

        this.syncInProgress = false;
        this.updateSyncStatus('');
        this.updateUI();
    }

    handleSyncProgress(data) {
        this.updateSyncStatus(`Sincronizando: ${data.current}/${data.total}`);
    }

    updateConnectionStatus() {
        const indicators = document.querySelectorAll('.connection-indicator');
        const statusTexts = document.querySelectorAll('.connection-status-text');

        indicators.forEach(indicator => {
            if (this.isOnline) {
                indicator.className = 'connection-indicator w-3 h-3 bg-green-400 rounded-full';
            } else {
                indicator.className = 'connection-indicator w-3 h-3 bg-red-400 rounded-full';
            }
        });

        statusTexts.forEach(text => {
            text.textContent = this.isOnline ? 'Online' : 'Offline';
        });

        // Show/hide offline indicators
        const offlineIndicators = document.querySelectorAll('.offline-mode-indicator');
        offlineIndicators.forEach(indicator => {
            if (this.isOnline) {
                indicator.classList.add('hidden');
            } else {
                indicator.classList.remove('hidden');
            }
        });
    }

    updateUI() {
        this.updateOfflineRecordCount();
        this.updateSyncButton();
        this.updateConnectionStatus();
    }

    updateOfflineRecordCount() {
        const pendingRecords = this.offlineRecords.filter(r => r.syncStatus === 'pending');
        const countElements = document.querySelectorAll('.offline-record-count');
        
        countElements.forEach(element => {
            element.textContent = pendingRecords.length;
            
            if (pendingRecords.length > 0) {
                element.classList.remove('hidden');
            } else {
                element.classList.add('hidden');
            }
        });
    }

    updateSyncButton() {
        const syncButtons = document.querySelectorAll('.sync-offline-records');
        const pendingRecords = this.offlineRecords.filter(r => r.syncStatus === 'pending');
        
        syncButtons.forEach(button => {
            if (pendingRecords.length === 0 || !this.isOnline) {
                button.disabled = true;
                button.classList.add('opacity-50', 'cursor-not-allowed');
            } else {
                button.disabled = false;
                button.classList.remove('opacity-50', 'cursor-not-allowed');
            }

            if (this.syncInProgress) {
                button.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Sincronizando...';
            } else {
                button.innerHTML = `<i class="fas fa-sync mr-2"></i>Sincronizar (${pendingRecords.length})`;
            }
        });
    }

    updateSyncStatus(message) {
        const statusElements = document.querySelectorAll('.sync-status');
        statusElements.forEach(element => {
            element.textContent = message;
            
            if (message) {
                element.classList.remove('hidden');
            } else {
                element.classList.add('hidden');
            }
        });
    }

    showOfflineRecords() {
        const modal = this.createOfflineRecordsModal();
        document.body.appendChild(modal);
        
        // Show modal
        setTimeout(() => {
            modal.classList.remove('opacity-0');
            modal.querySelector('.modal-content').classList.remove('scale-95');
            modal.querySelector('.modal-content').classList.add('scale-100');
        }, 10);
    }

    createOfflineRecordsModal() {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 z-50 overflow-y-auto opacity-0 transition-opacity duration-300';
        modal.innerHTML = `
            <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
                <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity" onclick="this.parentElement.parentElement.remove()"></div>
                
                <span class="hidden sm:inline-block sm:align-middle sm:h-screen">&#8203;</span>
                
                <div class="modal-content inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-lg sm:w-full scale-95">
                    <div class="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
                        <div class="sm:flex sm:items-start">
                            <div class="mx-auto flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-full bg-blue-100 sm:mx-0 sm:h-10 sm:w-10">
                                <i class="fas fa-clock text-blue-600"></i>
                            </div>
                            <div class="mt-3 text-center sm:mt-0 sm:ml-4 sm:text-left w-full">
                                <h3 class="text-lg leading-6 font-medium text-gray-900">
                                    Registros Offline
                                </h3>
                                <div class="mt-2">
                                    <div class="max-h-96 overflow-y-auto">
                                        ${this.renderOfflineRecordsList()}
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
                        <button type="button" class="sync-offline-records w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-blue-600 text-base font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:ml-3 sm:w-auto sm:text-sm">
                            <i class="fas fa-sync mr-2"></i>
                            Sincronizar Agora
                        </button>
                        <button type="button" class="mt-3 w-full inline-flex justify-center rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-base font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 sm:mt-0 sm:ml-3 sm:w-auto sm:text-sm" onclick="this.closest('.fixed').remove()">
                            Fechar
                        </button>
                    </div>
                </div>
            </div>
        `;

        return modal;
    }

    renderOfflineRecordsList() {
        if (this.offlineRecords.length === 0) {
            return '<p class="text-gray-500 text-center py-4">Nenhum registro offline encontrado.</p>';
        }

        return `
            <div class="space-y-3">
                ${this.offlineRecords.map(record => `
                    <div class="border rounded-lg p-3 ${this.getRecordStatusClass(record.syncStatus)}">
                        <div class="flex justify-between items-start">
                            <div>
                                <p class="font-medium text-sm">
                                    ${this.formatRecordType(record.record_type)}
                                </p>
                                <p class="text-xs text-gray-500">
                                    ${this.formatDateTime(record.timestamp)}
                                </p>
                                ${record.location ? `<p class="text-xs text-gray-400">${record.location}</p>` : ''}
                            </div>
                            <div class="flex items-center">
                                ${this.getSyncStatusIcon(record.syncStatus)}
                                <span class="ml-1 text-xs ${this.getSyncStatusTextClass(record.syncStatus)}">
                                    ${this.formatSyncStatus(record.syncStatus)}
                                </span>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    }

    getRecordStatusClass(status) {
        switch (status) {
            case 'synced': return 'border-green-200 bg-green-50';
            case 'failed': return 'border-red-200 bg-red-50';
            case 'pending': return 'border-yellow-200 bg-yellow-50';
            default: return 'border-gray-200 bg-gray-50';
        }
    }

    getSyncStatusIcon(status) {
        switch (status) {
            case 'synced': return '<i class="fas fa-check-circle text-green-500"></i>';
            case 'failed': return '<i class="fas fa-exclamation-triangle text-red-500"></i>';
            case 'pending': return '<i class="fas fa-clock text-yellow-500"></i>';
            default: return '<i class="fas fa-question-circle text-gray-500"></i>';
        }
    }

    getSyncStatusTextClass(status) {
        switch (status) {
            case 'synced': return 'text-green-600';
            case 'failed': return 'text-red-600';
            case 'pending': return 'text-yellow-600';
            default: return 'text-gray-600';
        }
    }

    formatSyncStatus(status) {
        switch (status) {
            case 'synced': return 'Sincronizado';
            case 'failed': return 'Falhou';
            case 'pending': return 'Pendente';
            default: return 'Desconhecido';
        }
    }

    formatRecordType(type) {
        const types = {
            'entrada': 'Entrada',
            'saida_almoco': 'Saída Almoço',
            'volta_almoco': 'Volta Almoço',
            'saida': 'Saída',
            'entrada_extra': 'Entrada Extra',
            'saida_extra': 'Saída Extra',
            'auto': 'Automático'
        };
        return types[type] || type;
    }

    formatDateTime(dateTimeString) {
        const date = new Date(dateTimeString);
        return date.toLocaleString('pt-BR', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    async getCurrentLocation() {
        try {
            if ('geolocation' in navigator) {
                const position = await new Promise((resolve, reject) => {
                    navigator.geolocation.getCurrentPosition(resolve, reject, {
                        timeout: 5000,
                        enableHighAccuracy: false
                    });
                });
                
                return `${position.coords.latitude.toFixed(6)}, ${position.coords.longitude.toFixed(6)}`;
            }
        } catch (error) {
            console.warn('Could not get location:', error);
        }
        
        return '';
    }

    generateUUID() {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            const r = Math.random() * 16 | 0;
            const v = c == 'x' ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    }

    getCSRFToken() {
        return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
    }

    // Message display methods
    showSuccess(message) {
        this.showMessage(message, 'success');
    }

    showError(message) {
        this.showMessage(message, 'error');
    }

    showWarning(message) {
        this.showMessage(message, 'warning');
    }

    showMessage(message, type) {
        // Use the global HR system message display if available
        if (window.hrSystem && window.hrSystem.showMessage) {
            window.hrSystem.showMessage(message, type);
        } else {
            // Fallback to console
            console.log(`${type.toUpperCase()}: ${message}`);
        }
    }

    // Public API methods
    setEmployeeId(employeeId) {
        this.employeeId = employeeId;
    }

    getOfflineRecordCount() {
        return this.offlineRecords.filter(r => r.syncStatus === 'pending').length;
    }

    async clearOfflineRecords() {
        this.offlineRecords = [];
        this.saveOfflineRecordsToStorage();
        
        if ('serviceWorker' in navigator) {
            const registration = await navigator.serviceWorker.ready;
            registration.active.postMessage({
                type: 'CLEAR_OFFLINE_RECORDS'
            });
        }
        
        this.updateUI();
    }
}

// Initialize offline time tracking when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.offlineTimeTracking = new OfflineTimeTracking();
    
    // Set employee ID if available in the page
    const employeeIdElement = document.querySelector('[data-employee-id]');
    if (employeeIdElement) {
        window.offlineTimeTracking.setEmployeeId(employeeIdElement.dataset.employeeId);
    }
});

// Export for use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = OfflineTimeTracking;
}