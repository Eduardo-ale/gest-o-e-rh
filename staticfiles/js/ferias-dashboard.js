// JavaScript moderno para o dashboard de gestão de férias

document.addEventListener('DOMContentLoaded', function () {
    // Configurações de animação
    const animationConfig = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    // Intersection Observer para animações de entrada
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';

                // Adicionar classe de animação específica
                if (entry.target.classList.contains('vacation-card')) {
                    entry.target.classList.add('animate-in');
                }
            }
        });
    }, animationConfig);

    // Observar elementos com animação
    document.querySelectorAll('.fade-in-up, .slide-in-right, .vacation-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        el.style.transition = 'all 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
        observer.observe(el);
    });

    // Animação de contadores específica para férias
    function animateVacationCounter(element) {
        const target = parseInt(element.dataset.target) || parseInt(element.textContent);
        const duration = 2000;
        const start = performance.now();

        function updateCounter(currentTime) {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);

            // Easing function suave
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(target * easeOutQuart);

            element.textContent = current;

            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            }
        }

        requestAnimationFrame(updateCounter);
    }

    // Observer para contadores
    const counterObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateVacationCounter(entry.target);
                counterObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });

    document.querySelectorAll('.counter, .vacation-counter').forEach(counter => {
        counterObserver.observe(counter);
    });

    // Efeito de parallax no header
    let ticking = false;
    function updateVacationParallax() {
        const scrolled = window.pageYOffset;
        const header = document.querySelector('.vacation-gradient-bg');
        if (header) {
            header.style.transform = `translateY(${scrolled * 0.3}px)`;
        }
        ticking = false;
    }

    window.addEventListener('scroll', () => {
        if (!ticking) {
            requestAnimationFrame(updateVacationParallax);
            ticking = true;
        }
    });

    // Efeito ripple nos botões
    function createVacationRipple(event) {
        const button = event.currentTarget;
        const ripple = document.createElement('span');
        const rect = button.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const x = event.clientX - rect.left - size / 2;
        const y = event.clientY - rect.top - size / 2;

        ripple.style.width = ripple.style.height = size + 'px';
        ripple.style.left = x + 'px';
        ripple.style.top = y + 'px';
        ripple.classList.add('ripple');

        button.appendChild(ripple);

        setTimeout(() => {
            ripple.remove();
        }, 600);
    }

    document.querySelectorAll('.btn-vacation-primary, .btn-vacation-secondary').forEach(button => {
        button.addEventListener('click', createVacationRipple);
    });

    // Hover effects para cards de estatísticas
    document.querySelectorAll('.vacation-card').forEach(card => {
        card.addEventListener('mouseenter', function () {
            this.style.transform = 'translateY(-12px) scale(1.02)';
        });

        card.addEventListener('mouseleave', function () {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });

    // Animação de loading para transições
    function showVacationLoader() {
        const loader = document.createElement('div');
        loader.className = 'fixed inset-0 bg-white bg-opacity-95 flex items-center justify-center z-50';
        loader.innerHTML = `
            <div class="text-center">
                <div class="vacation-loading-spinner w-16 h-16 border-4 border-blue-200 border-t-blue-600 rounded-full mx-auto mb-4"></div>
                <p class="text-gray-700 font-medium">Carregando gestão de férias...</p>
                <div class="mt-2 flex justify-center space-x-1">
                    <div class="w-2 h-2 bg-blue-500 rounded-full animate-bounce"></div>
                    <div class="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style="animation-delay: 0.1s;"></div>
                    <div class="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style="animation-delay: 0.2s;"></div>
                </div>
            </div>
        `;
        document.body.appendChild(loader);
        document.body.style.overflow = 'hidden';

        setTimeout(() => {
            loader.remove();
            document.body.style.overflow = '';
        }, 1200);
    }

    // Adicionar loading aos links principais
    document.querySelectorAll('a[href*="ferias"]').forEach(link => {
        link.addEventListener('click', showVacationLoader);
    });

    // Tooltip dinâmico para datas
    function createVacationTooltip(element, text) {
        const tooltip = document.createElement('div');
        tooltip.className = 'vacation-tooltip-dynamic';
        tooltip.textContent = text;
        tooltip.style.cssText = `
            position: absolute;
            background: rgba(59, 130, 246, 0.9);
            color: white;
            padding: 0.5rem 1rem;
            border-radius: 0.5rem;
            font-size: 0.875rem;
            white-space: nowrap;
            z-index: 1000;
            opacity: 0;
            transform: translateY(10px);
            transition: all 0.3s ease;
            pointer-events: none;
        `;

        document.body.appendChild(tooltip);

        const rect = element.getBoundingClientRect();
        tooltip.style.left = rect.left + rect.width / 2 - tooltip.offsetWidth / 2 + 'px';
        tooltip.style.top = rect.top - tooltip.offsetHeight - 10 + 'px';

        setTimeout(() => {
            tooltip.style.opacity = '1';
            tooltip.style.transform = 'translateY(0)';
        }, 10);

        return tooltip;
    }

    // Adicionar tooltips às datas
    document.querySelectorAll('.date-value').forEach(element => {
        let tooltip;

        element.addEventListener('mouseenter', function () {
            const date = this.textContent;
            tooltip = createVacationTooltip(this, `Data: ${date}`);
        });

        element.addEventListener('mouseleave', function () {
            if (tooltip) {
                tooltip.remove();
            }
        });
    });

    // Animação de digitação para títulos
    function typeWriter(element, text, speed = 100) {
        let i = 0;
        element.textContent = '';

        function type() {
            if (i < text.length) {
                element.textContent += text.charAt(i);
                i++;
                setTimeout(type, speed);
            }
        }

        type();
    }

    // Aplicar efeito de digitação ao título principal (opcional)
    const mainTitle = document.querySelector('.vacation-main-title');
    if (mainTitle) {
        const originalText = mainTitle.textContent;
        setTimeout(() => {
            typeWriter(mainTitle, originalText, 80);
        }, 500);
    }

    // Smooth scroll para links internos
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Filtros dinâmicos para status
    function setupStatusFilters() {
        const statusButtons = document.querySelectorAll('.status-filter-btn');
        const requestItems = document.querySelectorAll('.request-list-item');

        statusButtons.forEach(button => {
            button.addEventListener('click', function () {
                const filterStatus = this.dataset.status;

                // Atualizar botões ativos
                statusButtons.forEach(btn => btn.classList.remove('active'));
                this.classList.add('active');

                // Filtrar itens
                requestItems.forEach(item => {
                    const itemStatus = item.dataset.status;
                    if (filterStatus === 'all' || itemStatus === filterStatus) {
                        item.style.display = 'block';
                        item.style.animation = 'fadeInUp 0.3s ease-out';
                    } else {
                        item.style.display = 'none';
                    }
                });
            });
        });
    }

    // Inicializar filtros se existirem
    if (document.querySelector('.status-filter-btn')) {
        setupStatusFilters();
    }

    // Calendário interativo
    function setupVacationCalendar() {
        const calendarDays = document.querySelectorAll('.vacation-calendar-day');

        calendarDays.forEach(day => {
            day.addEventListener('click', function () {
                const date = this.dataset.date;
                const hasVacation = this.classList.contains('has-vacation');

                if (hasVacation) {
                    // Mostrar detalhes das férias
                    showVacationDetails(date);
                }
            });
        });
    }

    // Mostrar detalhes das férias
    function showVacationDetails(date) {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.innerHTML = `
            <div class="vacation-card max-w-md w-full mx-4 p-6">
                <h3 class="text-lg font-bold text-gray-900 mb-4">Férias em ${date}</h3>
                <p class="text-gray-600 mb-4">Detalhes das férias para esta data.</p>
                <button class="btn-vacation-primary w-full" onclick="this.closest('.fixed').remove()">
                    Fechar
                </button>
            </div>
        `;

        document.body.appendChild(modal);

        // Fechar ao clicar fora
        modal.addEventListener('click', function (e) {
            if (e.target === modal) {
                modal.remove();
            }
        });
    }

    // Inicializar calendário se existir
    if (document.querySelector('.vacation-calendar-day')) {
        setupVacationCalendar();
    }

    // Notificações de férias próximas do vencimento
    function checkExpiringVacations() {
        const expiringItems = document.querySelectorAll('.urgency-high');

        if (expiringItems.length > 0) {
            setTimeout(() => {
                const notification = document.createElement('div');
                notification.className = 'fixed top-4 right-4 vacation-card p-4 max-w-sm z-50';
                notification.innerHTML = `
                    <div class="flex items-center">
                        <i class="fas fa-exclamation-triangle text-red-500 mr-3"></i>
                        <div>
                            <h4 class="font-bold text-gray-900">Atenção!</h4>
                            <p class="text-sm text-gray-600">${expiringItems.length} período(s) próximo(s) do vencimento</p>
                        </div>
                        <button class="ml-auto text-gray-400 hover:text-gray-600" onclick="this.closest('.fixed').remove()">
                            <i class="fas fa-times"></i>
                        </button>
                    </div>
                `;

                document.body.appendChild(notification);

                // Auto-remover após 5 segundos
                setTimeout(() => {
                    if (notification.parentNode) {
                        notification.remove();
                    }
                }, 5000);
            }, 2000);
        }
    }

    // Verificar férias próximas do vencimento
    checkExpiringVacations();

    // Adicionar classe de carregamento concluído
    setTimeout(() => {
        document.body.classList.add('vacation-loaded');
    }, 1000);
});

// CSS adicional para animações
const vacationStyles = `
    .ripple {
        position: absolute;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.6);
        transform: scale(0);
        animation: ripple-animation 0.6s linear;
        pointer-events: none;
    }
    
    @keyframes ripple-animation {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
    
    .vacation-loading-spinner {
        animation: spin 1s linear infinite;
    }
    
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
    }
    
    .animate-bounce {
        animation: bounce 1s infinite;
    }
    
    @keyframes bounce {
        0%, 100% {
            transform: translateY(-25%);
            animation-timing-function: cubic-bezier(0.8, 0, 1, 1);
        }
        50% {
            transform: translateY(0);
            animation-timing-function: cubic-bezier(0, 0, 0.2, 1);
        }
    }
    
    .vacation-card.animate-in {
        animation: slideInUp 0.6s ease-out;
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
    
    .vacation-loaded .vacation-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .status-filter-btn.active {
        background: var(--vacation-primary);
        color: white;
        transform: scale(1.05);
    }
    
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = vacationStyles;
document.head.appendChild(styleSheet);