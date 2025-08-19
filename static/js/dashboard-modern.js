// JavaScript moderno para o dashboard principal

document.addEventListener('DOMContentLoaded', function() {
    // Tratamento de erros mais robusto
    try {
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
                if (entry.target.classList.contains('stat-card')) {
                    entry.target.classList.add('animate-in');
                }
            }
        });
    }, animationConfig);
    
    // Observar elementos com animação
    document.querySelectorAll('.fade-in-up, .stat-card, .quick-access, .info-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        el.style.transition = 'all 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
        observer.observe(el);
    });
    
    // Animação de contadores
    function animateDashboardCounter(element) {
        const target = parseInt(element.dataset.target) || parseInt(element.textContent);
        const isOK = element.textContent.trim() === 'OK';
        
        if (isOK) return; // Não animar texto "OK"
        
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
                animateDashboardCounter(entry.target);
                counterObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });
    
    document.querySelectorAll('.stat-number').forEach(counter => {
        counterObserver.observe(counter);
    });
    
    // Efeito de hover nos cards de acesso rápido
    document.querySelectorAll('.quick-item').forEach(item => {
        item.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-8px) scale(1.05)';
        });
        
        item.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
    
    // Efeito de hover nos cards de estatísticas
    document.querySelectorAll('.stat-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            const icon = this.querySelector('.stat-icon');
            if (icon) {
                icon.style.transform = 'scale(1.1) rotate(5deg)';
            }
        });
        
        card.addEventListener('mouseleave', function() {
            const icon = this.querySelector('.stat-icon');
            if (icon) {
                icon.style.transform = 'scale(1) rotate(0deg)';
            }
        });
    });
    
    // Animação de loading para transições
    function showDashboardLoader() {
        const loader = document.createElement('div');
        loader.className = 'fixed inset-0 bg-white bg-opacity-95 flex items-center justify-center z-50';
        loader.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(255, 255, 255, 0.95);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
        `;
        
        loader.innerHTML = `
            <div style="text-align: center;">
                <div class="dashboard-loading-spinner" style="
                    width: 4rem;
                    height: 4rem;
                    border: 4px solid #e2e8f0;
                    border-top: 4px solid #667eea;
                    border-radius: 50%;
                    margin: 0 auto 1rem;
                    animation: spin 1s linear infinite;
                "></div>
                <p style="color: #4a5568; font-weight: 500;">Carregando...</p>
                <div style="margin-top: 0.5rem; display: flex; justify-content: center; gap: 0.25rem;">
                    <div style="width: 0.5rem; height: 0.5rem; background: #667eea; border-radius: 50%; animation: bounce 1s infinite;"></div>
                    <div style="width: 0.5rem; height: 0.5rem; background: #667eea; border-radius: 50%; animation: bounce 1s infinite; animation-delay: 0.1s;"></div>
                    <div style="width: 0.5rem; height: 0.5rem; background: #667eea; border-radius: 50%; animation: bounce 1s infinite; animation-delay: 0.2s;"></div>
                </div>
            </div>
        `;
        
        document.body.appendChild(loader);
        document.body.style.overflow = 'hidden';
        
        setTimeout(() => {
            loader.remove();
            document.body.style.overflow = '';
        }, 1000);
    }
    
    // Adicionar loading aos links de navegação
    document.querySelectorAll('.quick-item').forEach(link => {
        link.addEventListener('click', function(e) {
            // Não adicionar loading para links externos ou admin
            if (this.href.includes('/admin/') || this.href.startsWith('http')) {
                return;
            }
            showDashboardLoader();
        });
    });
    
    // Tooltip dinâmico para estatísticas
    function createDashboardTooltip(element, text) {
        const tooltip = document.createElement('div');
        tooltip.className = 'dashboard-tooltip-dynamic';
        tooltip.textContent = text;
        tooltip.style.cssText = `
            position: absolute;
            background: rgba(26, 32, 44, 0.9);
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
    
    // Adicionar tooltips aos ícones de estatísticas
    document.querySelectorAll('.stat-icon').forEach(icon => {
        let tooltip;
        
        icon.addEventListener('mouseenter', function() {
            const card = this.closest('.stat-card');
            const title = card.querySelector('h3').textContent;
            tooltip = createDashboardTooltip(this, `Estatística: ${title}`);
        });
        
        icon.addEventListener('mouseleave', function() {
            if (tooltip) {
                tooltip.remove();
            }
        });
    });
    
    // Animação de digitação para o título de boas-vindas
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
    
    // Aplicar efeito de digitação ao título (opcional)
    const welcomeTitle = document.querySelector('.welcome-title-text');
    if (welcomeTitle) {
        const originalText = welcomeTitle.textContent;
        setTimeout(() => {
            typeWriter(welcomeTitle, originalText, 80);
        }, 500);
    }
    
    // Atualização dinâmica de estatísticas (simulação)
    function updateDashboardStats() {
        const statNumbers = document.querySelectorAll('.stat-number');
        
        statNumbers.forEach(stat => {
            if (stat.textContent === 'OK') return;
            
            const currentValue = parseInt(stat.textContent) || 0;
            const variation = Math.floor(Math.random() * 3); // 0-2 variação
            const newValue = Math.max(0, currentValue + variation);
            
            // Animação suave para o novo valor
            if (newValue !== currentValue) {
                stat.style.transform = 'scale(1.1)';
                stat.style.color = '#667eea';
                
                setTimeout(() => {
                    stat.textContent = newValue;
                    stat.style.transform = 'scale(1)';
                    stat.style.color = '#1a202c';
                }, 200);
            }
        });
    }
    
    // Função disponível globalmente para uso opcional
    window.updateDashboardStats = updateDashboardStats;
    
    // Atualizar estatísticas a cada 30 segundos (opcional)
    // setInterval(updateDashboardStats, 30000);
    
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
    
    // Efeito de parallax sutil no fundo
    let ticking = false;
    function updateDashboardParallax() {
        const scrolled = window.scrollY || window.pageYOffset;
        
        // Aplicar efeito sutil de movimento no fundo
        document.documentElement.style.setProperty('--scroll-y', scrolled + 'px');
        
        ticking = false;
    }
    
    window.addEventListener('scroll', () => {
        if (!ticking) {
            requestAnimationFrame(updateDashboardParallax);
            ticking = true;
        }
    });
    
    // Detecção de tema escuro
    function detectDarkMode() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            document.body.classList.add('dark-mode');
        }
    }
    
    // Aplicar detecção de tema
    detectDarkMode();
    
    // Escutar mudanças no tema
    if (window.matchMedia) {
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', detectDarkMode);
    }
    
        // Adicionar classe de carregamento concluído
        setTimeout(() => {
            if (document.body) {
                document.body.classList.add('dashboard-loaded');
            }
        }, 1000);
        
        // Efeito de ondulação nos cards
        const cardElements = document.querySelectorAll('.stat-card, .quick-item');
        if (cardElements.length > 0) {
            cardElements.forEach(element => {
                element.addEventListener('click', function(event) {
                    try {
                        const ripple = document.createElement('span');
                        const rect = this.getBoundingClientRect();
                        const size = Math.max(rect.width, rect.height);
                        const x = event.clientX - rect.left - size / 2;
                        const y = event.clientY - rect.top - size / 2;
                        
                        ripple.style.cssText = `
                            position: absolute;
                            width: ${size}px;
                            height: ${size}px;
                            left: ${x}px;
                            top: ${y}px;
                            border-radius: 50%;
                            background: rgba(102, 126, 234, 0.3);
                            transform: scale(0);
                            animation: ripple-animation 0.6s linear;
                            pointer-events: none;
                        `;
                        
                        this.style.position = 'relative';
                        this.style.overflow = 'hidden';
                        this.appendChild(ripple);
                        
                        setTimeout(() => {
                            if (ripple && ripple.parentNode) {
                                ripple.remove();
                            }
                        }, 600);
                    } catch (e) {
                        // Silenciosamente ignora erros de ripple
                    }
                });
            });
        }
        
    } catch (error) {
        // Silenciosamente trata erros de inicialização
        console.log('Dashboard inicializado em modo de fallback');
    }
});

// CSS adicional para animações
const dashboardStyles = `
    @keyframes spin {
        from { transform: rotate(0deg); }
        to { transform: rotate(360deg); }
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
    
    @keyframes ripple-animation {
        to {
            transform: scale(4);
            opacity: 0;
        }
    }
    
    .stat-card.animate-in {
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
    
    .dashboard-loaded .stat-card,
    .dashboard-loaded .quick-item {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .dark-mode {
        filter: invert(1) hue-rotate(180deg);
    }
    
    .dark-mode img,
    .dark-mode video,
    .dark-mode iframe {
        filter: invert(1) hue-rotate(180deg);
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = dashboardStyles;
document.head.appendChild(styleSheet);