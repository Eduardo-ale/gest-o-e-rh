/**
 * JavaScript específico para o dashboard de controle de ponto
 * Funcionalidades modernas e interativas
 */

class PontoDashboard {
    constructor() {
        this.refreshInterval = null;
        this.clockInterval = null;
        this.init();
    }

    init() {
        this.setupClock();
        this.setupAnimations();
        this.setupCounters();
        this.setupAutoRefresh();
        this.setupNotifications();
        this.setupKeyboardShortcuts();
    }

    setupClock() {
        this.updateClock();
        this.clockInterval = setInterval(() => this.updateClock(), 1000);
    }

    updateClock() {
        const now = new Date();
        const timeString = now.toLocaleTimeString('pt-BR');
        const dateString = now.toLocaleDateString('pt-BR', {
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });

        const timeElement = document.getElementById('currentTime');
        const dateElement = document.getElementById('currentDate');

        if (timeElement) {
            timeElement.textContent = timeString;
            // Adicionar efeito de piscar nos dois pontos
            if (now.getSeconds() % 2 === 0) {
                timeElement.style.opacity = '0.8';
            } else {
                timeElement.style.opacity = '1';
            }
        }
        
        if (dateElement) {
            dateElement.textContent = dateString;
        }
    }

    setupAnimations() {
        // Intersection Observer para animações
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        };

        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                }
            });
        }, observerOptions);

        // Observar elementos com animação
        document.querySelectorAll('.fade-in-up, .fade-in-left, .fade-in-right').forEach(el => {
            observer.observe(el);
        });
    }

    setupCounters() {
        const counters = document.querySelectorAll('.counter');
        
        const counterObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    this.animateCounter(entry.target);
                    counterObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.5 });

        counters.forEach(counter => counterObserver.observe(counter));
    }

    animateCounter(element) {
        const target = parseInt(element.dataset.target) || 0;
        const duration = 2000;
        const start = performance.now();

        function updateCounter(currentTime) {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);

            // Easing function para suavizar a animação
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(target * easeOutQuart);

            element.textContent = current;

            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            }
        }

        requestAnimationFrame(updateCounter);
    }

    setupAutoRefresh() {
        // Atualizar dados a cada 30 segundos
        this.refreshInterval = setInterval(() => {
            this.refreshDashboardData();
        }, 30000);
    }

    async refreshDashboardData() {
        try {
            // Simular refresh dos dados (implementar endpoint se necessário)
            console.log('Refreshing dashboard data...');
            
            // Aqui você pode fazer uma requisição AJAX para atualizar os dados
            // const response = await fetch('/ponto/api/dashboard-stats/');
            // const data = await response.json();
            // this.updateStats(data);
            
        } catch (error) {
            console.error('Erro ao atualizar dados:', error);
        }
    }

    updateStats(data) {
        // Atualizar contadores com novos dados
        const counters = {
            'total_records_today': data.total_records_today,
            'employees_present': data.employees_present,
            'late_arrivals': data.late_arrivals,
            'pending_approvals': data.pending_approvals
        };

        Object.entries(counters).forEach(([key, value]) => {
            const element = document.querySelector(`[data-target="${value}"]`);
            if (element) {
                element.dataset.target = value;
                this.animateCounter(element);
            }
        });
    }

    setupNotifications() {
        // Verificar se há notificações importantes
        this.checkForNotifications();
        
        // Verificar a cada 5 minutos
        setInterval(() => {
            this.checkForNotifications();
        }, 300000);
    }

    checkForNotifications() {
        const now = new Date();
        const currentTime = now.getHours() * 60 + now.getMinutes();
        
        // Notificações baseadas no horário
        const notifications = [
            {
                time: 8 * 60 + 50, // 08:50
                message: 'Lembrete: Horário de entrada em 10 minutos!',
                type: 'info'
            },
            {
                time: 12 * 60, // 12:00
                message: 'Horário de almoço! Não esqueça de bater o ponto.',
                type: 'warning'
            },
            {
                time: 13 * 60, // 13:00
                message: 'Volta do almoço! Lembre-se de registrar seu retorno.',
                type: 'info'
            },
            {
                time: 17 * 60 + 50, // 17:50
                message: 'Quase no fim do expediente! Prepare-se para a saída.',
                type: 'success'
            }
        ];

        notifications.forEach(notification => {
            if (Math.abs(currentTime - notification.time) <= 1) { // Margem de 1 minuto
                this.showNotification(notification.message, notification.type);
            }
        });
    }

    showNotification(message, type = 'info', duration = 5000) {
        const container = this.getNotificationContainer();
        
        const notification = document.createElement('div');
        const colors = {
            success: 'bg-green-500',
            error: 'bg-red-500',
            warning: 'bg-yellow-500',
            info: 'bg-blue-500'
        };

        notification.className = `${colors[type]} text-white px-6 py-4 rounded-lg shadow-lg transform translate-x-full transition-transform duration-300 max-w-sm mb-4`;
        notification.innerHTML = `
            <div class="flex items-center justify-between">
                <div class="flex items-center">
                    <i class="fas fa-${this.getNotificationIcon(type)} mr-3"></i>
                    <span>${message}</span>
                </div>
                <button class="ml-4 text-white hover:text-gray-200" onclick="this.parentElement.parentElement.remove()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        `;

        container.appendChild(notification);

        // Animar entrada
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
        }, 10);

        // Auto remover
        setTimeout(() => {
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => notification.remove(), 300);
        }, duration);
    }

    getNotificationContainer() {
        let container = document.getElementById('notification-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notification-container';
            container.className = 'fixed top-4 right-4 z-50';
            document.body.appendChild(container);
        }
        return container;
    }

    getNotificationIcon(type) {
        const icons = {
            success: 'check-circle',
            error: 'exclamation-triangle',
            warning: 'exclamation-circle',
            info: 'info-circle'
        };
        return icons[type] || 'info-circle';
    }

    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl + P = Bater Ponto
            if (e.ctrlKey && e.key === 'p') {
                e.preventDefault();
                window.location.href = '/ponto/bater-ponto/';
            }
            
            // Ctrl + R = Refresh manual
            if (e.ctrlKey && e.key === 'r' && e.shiftKey) {
                e.preventDefault();
                this.refreshDashboardData();
                this.showNotification('Dashboard atualizado!', 'success', 2000);
            }
        });
    }

    // Método para adicionar efeitos visuais aos cards
    enhanceCards() {
        const cards = document.querySelectorAll('.stats-card, .action-button, .record-item');
        
        cards.forEach(card => {
            // Efeito de hover melhorado
            card.addEventListener('mouseenter', function() {
                this.style.transform = 'translateY(-8px) scale(1.02)';
            });
            
            card.addEventListener('mouseleave', function() {
                this.style.transform = 'translateY(0) scale(1)';
            });
            
            // Efeito de clique
            card.addEventListener('mousedown', function() {
                this.style.transform = 'translateY(-4px) scale(0.98)';
            });
            
            card.addEventListener('mouseup', function() {
                this.style.transform = 'translateY(-8px) scale(1.02)';
            });
        });
    }

    // Método para detectar inatividade
    setupInactivityDetection() {
        let inactivityTimer;
        const inactivityTime = 30 * 60 * 1000; // 30 minutos

        const resetTimer = () => {
            clearTimeout(inactivityTimer);
            inactivityTimer = setTimeout(() => {
                this.showNotification(
                    'Você está inativo há 30 minutos. Considere fazer uma pausa!',
                    'warning',
                    10000
                );
            }, inactivityTime);
        };

        // Eventos que resetam o timer
        ['mousedown', 'mousemove', 'keypress', 'scroll', 'touchstart'].forEach(event => {
            document.addEventListener(event, resetTimer, true);
        });

        resetTimer();
    }

    // Método para salvar preferências do usuário
    saveUserPreferences() {
        const preferences = {
            autoRefresh: true,
            notificationsEnabled: true,
            theme: 'light'
        };
        
        localStorage.setItem('pontoDashboardPrefs', JSON.stringify(preferences));
    }

    loadUserPreferences() {
        const saved = localStorage.getItem('pontoDashboardPrefs');
        if (saved) {
            const preferences = JSON.parse(saved);
            // Aplicar preferências carregadas
            return preferences;
        }
        return null;
    }

    // Cleanup ao sair da página
    destroy() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
        if (this.clockInterval) {
            clearInterval(this.clockInterval);
        }
    }
}

// Inicializar quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', () => {
    const dashboard = new PontoDashboard();
    
    // Cleanup ao sair da página
    window.addEventListener('beforeunload', () => {
        dashboard.destroy();
    });
    
    // Melhorar cards após carregamento
    setTimeout(() => {
        dashboard.enhanceCards();
        dashboard.setupInactivityDetection();
    }, 1000);
});

// Adicionar estilos CSS dinâmicos
const dynamicStyles = `
    .animate-in {
        animation: slideInUp 0.6s ease-out forwards;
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
    
    .stats-card,
    .action-button,
    .record-item {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    @media (prefers-reduced-motion: reduce) {
        .animate-in,
        .stats-card,
        .action-button,
        .record-item {
            animation: none !important;
            transition: none !important;
        }
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = dynamicStyles;
document.head.appendChild(styleSheet);