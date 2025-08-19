/**
 * JAVASCRIPT MODERNO PARA SOLICITAÇÕES DE FÉRIAS
 * Design UX Profissional com Interatividade Avançada
 */

(function() {
    'use strict';
    
    // ===== CONFIGURAÇÕES E CONSTANTES =====
    const CONFIG = {
        animations: {
            duration: 300,
            easing: 'cubic-bezier(0.4, 0, 0.2, 1)'
        },
        breakpoints: {
            mobile: 768,
            tablet: 1024,
            desktop: 1200
        },
        debounceDelay: 300
    };
    
    // ===== UTILITÁRIOS =====
    const Utils = {
        // Debounce function
        debounce(func, wait) {
            let timeout;
            return function executedFunction(...args) {
                const later = () => {
                    clearTimeout(timeout);
                    func(...args);
                };
                clearTimeout(timeout);
                timeout = setTimeout(later, wait);
            };
        },
        
        // Throttle function
        throttle(func, limit) {
            let inThrottle;
            return function() {
                const args = arguments;
                const context = this;
                if (!inThrottle) {
                    func.apply(context, args);
                    inThrottle = true;
                    setTimeout(() => inThrottle = false, limit);
                }
            };
        },
        
        // Animate element
        animate(element, keyframes, options = {}) {
            if (!element || !element.animate) return Promise.resolve();
            
            const defaultOptions = {
                duration: CONFIG.animations.duration,
                easing: CONFIG.animations.easing,
                fill: 'forwards'
            };
            
            return element.animate(keyframes, { ...defaultOptions, ...options }).finished;
        },
        
        // Get viewport size
        getViewportSize() {
            return {
                width: window.innerWidth,
                height: window.innerHeight
            };
        },
        
        // Check if element is in viewport
        isInViewport(element) {
            const rect = element.getBoundingClientRect();
            return (
                rect.top >= 0 &&
                rect.left >= 0 &&
                rect.bottom <= window.innerHeight &&
                rect.right <= window.innerWidth
            );
        }
    };
    
    // ===== GERENCIADOR DE ANIMAÇÕES =====
    class AnimationManager {
        constructor() {
            this.observers = new Map();
            this.setupIntersectionObserver();
        }
        
        setupIntersectionObserver() {
            if (!window.IntersectionObserver) return;
            
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        this.animateElement(entry.target);
                        observer.unobserve(entry.target);
                    }
                });
            }, {
                threshold: 0.1,
                rootMargin: '50px'
            });
            
            // Observar elementos com classes de animação
            document.querySelectorAll('.fade-in, .slide-up, .scale-in').forEach(el => {
                el.style.opacity = '0';
                el.style.transform = this.getInitialTransform(el);
                observer.observe(el);
            });
        }
        
        getInitialTransform(element) {
            if (element.classList.contains('fade-in')) return 'translateY(20px)';
            if (element.classList.contains('slide-up')) return 'translateY(40px)';
            if (element.classList.contains('scale-in')) return 'scale(0.9)';
            return 'none';
        }
        
        animateElement(element) {
            const keyframes = [
                { 
                    opacity: 0, 
                    transform: this.getInitialTransform(element) 
                },
                { 
                    opacity: 1, 
                    transform: 'translateY(0) scale(1)' 
                }
            ];
            
            Utils.animate(element, keyframes, {
                duration: element.classList.contains('scale-in') ? 600 : 800
            });
        }
        
        // Animação de hover para cards
        setupCardHoverAnimations() {
            document.querySelectorAll('.stat-card-modern').forEach(card => {
                card.addEventListener('mouseenter', () => {
                    const icon = card.querySelector('.stat-icon-modern');
                    if (icon) {
                        Utils.animate(icon, [
                            { transform: 'scale(1) rotate(0deg)' },
                            { transform: 'scale(1.1) rotate(5deg)' }
                        ], { duration: 200 });
                    }
                });
                
                card.addEventListener('mouseleave', () => {
                    const icon = card.querySelector('.stat-icon-modern');
                    if (icon) {
                        Utils.animate(icon, [
                            { transform: 'scale(1.1) rotate(5deg)' },
                            { transform: 'scale(1) rotate(0deg)' }
                        ], { duration: 200 });
                    }
                });
            });
        }
    }
    
    // ===== GERENCIADOR DE FILTROS =====
    class FilterManager {
        constructor() {
            this.filters = new Map();
            this.isCollapsed = true;
            this.setupFilterToggle();
            this.setupFilterInputs();
            this.setupQuickFilters();
        }
        
        setupFilterToggle() {
            const toggle = document.querySelector('.filter-toggle-modern');
            const filterGrid = document.querySelector('.filter-grid-modern');
            
            if (!toggle || !filterGrid) return;
            
            // Inicialmente colapsado
            filterGrid.style.display = 'none';
            
            toggle.addEventListener('click', () => {
                this.toggleFilters(filterGrid, toggle);
            });
        }
        
        async toggleFilters(filterGrid, toggle) {
            const icon = toggle.querySelector('i');
            
            if (this.isCollapsed) {
                // Expandir
                filterGrid.style.display = 'grid';
                filterGrid.style.opacity = '0';
                filterGrid.style.transform = 'translateY(-20px)';
                
                await Utils.animate(filterGrid, [
                    { opacity: 0, transform: 'translateY(-20px)' },
                    { opacity: 1, transform: 'translateY(0)' }
                ]);
                
                if (icon) {
                    icon.className = 'fas fa-chevron-up';
                }
                toggle.querySelector('span').textContent = 'Recolher';
                
            } else {
                // Recolher
                await Utils.animate(filterGrid, [
                    { opacity: 1, transform: 'translateY(0)' },
                    { opacity: 0, transform: 'translateY(-20px)' }
                ]);
                
                filterGrid.style.display = 'none';
                
                if (icon) {
                    icon.className = 'fas fa-chevron-down';
                }
                toggle.querySelector('span').textContent = 'Expandir';
            }
            
            this.isCollapsed = !this.isCollapsed;
        }
        
        setupFilterInputs() {
            const inputs = document.querySelectorAll('.form-control-modern');
            
            inputs.forEach(input => {
                // Efeito de foco suave
                input.addEventListener('focus', () => {
                    Utils.animate(input, [
                        { transform: 'translateY(0)' },
                        { transform: 'translateY(-2px)' }
                    ], { duration: 200 });
                });
                
                input.addEventListener('blur', () => {
                    Utils.animate(input, [
                        { transform: 'translateY(-2px)' },
                        { transform: 'translateY(0)' }
                    ], { duration: 200 });
                });
                
                // Auto-save de filtros
                input.addEventListener('input', Utils.debounce(() => {
                    this.saveFilterState();
                }, CONFIG.debounceDelay));
            });
        }
        
        setupQuickFilters() {
            // Criar botões de filtro rápido
            const quickFiltersContainer = document.createElement('div');
            quickFiltersContainer.className = 'quick-filters-modern';
            quickFiltersContainer.innerHTML = `
                <div class="quick-filter-buttons">
                    <button class="quick-filter-btn" data-filter="pending">
                        <i class="fas fa-clock"></i>
                        Pendentes
                    </button>
                    <button class="quick-filter-btn" data-filter="approved">
                        <i class="fas fa-check"></i>
                        Aprovadas
                    </button>
                    <button class="quick-filter-btn" data-filter="urgent">
                        <i class="fas fa-exclamation-triangle"></i>
                        Urgentes
                    </button>
                    <button class="quick-filter-btn" data-filter="this-month">
                        <i class="fas fa-calendar"></i>
                        Este Mês
                    </button>
                </div>
            `;
            
            const filtersSection = document.querySelector('.filters-section-modern');
            if (filtersSection) {
                filtersSection.appendChild(quickFiltersContainer);
                this.setupQuickFilterButtons();
            }
        }
        
        setupQuickFilterButtons() {
            document.querySelectorAll('.quick-filter-btn').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.preventDefault();
                    const filter = btn.dataset.filter;
                    this.applyQuickFilter(filter);
                    
                    // Visual feedback
                    btn.classList.add('active');
                    setTimeout(() => btn.classList.remove('active'), 200);
                });
            });
        }
        
        applyQuickFilter(filter) {
            // Implementar lógica de filtro rápido
            console.log(`Aplicando filtro rápido: ${filter}`);
            
            // Aqui você implementaria a lógica específica para cada filtro
            switch (filter) {
                case 'pending':
                    this.setFilterValue('status', 'pendente');
                    break;
                case 'approved':
                    this.setFilterValue('status', 'aprovada');
                    break;
                case 'urgent':
                    // Lógica para filtrar urgentes
                    break;
                case 'this-month':
                    // Lógica para filtrar este mês
                    break;
            }
            
            this.submitFilters();
        }
        
        setFilterValue(name, value) {
            const input = document.querySelector(`[name="${name}"]`);
            if (input) {
                input.value = value;
            }
        }
        
        submitFilters() {
            const form = document.querySelector('.filters-section-modern form');
            if (form) {
                form.submit();
            }
        }
        
        saveFilterState() {
            const formData = new FormData(document.querySelector('.filters-section-modern form'));
            const filters = Object.fromEntries(formData);
            localStorage.setItem('vacation_filters', JSON.stringify(filters));
        }
        
        loadFilterState() {
            const saved = localStorage.getItem('vacation_filters');
            if (saved) {
                const filters = JSON.parse(saved);
                Object.entries(filters).forEach(([name, value]) => {
                    this.setFilterValue(name, value);
                });
            }
        }
    }
    
    // ===== GERENCIADOR DE TABELA =====
    class TableManager {
        constructor() {
            this.setupTableInteractions();
            this.setupRowHoverEffects();
            this.setupActionButtons();
        }
        
        setupTableInteractions() {
            const table = document.querySelector('.vacation-table');
            if (!table) return;
            
            // Adicionar indicador de loading
            this.addLoadingIndicator();
            
            // Setup de ordenação (se necessário)
            this.setupSorting();
        }
        
        setupRowHoverEffects() {
            document.querySelectorAll('.vacation-table tbody tr').forEach(row => {
                row.addEventListener('mouseenter', () => {
                    Utils.animate(row, [
                        { transform: 'translateX(0)' },
                        { transform: 'translateX(4px)' }
                    ], { duration: 200 });
                });
                
                row.addEventListener('mouseleave', () => {
                    Utils.animate(row, [
                        { transform: 'translateX(4px)' },
                        { transform: 'translateX(0)' }
                    ], { duration: 200 });
                });
            });
        }
        
        setupActionButtons() {
            document.querySelectorAll('.action-btn').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    
                    // Animação de clique
                    Utils.animate(btn, [
                        { transform: 'scale(1)' },
                        { transform: 'scale(0.95)' },
                        { transform: 'scale(1)' }
                    ], { duration: 150 });
                });
            });
        }
        
        addLoadingIndicator() {
            const tableContainer = document.querySelector('.table-container-modern');
            if (!tableContainer) return;
            
            const loadingOverlay = document.createElement('div');
            loadingOverlay.className = 'table-loading-overlay';
            loadingOverlay.innerHTML = `
                <div class="loading-spinner">
                    <div class="spinner"></div>
                    <p>Carregando dados...</p>
                </div>
            `;
            loadingOverlay.style.display = 'none';
            
            tableContainer.appendChild(loadingOverlay);
        }
        
        showLoading() {
            const overlay = document.querySelector('.table-loading-overlay');
            if (overlay) {
                overlay.style.display = 'flex';
                Utils.animate(overlay, [
                    { opacity: 0 },
                    { opacity: 1 }
                ]);
            }
        }
        
        hideLoading() {
            const overlay = document.querySelector('.table-loading-overlay');
            if (overlay) {
                Utils.animate(overlay, [
                    { opacity: 1 },
                    { opacity: 0 }
                ]).then(() => {
                    overlay.style.display = 'none';
                });
            }
        }
        
        setupSorting() {
            document.querySelectorAll('.vacation-table th').forEach(th => {
                th.style.cursor = 'pointer';
                th.addEventListener('click', () => {
                    this.sortTable(th);
                });
            });
        }
        
        sortTable(header) {
            // Implementar lógica de ordenação se necessário
            console.log('Ordenando por:', header.textContent);
        }
    }
    
    // ===== GERENCIADOR DE NOTIFICAÇÕES =====
    class NotificationManager {
        constructor() {
            this.container = this.createContainer();
        }
        
        createContainer() {
            const container = document.createElement('div');
            container.className = 'notifications-container';
            container.innerHTML = `
                <div class="notifications-wrapper"></div>
            `;
            document.body.appendChild(container);
            return container;
        }
        
        show(message, type = 'info', duration = 5000) {
            const notification = document.createElement('div');
            notification.className = `notification notification-${type}`;
            
            const icons = {
                success: 'fas fa-check-circle',
                error: 'fas fa-exclamation-circle',
                warning: 'fas fa-exclamation-triangle',
                info: 'fas fa-info-circle'
            };
            
            notification.innerHTML = `
                <div class="notification-content">
                    <i class="${icons[type]}"></i>
                    <span>${message}</span>
                </div>
                <button class="notification-close">
                    <i class="fas fa-times"></i>
                </button>
            `;
            
            const wrapper = this.container.querySelector('.notifications-wrapper');
            wrapper.appendChild(notification);
            
            // Animação de entrada
            Utils.animate(notification, [
                { transform: 'translateX(100%)', opacity: 0 },
                { transform: 'translateX(0)', opacity: 1 }
            ]);
            
            // Auto-remove
            setTimeout(() => {
                this.remove(notification);
            }, duration);
            
            // Botão de fechar
            notification.querySelector('.notification-close').addEventListener('click', () => {
                this.remove(notification);
            });
        }
        
        async remove(notification) {
            await Utils.animate(notification, [
                { transform: 'translateX(0)', opacity: 1 },
                { transform: 'translateX(100%)', opacity: 0 }
            ]);
            
            notification.remove();
        }
    }
    
    // ===== GERENCIADOR DE RESPONSIVIDADE =====
    class ResponsiveManager {
        constructor() {
            this.currentBreakpoint = this.getCurrentBreakpoint();
            this.setupResizeHandler();
            this.setupMobileOptimizations();
        }
        
        getCurrentBreakpoint() {
            const width = window.innerWidth;
            if (width < CONFIG.breakpoints.mobile) return 'mobile';
            if (width < CONFIG.breakpoints.tablet) return 'tablet';
            if (width < CONFIG.breakpoints.desktop) return 'desktop';
            return 'large';
        }
        
        setupResizeHandler() {
            const handleResize = Utils.throttle(() => {
                const newBreakpoint = this.getCurrentBreakpoint();
                if (newBreakpoint !== this.currentBreakpoint) {
                    this.onBreakpointChange(this.currentBreakpoint, newBreakpoint);
                    this.currentBreakpoint = newBreakpoint;
                }
            }, 250);
            
            window.addEventListener('resize', handleResize);
        }
        
        onBreakpointChange(oldBreakpoint, newBreakpoint) {
            console.log(`Breakpoint changed: ${oldBreakpoint} -> ${newBreakpoint}`);
            
            // Ajustar layout baseado no breakpoint
            this.adjustLayoutForBreakpoint(newBreakpoint);
        }
        
        adjustLayoutForBreakpoint(breakpoint) {
            const body = document.body;
            body.className = body.className.replace(/breakpoint-\w+/g, '');
            body.classList.add(`breakpoint-${breakpoint}`);
            
            // Ajustes específicos por breakpoint
            switch (breakpoint) {
                case 'mobile':
                    this.optimizeForMobile();
                    break;
                case 'tablet':
                    this.optimizeForTablet();
                    break;
                default:
                    this.optimizeForDesktop();
            }
        }
        
        optimizeForMobile() {
            // Otimizações específicas para mobile
            const tableContainer = document.querySelector('.table-container-modern');
            if (tableContainer) {
                tableContainer.style.overflowX = 'auto';
            }
        }
        
        optimizeForTablet() {
            // Otimizações específicas para tablet
        }
        
        optimizeForDesktop() {
            // Otimizações específicas para desktop
        }
        
        setupMobileOptimizations() {
            // Touch gestures para mobile
            if ('ontouchstart' in window) {
                document.body.classList.add('touch-device');
                this.setupTouchGestures();
            }
        }
        
        setupTouchGestures() {
            // Implementar gestos touch se necessário
            let startX, startY;
            
            document.addEventListener('touchstart', (e) => {
                startX = e.touches[0].clientX;
                startY = e.touches[0].clientY;
            });
            
            document.addEventListener('touchmove', (e) => {
                if (!startX || !startY) return;
                
                const diffX = startX - e.touches[0].clientX;
                const diffY = startY - e.touches[0].clientY;
                
                // Implementar lógica de swipe se necessário
            });
        }
    }
    
    // ===== INICIALIZAÇÃO PRINCIPAL =====
    class VacationRequestsApp {
        constructor() {
            this.animationManager = new AnimationManager();
            this.filterManager = new FilterManager();
            this.tableManager = new TableManager();
            this.notificationManager = new NotificationManager();
            this.responsiveManager = new ResponsiveManager();
            
            this.init();
        }
        
        init() {
            console.log('🚀 Vacation Requests App initialized');
            
            // Setup de eventos globais
            this.setupGlobalEvents();
            
            // Carregar estado salvo
            this.filterManager.loadFilterState();
            
            // Setup de animações
            this.animationManager.setupCardHoverAnimations();
            
            // Adicionar estilos dinâmicos
            this.addDynamicStyles();
            
            // Setup de funcionalidades específicas da página
            this.setupPageSpecificFeatures();
        }
        
        setupGlobalEvents() {
            // Smooth scroll para links internos
            document.querySelectorAll('a[href^="#"]').forEach(link => {
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    const target = document.querySelector(link.getAttribute('href'));
                    if (target) {
                        target.scrollIntoView({ behavior: 'smooth' });
                    }
                });
            });
            
            // Keyboard shortcuts
            document.addEventListener('keydown', (e) => {
                // Ctrl/Cmd + K para focar na busca
                if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                    e.preventDefault();
                    const searchInput = document.querySelector('input[name="search"]');
                    if (searchInput) {
                        searchInput.focus();
                    }
                }
                
                // Escape para limpar filtros
                if (e.key === 'Escape') {
                    this.clearAllFilters();
                }
            });
        }
        
        addDynamicStyles() {
            const style = document.createElement('style');
            style.textContent = `
                .notifications-container {
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    z-index: 10000;
                    pointer-events: none;
                }
                
                .notifications-wrapper {
                    display: flex;
                    flex-direction: column;
                    gap: 10px;
                }
                
                .notification {
                    background: white;
                    border-radius: 12px;
                    padding: 16px;
                    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
                    border-left: 4px solid var(--primary-500);
                    pointer-events: auto;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    min-width: 300px;
                    max-width: 400px;
                }
                
                .notification-success { border-left-color: var(--success-500); }
                .notification-error { border-left-color: var(--error-500); }
                .notification-warning { border-left-color: var(--warning-500); }
                
                .notification-content {
                    display: flex;
                    align-items: center;
                    gap: 12px;
                    flex: 1;
                }
                
                .notification-close {
                    background: none;
                    border: none;
                    cursor: pointer;
                    padding: 4px;
                    border-radius: 4px;
                    color: var(--gray-400);
                    transition: color 0.2s;
                }
                
                .notification-close:hover {
                    color: var(--gray-600);
                }
                
                .quick-filters-modern {
                    margin-top: 24px;
                    padding-top: 24px;
                    border-top: 1px solid var(--gray-200);
                }
                
                .quick-filter-buttons {
                    display: flex;
                    gap: 12px;
                    flex-wrap: wrap;
                }
                
                .quick-filter-btn {
                    background: var(--gray-100);
                    border: 1px solid var(--gray-200);
                    border-radius: 8px;
                    padding: 8px 16px;
                    font-size: 0.875rem;
                    font-weight: 500;
                    color: var(--gray-700);
                    cursor: pointer;
                    transition: all 0.2s;
                    display: flex;
                    align-items: center;
                    gap: 8px;
                }
                
                .quick-filter-btn:hover {
                    background: var(--primary-50);
                    border-color: var(--primary-200);
                    color: var(--primary-700);
                    transform: translateY(-1px);
                }
                
                .quick-filter-btn.active {
                    background: var(--primary-500);
                    border-color: var(--primary-500);
                    color: white;
                    transform: scale(0.95);
                }
                
                .table-loading-overlay {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background: rgba(255, 255, 255, 0.9);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 10;
                }
                
                .loading-spinner {
                    text-align: center;
                }
                
                .spinner {
                    width: 40px;
                    height: 40px;
                    border: 3px solid var(--gray-200);
                    border-top: 3px solid var(--primary-500);
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                    margin: 0 auto 16px;
                }
                
                @media (max-width: 768px) {
                    .notifications-container {
                        top: 10px;
                        right: 10px;
                        left: 10px;
                    }
                    
                    .notification {
                        min-width: auto;
                        max-width: none;
                    }
                    
                    .quick-filter-buttons {
                        justify-content: center;
                    }
                    
                    .quick-filter-btn {
                        flex: 1;
                        justify-content: center;
                        min-width: 120px;
                    }
                }
            `;
            document.head.appendChild(style);
        }
        
        setupPageSpecificFeatures() {
            // Funcionalidades específicas da página de férias
            this.setupVacationSpecificFeatures();
        }
        
        setupVacationSpecificFeatures() {
            // Exemplo: mostrar notificação de boas-vindas
            setTimeout(() => {
                this.notificationManager.show(
                    'Sistema de férias carregado com sucesso!',
                    'success',
                    3000
                );
            }, 1000);
        }
        
        clearAllFilters() {
            const form = document.querySelector('.filters-section-modern form');
            if (form) {
                form.reset();
                this.filterManager.saveFilterState();
                this.notificationManager.show('Filtros limpos', 'info', 2000);
            }
        }
    }
    
    // ===== INICIALIZAÇÃO =====
    document.addEventListener('DOMContentLoaded', () => {
        window.vacationApp = new VacationRequestsApp();
    });
    
    // Expor utilitários globalmente para uso em outros scripts
    window.VacationUtils = Utils;
    
})();