/**
 * Calendário Moderno - JavaScript
 * Sistema de RH - Gestão de Férias
 */

class ModernCalendar {
    constructor() {
        this.init();
        this.setupEventListeners();
        this.setupAnimations();
    }

    init() {
        console.log('🗓️ Calendário Moderno inicializado');
        this.setupIntersectionObserver();
        this.setupTooltips();
        this.setupKeyboardNavigation();
    }

    setupEventListeners() {
        // Filtro por departamento
        const departmentSelect = document.querySelector('.filter-select');
        if (departmentSelect) {
            departmentSelect.addEventListener('change', this.handleDepartmentFilter.bind(this));
        }

        // Eventos de hover nos cards
        const vacationCards = document.querySelectorAll('.vacation-card, .vacation-item');
        vacationCards.forEach(card => {
            card.addEventListener('mouseenter', this.handleCardHover.bind(this));
            card.addEventListener('mouseleave', this.handleCardLeave.bind(this));
        });

        // Eventos de clique nos eventos do calendário
        const vacationEvents = document.querySelectorAll('.vacation-event');
        vacationEvents.forEach(event => {
            event.addEventListener('click', this.handleEventClick.bind(this));
        });

        // Navegação por teclado
        document.addEventListener('keydown', this.handleKeyboardNavigation.bind(this));

        // Redimensionamento da janela
        window.addEventListener('resize', this.handleResize.bind(this));
    }

    setupAnimations() {
        // Animação de entrada para elementos
        const animatedElements = document.querySelectorAll('.stat-card, .vacation-card, .vacation-item');
        animatedElements.forEach((element, index) => {
            element.style.animationDelay = `${index * 0.1}s`;
            element.classList.add('animate-in');
        });

        // Animação de contadores
        this.animateCounters();
    }

