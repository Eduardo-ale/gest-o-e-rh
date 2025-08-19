/**
 * Dashboard JavaScript Simplificado - Sem Erros
 */

// Aguardar carregamento completo da página
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard: Inicializando...');
    
    // Função para dropdown do usuário
    function initUserDropdown() {
        const userMenuButton = document.getElementById('userMenuButton');
        const userDropdown = document.getElementById('userDropdown');
        
        if (!userMenuButton || !userDropdown) {
            console.log('Dashboard: Elementos de menu não encontrados');
            return;
        }
        
        // Toggle do dropdown
        userMenuButton.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            
            const isVisible = userDropdown.style.display === 'block';
            userDropdown.style.display = isVisible ? 'none' : 'block';
            
            console.log('Dashboard: Menu toggled', !isVisible ? 'aberto' : 'fechado');
        });
        
        // Fechar dropdown ao clicar fora
        document.addEventListener('click', function(event) {
            if (!userMenuButton.contains(event.target) && !userDropdown.contains(event.target)) {
                userDropdown.style.display = 'none';
            }
        });
        
        // Fechar dropdown com ESC
        document.addEventListener('keydown', function(event) {
            if (event.key === 'Escape' && userDropdown.style.display === 'block') {
                userDropdown.style.display = 'none';
            }
        });
        
        console.log('Dashboard: Menu do usuário inicializado');
    }
    
    // Função para animação de contadores
    function initCounters() {
        const counters = document.querySelectorAll('.stat-number');
        
        counters.forEach(counter => {
            const target = parseInt(counter.dataset.target) || parseInt(counter.textContent) || 0;
            
            if (counter.textContent === 'OK' || target === 0) return;
            
            let current = 0;
            const increment = target / 50; // 50 steps
            const timer = setInterval(() => {
                current += increment;
                if (current >= target) {
                    counter.textContent = target;
                    clearInterval(timer);
                } else {
                    counter.textContent = Math.floor(current);
                }
            }, 40);
        });
        
        console.log('Dashboard: Contadores inicializados');
    }
    
    // Função para efeitos de hover
    function initHoverEffects() {
        // Cards de estatísticas
        const statCards = document.querySelectorAll('.stat-card');
        statCards.forEach(card => {
            card.addEventListener('mouseenter', function() {
                this.style.transform = 'translateY(-5px)';
                this.style.transition = 'transform 0.3s ease';
            });
            
            card.addEventListener('mouseleave', function() {
                this.style.transform = 'translateY(0)';
            });
        });
        
        // Items de acesso rápido
        const quickItems = document.querySelectorAll('.quick-item');
        quickItems.forEach(item => {
            item.addEventListener('mouseenter', function() {
                this.style.transform = 'translateY(-3px)';
                this.style.transition = 'transform 0.3s ease';
            });
            
            item.addEventListener('mouseleave', function() {
                this.style.transform = 'translateY(0)';
            });
        });
        
        console.log('Dashboard: Efeitos de hover inicializados');
    }
    
    // Inicializar todas as funcionalidades
    try {
        initUserDropdown();
        initCounters();
        initHoverEffects();
        console.log('Dashboard: Inicialização completa');
    } catch (error) {
        console.log('Dashboard: Erro durante inicialização, continuando em modo básico');
    }
});

// Função global para atualizar estatísticas (se necessário)
window.updateStats = function() {
    console.log('Dashboard: Atualizando estatísticas...');
    // Implementar atualização se necessário
};