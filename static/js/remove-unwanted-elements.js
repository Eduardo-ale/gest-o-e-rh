/**
 * JavaScript para remover elementos indesejados da página
 */

document.addEventListener('DOMContentLoaded', function() {
    // Função para remover elementos indesejados
    function removeUnwantedElements() {
        // Procurar por todos os elementos que contenham o texto específico
        const allElements = document.querySelectorAll('*');
        
        allElements.forEach(element => {
            // Verificar se o elemento contém o texto indesejado
            if (element.textContent && element.textContent.includes('Detalhes do Período Aquisitivo')) {
                // Verificar se NÃO é um modal
                const isModal = element.closest('.modal') !== null;
                const isModalContent = element.classList.contains('modal') || 
                                     element.classList.contains('modal-dialog') ||
                                     element.classList.contains('modal-content') ||
                                     element.classList.contains('modal-header') ||
                                     element.classList.contains('modal-body') ||
                                     element.classList.contains('modal-footer');
                
                // Se não é um modal e contém o texto, remover ou ocultar
                if (!isModal && !isModalContent) {
                    console.log('Removendo elemento indesejado:', element);
                    
                    // Adicionar classe para ocultar
                    element.classList.add('unwanted-block');
                    
                    // Ou remover completamente
                    // element.remove();
                    
                    // Ou ocultar com CSS inline
                    element.style.display = 'none';
                    element.style.visibility = 'hidden';
                    element.style.opacity = '0';
                    element.style.height = '0';
                    element.style.overflow = 'hidden';
                }
            }
        });
    }
    
    // Executar imediatamente
    removeUnwantedElements();
    
    // Executar novamente após um pequeno delay para elementos carregados dinamicamente
    setTimeout(removeUnwantedElements, 100);
    setTimeout(removeUnwantedElements, 500);
    setTimeout(removeUnwantedElements, 1000);
    
    // Observar mudanças no DOM
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.type === 'childList') {
                removeUnwantedElements();
            }
        });
    });
    
    // Iniciar observação
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    // Garantir que modais estejam ocultos por padrão
    function hideModals() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            if (!modal.classList.contains('show')) {
                modal.style.display = 'none';
            }
        });
    }
    
    hideModals();
    
    // Executar periodicamente para garantir
    setInterval(removeUnwantedElements, 2000);
});

// Função global para limpar elementos indesejados
window.cleanUnwantedElements = function() {
    const unwantedElements = document.querySelectorAll('*');
    
    unwantedElements.forEach(element => {
        if (element.textContent && 
            element.textContent.includes('Detalhes do Período Aquisitivo') &&
            !element.closest('.modal')) {
            
            element.style.display = 'none !important';
            element.remove();
        }
    });
};