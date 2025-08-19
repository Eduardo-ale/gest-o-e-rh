/**
 * JavaScript específico para o dashboard de admissão
 * Funcionalidades modernas e interativas
 */

class AdmissaoDashboard {
    constructor() {
        this.init();
    }

    init() {
        this.setupAnimations();
        this.setupInteractions();
        this.setupNotifications();
        this.loadDashboardData();
    }

    setupAnimations() {
        // Configurar animações de entrada
        const animationObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                }
            });
        }, {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        });

        // Observar todos os elementos com animação
        document.querySelectorAll('.modern-card, .stats-grid > *, .feature-grid > *').forEach(el => {
            animationObserver.observe(el);
        });
    }

    setupInteractions() {
        // Configurar hover effects avançados
        document.querySelectorAll('.modern-card').forEach(card => {
            card.addEventListener('mouseenter', this.handleCardHover.bind(this));
            card.addEventListener('mouseleave', this.handleCardLeave.bind(this));
        });

        // Configurar cliques nos cards de estatísticas
        document.querySelectorAll('.stats-grid .modern-card').forEach(card => {
            card.addEventListener('click', this.handleStatCardClick.bind(this));
        });

        // Configurar botões com feedback visual
        document.querySelectorAll('.btn-modern').forEach(btn => {
            btn.addEventListener('click', this.handleButtonClick.bind(this));
        });
    }

    handleCardHover(event) {
        const card = event.currentTarget;
        const icon = card.querySelector('.float-animation');
        
        // Adicionar efeito de glow
        card.style.boxShadow = '0 25px 50px -12px rgba(0, 0, 0, 0.25), 0 0 0 1px rgba(59, 130, 246, 0.1)';
        
        // Acelerar animação do ícone
        if (icon) {
            icon.style.animationDuration = '1s';
        }
    }

    handleCardLeave(event) {
        const card = event.currentTarget;
        const icon = card.querySelector('.float-animation');
        
        // Remover efeito de glow
        card.style.boxShadow = '';
        
        // Restaurar animação do ícone
        if (icon) {
            icon.style.animationDuration = '3s';
        }
    }

    handleStatCardClick(event) {
        const card = event.currentTarget;
        const title = card.querySelector('p').textContent;
        
        // Mostrar modal com detalhes (simulado)
        this.showStatDetails(title);
    }

    handleButtonClick(event) {
        const button = event.currentTarget;
        
        // Adicionar efeito de loading
        const originalText = button.innerHTML;
        button.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Carregando...';
        button.disabled = true;
        
        // Simular carregamento
        setTimeout(() => {
            button.innerHTML = originalText;
            button.disabled = false;
        }, 1500);
    }

    showStatDetails(title) {
        // Redirecionar para páginas específicas baseado no título
        if (title.toLowerCase().includes('processos ativos')) {
            window.location.href = '/admissao/processos-ativos/';
        } else if (title.toLowerCase().includes('documentos pendentes')) {
            window.location.href = '/admissao/checklist/';
        } else if (title.toLowerCase().includes('validação')) {
            window.location.href = '/admissao/processos/?status=validacao';
        } else if (title.toLowerCase().includes('finalizados')) {
            window.location.href = '/admissao/processos/?status=finalizado';
        } else {
            // Fallback para outros casos
            window.location.href = '/admissao/processos/';
        }
    }

    setupNotifications() {
        // Sistema de notificações toast
        this.createNotificationContainer();
        
        // Mostrar notificação de boas-vindas
        setTimeout(() => {
            this.showNotification('Bem-vindo ao Dashboard de Admissão!', 'success');
        }, 2000);
    }

    createNotificationContainer() {
        const container = document.createElement('div');
        container.id = 'notification-container';
        container.className = 'fixed top-4 right-4 z-50 space-y-2';
        document.body.appendChild(container);
    }

    showNotification(message, type = 'info', duration = 5000) {
        const container = document.getElementById('notification-container');
        if (!container) return;

        const notification = document.createElement('div');
        const colors = {
            success: 'bg-green-500',
            error: 'bg-red-500',
            warning: 'bg-yellow-500',
            info: 'bg-blue-500'
        };

        notification.className = `${colors[type]} text-white px-6 py-4 rounded-lg shadow-lg transform translate-x-full transition-transform duration-300 max-w-sm`;
        notification.innerHTML = `
            <div class="flex items-center justify-between">
                <span>${message}</span>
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
            notification.style.transform = 'translateX(full)';
            setTimeout(() => notification.remove(), 300);
        }, duration);
    }

    loadDashboardData() {
        // Simular carregamento de dados
        const stats = [
            { selector: '[data-target="0"]', value: 0 },
            { selector: '[data-target="100"]', value: 100 }
        ];

        // Atualizar estatísticas com dados reais (simulados)
        setTimeout(() => {
            this.updateStats({
                processosAtivos: Math.floor(Math.random() * 10),
                documentosPendentes: Math.floor(Math.random() * 5),
                emValidacao: Math.floor(Math.random() * 3),
                finalizados: Math.floor(Math.random() * 20)
            });
        }, 1000);
    }

    updateStats(data) {
        const counters = document.querySelectorAll('.counter');
        const values = [data.processosAtivos, data.documentosPendentes, data.emValidacao, data.finalizados];
        
        counters.forEach((counter, index) => {
            if (index < values.length) {
                this.animateCounterTo(counter, values[index]);
            }
        });
    }

    animateCounterTo(element, targetValue) {
        const duration = 2000;
        const start = performance.now();
        const startValue = parseInt(element.textContent) || 0;

        function updateCounter(currentTime) {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(startValue + (targetValue - startValue) * easeOutQuart);
            
            element.textContent = current;
            
            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            }
        }
        
        requestAnimationFrame(updateCounter);
    }

    // Método para atualizar dados em tempo real
    startRealTimeUpdates() {
        setInterval(() => {
            this.loadDashboardData();
        }, 30000); // Atualizar a cada 30 segundos
    }
}

// Inicializar quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', () => {
    const dashboard = new AdmissaoDashboard();
    
    // Iniciar atualizações em tempo real após 5 segundos
    setTimeout(() => {
        dashboard.startRealTimeUpdates();
    }, 5000);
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
    
    .modern-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .modern-card:hover {
        transform: translateY(-8px) scale(1.02);
    }
    
    @media (prefers-reduced-motion: reduce) {
        .animate-in,
        .modern-card,
        .float-animation {
            animation: none !important;
            transition: none !important;
        }
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = dynamicStyles;
document.head.appendChild(styleSheet);