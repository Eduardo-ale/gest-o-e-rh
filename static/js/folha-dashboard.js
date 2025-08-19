// JavaScript moderno para o dashboard de folha de pagamento

document.addEventListener('DOMContentLoaded', function() {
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
                if (entry.target.classList.contains('payroll-card')) {
                    entry.target.classList.add('animate-in');
                }
            }
        });
    }, animationConfig);
    
    // Observar elementos com animação
    document.querySelectorAll('.fade-in-up, .slide-in-right, .payroll-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(30px)';
        el.style.transition = 'all 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
        observer.observe(el);
    });
    
    // Animação de contadores com formatação monetária
    function animateCounter(element) {
        const target = parseFloat(element.dataset.target) || parseFloat(element.textContent.replace(/[^\d.-]/g, ''));
        const isCurrency = element.classList.contains('money-value') || element.textContent.includes('R$');
        const isPercentage = element.textContent.includes('%');
        const duration = 2000;
        const start = performance.now();
        
        function updateCounter(currentTime) {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function suave
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = target * easeOutQuart;
            
            if (isCurrency) {
                element.textContent = `R$ ${current.toLocaleString('pt-BR', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                })}`;
            } else if (isPercentage) {
                element.textContent = `${Math.floor(current)}%`;
            } else {
                element.textContent = Math.floor(current);
            }
            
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
                animateCounter(entry.target);
                counterObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });
    
    document.querySelectorAll('.counter, .money-value').forEach(counter => {
        counterObserver.observe(counter);
    });
    
    // Efeito de parallax no header
    let ticking = false;
    function updateParallax() {
        const scrolled = window.pageYOffset;
        const header = document.querySelector('.payroll-gradient-bg');
        if (header) {
            header.style.transform = `translateY(${scrolled * 0.3}px)`;
        }
        ticking = false;
    }
    
    window.addEventListener('scroll', () => {
        if (!ticking) {
            requestAnimationFrame(updateParallax);
            ticking = true;
        }
    });
    
    // Efeito ripple nos botões
    function createRipple(event) {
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
    
    document.querySelectorAll('.btn-payroll-primary, .btn-payroll-secondary').forEach(button => {
        button.addEventListener('click', createRipple);
    });
    
    // Hover effects para cards de estatísticas
    document.querySelectorAll('.payroll-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-12px) scale(1.02)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
    
    // Animação de loading para transições
    function showPayrollLoader() {
        const loader = document.createElement('div');
        loader.className = 'fixed inset-0 bg-white bg-opacity-95 flex items-center justify-center z-50';
        loader.innerHTML = `
            <div class="text-center">
                <div class="payroll-loading-spinner w-16 h-16 border-4 border-green-200 border-t-green-600 rounded-full mx-auto mb-4"></div>
                <p class="text-gray-700 font-medium">Carregando folha de pagamento...</p>
                <div class="mt-2 flex justify-center space-x-1">
                    <div class="w-2 h-2 bg-green-500 rounded-full animate-bounce"></div>
                    <div class="w-2 h-2 bg-green-500 rounded-full animate-bounce" style="animation-delay: 0.1s;"></div>
                    <div class="w-2 h-2 bg-green-500 rounded-full animate-bounce" style="animation-delay: 0.2s;"></div>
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
    document.querySelectorAll('a[href*="folha"]').forEach(link => {
        link.addEventListener('click', showPayrollLoader);
    });
    
    // Tooltip dinâmico
    function createTooltip(element, text) {
        const tooltip = document.createElement('div');
        tooltip.className = 'payroll-tooltip-dynamic';
        tooltip.textContent = text;
        tooltip.style.cssText = `
            position: absolute;
            background: rgba(16, 185, 129, 0.9);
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
    
    // Adicionar tooltips aos valores monetários
    document.querySelectorAll('.money-value').forEach(element => {
        let tooltip;
        
        element.addEventListener('mouseenter', function() {
            const value = this.textContent;
            tooltip = createTooltip(this, `Valor: ${value}`);
        });
        
        element.addEventListener('mouseleave', function() {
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
    const mainTitle = document.querySelector('.payroll-main-title');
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
    
    // Atualização dinâmica de dados (simulação)
    function updateStats() {
        const stats = document.querySelectorAll('.stat-value');
        stats.forEach(stat => {
            // Simular pequenas variações nos valores
            const currentValue = parseFloat(stat.dataset.target || stat.textContent.replace(/[^\d.-]/g, ''));
            const variation = (Math.random() - 0.5) * 0.1; // ±5% de variação
            const newValue = Math.max(0, currentValue + (currentValue * variation));
            
            if (stat.classList.contains('money-value')) {
                stat.textContent = `R$ ${newValue.toLocaleString('pt-BR', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                })}`;
            } else {
                stat.textContent = Math.floor(newValue);
            }
        });
    }
    
    // Atualizar estatísticas a cada 30 segundos (opcional)
    // setInterval(updateStats, 30000);
    
    // Adicionar classe de carregamento concluído
    setTimeout(() => {
        document.body.classList.add('payroll-loaded');
    }, 1000);
});

// CSS adicional para animações
const additionalStyles = `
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
    
    .payroll-loading-spinner {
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
    
    .payroll-card.animate-in {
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
    
    .payroll-loaded .payroll-card {
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = additionalStyles;
document.head.appendChild(styleSheet);