    setupIntersectionObserver() {
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                    
                    // Animação especial para números
                    if (entry.target.classList.contains('stat-number')) {
                        this.animateNumber(entry.target);
                    }
                }
            });
        }, observerOptions);

        // Observar elementos para animação
        document.querySelectorAll('.vacation-card, .vacation-item, .stat-card, .month-section').forEach(el => {
            observer.observe(el);
        });
    }

    setupTooltips() {
        // Configurar tooltips para eventos do calendário
        const vacationEvents = document.querySelectorAll('.vacation-event');
        vacationEvents.forEach(event => {
            const tooltip = event.getAttribute('title');
            if (tooltip) {
                event.addEventListener('mouseenter', (e) => {
                    this.showTooltip(e, tooltip);
                });
                event.addEventListener('mouseleave', this.hideTooltip.bind(this));
            }
        });
    }

    setupKeyboardNavigation() {
        // Navegação por teclado no calendário
        const calendarDays = document.querySelectorAll('.calendar-day');
        let currentFocus = 0;

        calendarDays.forEach((day, index) => {
            day.setAttribute('tabindex', index === 0 ? '0' : '-1');
            day.addEventListener('focus', () => {
                currentFocus = index;
                this.highlightDay(day);
            });
            day.addEventListener('blur', () => {
                this.unhighlightDay(day);
            });
        });
    }

    handleDepartmentFilter(event) {
        const selectedDepartment = event.target.value;
        const url = new URL(window.location);
        
        if (selectedDepartment) {
            url.searchParams.set('department', selectedDepartment);
        } else {
            url.searchParams.delete('department');
        }
        
        // Adicionar efeito de loading
        this.showLoadingState();
        
        // Navegar para nova URL
        window.location.href = url.toString();
    }

    filterByDepartment(department) {
        const url = new URL(window.location);
        if (department) {
            url.searchParams.set('department', department);
        } else {
            url.searchParams.delete('department');
        }
        
        // Adicionar efeito de loading
        this.showLoadingState();
        
        // Navegar para nova URL
        window.location.href = url.toString();
    }

    handleCardHover(event) {
        const card = event.currentTarget;
        card.style.transform = 'translateY(-8px) scale(1.02)';
        
        // Adicionar efeito de brilho
        const glowEffect = document.createElement('div');
        glowEffect.className = 'card-glow';
        glowEffect.style.cssText = `
            position: absolute;
            top: -2px;
            left: -2px;
            right: -2px;
            bottom: -2px;
            background: linear-gradient(45deg, rgba(59, 130, 246, 0.3), rgba(16, 185, 129, 0.3));
            border-radius: inherit;
            z-index: -1;
            opacity: 0;
            transition: opacity 0.3s ease;
        `;
        
        card.style.position = 'relative';
        card.appendChild(glowEffect);
        
        setTimeout(() => {
            glowEffect.style.opacity = '1';
        }, 10);
    }

    handleCardLeave(event) {
        const card = event.currentTarget;
        card.style.transform = '';
        
        // Remover efeito de brilho
        const glowEffect = card.querySelector('.card-glow');
        if (glowEffect) {
            glowEffect.style.opacity = '0';
            setTimeout(() => {
                if (glowEffect.parentNode) {
                    glowEffect.parentNode.removeChild(glowEffect);
                }
            }, 300);
        }
    }

    handleEventClick(event) {
        const eventElement = event.currentTarget;
        const vacationId = eventElement.getAttribute('data-vacation-id');
        
        if (vacationId) {
            this.showVacationDetails(vacationId);
        }
        
        // Efeito visual de clique
        eventElement.style.transform = 'scale(0.95)';
        setTimeout(() => {
            eventElement.style.transform = '';
        }, 150);
    }

    handleKeyboardNavigation(event) {
        const calendarDays = document.querySelectorAll('.calendar-day');
        const currentFocused = document.activeElement;
        
        if (!currentFocused.classList.contains('calendar-day')) return;
        
        const currentIndex = Array.from(calendarDays).indexOf(currentFocused);
        let newIndex = currentIndex;
        
        switch (event.key) {
            case 'ArrowLeft':
                newIndex = Math.max(0, currentIndex - 1);
                break;
            case 'ArrowRight':
                newIndex = Math.min(calendarDays.length - 1, currentIndex + 1);
                break;
            case 'ArrowUp':
                newIndex = Math.max(0, currentIndex - 7);
                break;
            case 'ArrowDown':
                newIndex = Math.min(calendarDays.length - 1, currentIndex + 7);
                break;
            case 'Enter':
            case ' ':
                this.handleDaySelect(currentFocused);
                event.preventDefault();
                return;
            default:
                return;
        }
        
        if (newIndex !== currentIndex) {
            event.preventDefault();
            calendarDays[currentIndex].setAttribute('tabindex', '-1');
            calendarDays[newIndex].setAttribute('tabindex', '0');
            calendarDays[newIndex].focus();
        }
    }

    handleResize() {
        // Ajustar layout responsivo
        this.adjustResponsiveLayout();
    }

    showVacationDetails(vacationId) {
        const modal = document.getElementById('vacationModal');
        const modalBody = document.getElementById('vacationModalBody');
        
        if (!modal || !modalBody) return;
        
        // Mostrar loading
        modalBody.innerHTML = this.getLoadingHTML();
        
        // Mostrar modal
        const bootstrapModal = new bootstrap.Modal(modal);
        bootstrapModal.show();
        
        // Buscar dados da féria
        fetch(`/ferias/solicitacoes/${vacationId}/`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    modalBody.innerHTML = this.getVacationDetailsHTML(data.data);
                    this.setupModalAnimations();
                } else {
                    modalBody.innerHTML = this.getErrorHTML('Erro ao carregar detalhes');
                }
            })
            .catch(error => {
                console.error('Erro ao buscar detalhes da féria:', error);
                modalBody.innerHTML = this.getErrorHTML('Erro de conexão');
            });
    }

    animateCounters() {
        const counters = document.querySelectorAll('.stat-number');
        counters.forEach(counter => {
            const target = parseInt(counter.textContent);
            const duration = 2000;
            const step = target / (duration / 16);
            let current = 0;
            
            const timer = setInterval(() => {
                current += step;
                if (current >= target) {
                    counter.textContent = target;
                    clearInterval(timer);
                } else {
                    counter.textContent = Math.floor(current);
                }
            }, 16);
        });
    }

    animateNumber(element) {
        const target = parseInt(element.textContent);
        const duration = 1500;
        const step = target / (duration / 16);
        let current = 0;
        
        element.textContent = '0';
        
        const timer = setInterval(() => {
            current += step;
            if (current >= target) {
                element.textContent = target;
                clearInterval(timer);
            } else {
                element.textContent = Math.floor(current);
            }
        }, 16);
    }

    showTooltip(event, text) {
        const tooltip = document.createElement('div');
        tooltip.className = 'custom-tooltip';
        tooltip.textContent = text;
        tooltip.style.cssText = `
            position: absolute;
            background: rgba(0, 0, 0, 0.9);
            color: white;
            padding: 8px 12px;
            border-radius: 8px;
            font-size: 0.875rem;
            font-weight: 500;
            z-index: 1000;
            pointer-events: none;
            opacity: 0;
            transform: translateY(10px);
            transition: all 0.3s ease;
            max-width: 200px;
            word-wrap: break-word;
        `;
        
        document.body.appendChild(tooltip);
        
        const rect = event.target.getBoundingClientRect();
        tooltip.style.left = `${rect.left + rect.width / 2 - tooltip.offsetWidth / 2}px`;
        tooltip.style.top = `${rect.top - tooltip.offsetHeight - 10}px`;
        
        setTimeout(() => {
            tooltip.style.opacity = '1';
            tooltip.style.transform = 'translateY(0)';
        }, 10);
        
        this.currentTooltip = tooltip;
    }

    hideTooltip() {
        if (this.currentTooltip) {
            this.currentTooltip.style.opacity = '0';
            this.currentTooltip.style.transform = 'translateY(10px)';
            setTimeout(() => {
                if (this.currentTooltip && this.currentTooltip.parentNode) {
                    this.currentTooltip.parentNode.removeChild(this.currentTooltip);
                }
                this.currentTooltip = null;
            }, 300);
        }
    }

    highlightDay(day) {
        day.style.background = 'linear-gradient(135deg, rgba(59, 130, 246, 0.1), rgba(59, 130, 246, 0.2))';
        day.style.borderColor = 'rgba(59, 130, 246, 0.5)';
        day.style.transform = 'scale(1.02)';
    }

    unhighlightDay(day) {
        day.style.background = '';
        day.style.borderColor = '';
        day.style.transform = '';
    }

    handleDaySelect(day) {
        const events = day.querySelectorAll('.vacation-event');
        if (events.length > 0) {
            // Se há eventos, mostrar o primeiro
            events[0].click();
        } else {
            // Mostrar informações do dia
            this.showDayInfo(day);
        }
    }

    showDayInfo(day) {
        const dayNumber = day.querySelector('.day-number').textContent;
        const currentDate = new Date();
        const dayInfo = {
            day: dayNumber,
            month: currentDate.getMonth() + 1,
            year: currentDate.getFullYear(),
            events: day.querySelectorAll('.vacation-event').length
        };
        
        console.log('Informações do dia:', dayInfo);
        // Aqui você pode implementar um modal ou tooltip com informações do dia
    }

    showLoadingState() {
        const loadingOverlay = document.createElement('div');
        loadingOverlay.className = 'loading-overlay';
        loadingOverlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(255, 255, 255, 0.9);
            backdrop-filter: blur(10px);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
            opacity: 0;
            transition: opacity 0.3s ease;
        `;
        
        loadingOverlay.innerHTML = `
            <div style="text-align: center; color: #3b82f6;">
                <div style="width: 48px; height: 48px; border: 4px solid #e5e7eb; border-top: 4px solid #3b82f6; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 16px;"></div>
                <div style="font-weight: 600; font-size: 1.125rem;">Carregando...</div>
            </div>
        `;
        
        document.body.appendChild(loadingOverlay);
        
        setTimeout(() => {
            loadingOverlay.style.opacity = '1';
        }, 10);
        
        this.currentLoadingOverlay = loadingOverlay;
    }

    hideLoadingState() {
        if (this.currentLoadingOverlay) {
            this.currentLoadingOverlay.style.opacity = '0';
            setTimeout(() => {
                if (this.currentLoadingOverlay && this.currentLoadingOverlay.parentNode) {
                    this.currentLoadingOverlay.parentNode.removeChild(this.currentLoadingOverlay);
                }
                this.currentLoadingOverlay = null;
            }, 300);
        }
    }

    adjustResponsiveLayout() {
        const width = window.innerWidth;
        const calendarDays = document.querySelectorAll('.calendar-day');
        
        if (width < 768) {
            // Layout mobile
            calendarDays.forEach(day => {
                day.style.minHeight = '60px';
            });
        } else if (width < 1024) {
            // Layout tablet
            calendarDays.forEach(day => {
                day.style.minHeight = '80px';
            });
        } else {
            // Layout desktop
            calendarDays.forEach(day => {
                day.style.minHeight = '120px';
            });
        }
    }

    setupModalAnimations() {
        const modalElements = document.querySelectorAll('.vacation-details .info-item');
        modalElements.forEach((element, index) => {
            element.style.opacity = '0';
            element.style.transform = 'translateY(20px)';
            
            setTimeout(() => {
                element.style.transition = 'all 0.3s ease';
                element.style.opacity = '1';
                element.style.transform = 'translateY(0)';
            }, index * 100);
        });
    }

    getLoadingHTML() {
        return `
            <div class="loading-spinner">
                <i class="fas fa-spinner fa-spin"></i>
                <span>Carregando detalhes...</span>
            </div>
        `;
    }

    getVacationDetailsHTML(data) {
        return `
            <div class="vacation-details">
                <div class="detail-header">
                    <div class="employee-avatar large">
                        ${data.employee.name.charAt(0).toUpperCase()}
                    </div>
                    <div class="employee-info">
                        <h4>${data.employee.name}</h4>
                        <p>${data.employee.department} - ${data.employee.position}</p>
                    </div>
                    <div class="status-badge status-${data.status_key}">
                        ${data.status}
                    </div>
                </div>
                
                <div class="detail-content">
                    <div class="info-grid">
                        <div class="info-item">
                            <div class="info-label">
                                <i class="fas fa-calendar-plus"></i>
                                Data de Início
                            </div>
                            <div class="info-value">${data.period.start_date}</div>
                        </div>
                        
                        <div class="info-item">
                            <div class="info-label">
                                <i class="fas fa-calendar-minus"></i>
                                Data de Fim
                            </div>
                            <div class="info-value">${data.period.end_date}</div>
                        </div>
                        
                        <div class="info-item">
                            <div class="info-label">
                                <i class="fas fa-clock"></i>
                                Duração
                            </div>
                            <div class="info-value">${data.period.days_requested} dias</div>
                        </div>
                        
                        <div class="info-item">
                            <div class="info-label">
                                <i class="fas fa-calendar-check"></i>
                                Data da Solicitação
                            </div>
                            <div class="info-value">${data.request_date}</div>
                        </div>
                    </div>
                    
                    ${data.observations ? `
                        <div class="observations">
                            <div class="info-label">
                                <i class="fas fa-comment"></i>
                                Observações
                            </div>
                            <div class="info-value">${data.observations}</div>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    }

    getErrorHTML(message) {
        return `
            <div class="error-state">
                <i class="fas fa-exclamation-triangle"></i>
                <h4>Erro</h4>
                <p>${message}</p>
            </div>
        `;
    }
}

// Utilitários
class CalendarUtils {
    static formatDate(date, format = 'dd/mm/yyyy') {
        const d = new Date(date);
        const day = String(d.getDate()).padStart(2, '0');
        const month = String(d.getMonth() + 1).padStart(2, '0');
        const year = d.getFullYear();
        
        return format
            .replace('dd', day)
            .replace('mm', month)
            .replace('yyyy', year);
    }
    
    static getDaysDifference(date1, date2) {
        const d1 = new Date(date1);
        const d2 = new Date(date2);
        const diffTime = Math.abs(d2 - d1);
        return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    }
    
    static isWeekend(date) {
        const d = new Date(date);
        const day = d.getDay();
        return day === 0 || day === 6;
    }
    
    static getMonthName(monthIndex) {
        const months = [
            'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
            'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
        ];
        return months[monthIndex];
    }
}

// Inicialização
document.addEventListener('DOMContentLoaded', function() {
    // Inicializar calendário moderno
    window.modernCalendar = new ModernCalendar();
    
    // Adicionar estilos de animação CSS
    const style = document.createElement('style');
    style.textContent = `
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .animate-in {
            animation: slideInUp 0.6s cubic-bezier(0.4, 0, 0.2, 1) forwards;
        }
        
        @keyframes slideInUp {
            from {
                opacity: 0;
                transform: translateY(30px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        
        .custom-tooltip {
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        }
        
        .loading-overlay {
            backdrop-filter: blur(10px);
        }
    `;
    document.head.appendChild(style);
    
    console.log('✅ Calendário Moderno carregado com sucesso');
});

// Exportar para uso global
window.CalendarUtils = CalendarUtils;