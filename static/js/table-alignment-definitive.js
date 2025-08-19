/**
 * SOLUÇÃO DEFINITIVA PARA ALINHAMENTO DA TABELA DE FÉRIAS
 * Este script força o alinhamento correto da tabela independente de outros fatores
 */

(function() {
    'use strict';
    
    console.log('🔧 Iniciando correção definitiva da tabela...');
    
    // Configuração das colunas
    const COLUMN_CONFIG = [
        { width: '25%', align: 'left', name: 'Funcionário' },
        { width: '20%', align: 'left', name: 'Período' },
        { width: '10%', align: 'center', name: 'Dias' },
        { width: '12%', align: 'center', name: 'Tipo' },
        { width: '13%', align: 'center', name: 'Status' },
        { width: '15%', align: 'center', name: 'Solicitado em' },
        { width: '5%', align: 'center', name: 'Ações' }
    ];
    
    // Função principal de correção
    function applyDefinitiveTableFix() {
        console.log('🔧 Aplicando correção definitiva...');
        
        const table = document.querySelector('.table');
        if (!table) {
            console.warn('⚠️ Tabela não encontrada');
            return false;
        }
        
        // Remove qualquer interferência do Tailwind ou outros frameworks
        removeFrameworkInterference(table);
        
        // Aplica estilos base na tabela
        applyBaseTableStyles(table);
        
        // Configura cabeçalho
        configureTableHeader(table);
        
        // Configura corpo da tabela
        configureTableBody(table);
        
        // Força recálculo do layout
        forceLayoutRecalculation(table);
        
        console.log('✅ Correção definitiva aplicada com sucesso!');
        return true;
    }
    
    // Remove interferências de frameworks CSS
    function removeFrameworkInterference(table) {
        // Remove classes do Tailwind que podem interferir
        const tailwindClasses = [
            'w-full', 'w-auto', 'table-auto', 'table-fixed',
            'border-collapse', 'border-separate'
        ];
        
        tailwindClasses.forEach(className => {
            table.classList.remove(className);
            const elements = table.querySelectorAll(`.${className}`);
            elements.forEach(el => el.classList.remove(className));
        });
        
        // Remove estilos inline que podem interferir
        const allElements = table.querySelectorAll('*');
        allElements.forEach(el => {
            if (el.style.width && !el.hasAttribute('data-keep-width')) {
                el.style.removeProperty('width');
            }
            if (el.style.minWidth && !el.hasAttribute('data-keep-width')) {
                el.style.removeProperty('min-width');
            }
            if (el.style.maxWidth && !el.hasAttribute('data-keep-width')) {
                el.style.removeProperty('max-width');
            }
        });
    }
    
    // Aplica estilos base na tabela
    function applyBaseTableStyles(table) {
        const styles = {
            'table-layout': 'fixed',
            'width': '100%',
            'border-collapse': 'collapse',
            'border-spacing': '0',
            'margin': '0',
            'background': 'transparent'
        };
        
        Object.assign(table.style, styles);
        table.setAttribute('data-table-fixed', 'true');
    }
    
    // Configura cabeçalho da tabela
    function configureTableHeader(table) {
        const headerCells = table.querySelectorAll('thead th');
        
        headerCells.forEach((th, index) => {
            if (COLUMN_CONFIG[index]) {
                const config = COLUMN_CONFIG[index];
                
                const styles = {
                    'width': config.width,
                    'min-width': config.width,
                    'max-width': config.width,
                    'text-align': config.align,
                    'padding': '1rem',
                    'box-sizing': 'border-box',
                    'overflow': 'hidden',
                    'text-overflow': 'ellipsis',
                    'white-space': 'nowrap',
                    'position': 'relative',
                    'background': 'transparent',
                    'border': 'none',
                    'border-bottom': '2px solid #e5e7eb',
                    'font-family': "'Poppins', sans-serif",
                    'font-weight': '600',
                    'font-size': '0.875rem',
                    'text-transform': 'uppercase',
                    'letter-spacing': '0.5px',
                    'color': '#6b7280',
                    'vertical-align': 'middle'
                };
                
                Object.assign(th.style, styles);
                th.setAttribute('data-column', index);
                th.setAttribute('data-keep-width', 'true');
                
                console.log(`📏 Coluna ${index + 1} (${config.name}): ${config.width}`);
            }
        });
    }
    
    // Configura corpo da tabela
    function configureTableBody(table) {
        const bodyRows = table.querySelectorAll('tbody tr');
        
        bodyRows.forEach((row, rowIndex) => {
            const cells = row.querySelectorAll('td');
            
            cells.forEach((td, cellIndex) => {
                if (COLUMN_CONFIG[cellIndex]) {
                    const config = COLUMN_CONFIG[cellIndex];
                    
                    const styles = {
                        'width': config.width,
                        'min-width': config.width,
                        'max-width': config.width,
                        'text-align': config.align,
                        'padding': '1rem',
                        'box-sizing': 'border-box',
                        'vertical-align': 'middle',
                        'overflow': 'hidden',
                        'position': 'relative',
                        'border': 'none',
                        'border-bottom': '1px solid #f3f4f6',
                        'color': '#111827',
                        'font-weight': '500',
                        'font-size': '0.875rem'
                    };
                    
                    Object.assign(td.style, styles);
                    td.setAttribute('data-column', cellIndex);
                    td.setAttribute('data-keep-width', 'true');
                    
                    // Aplica estilos específicos por coluna
                    applyColumnSpecificStyles(td, cellIndex);
                }
            });
        });
    }
    
    // Aplica estilos específicos por coluna
    function applyColumnSpecificStyles(cell, columnIndex) {
        switch (columnIndex) {
            case 0: // Funcionário
                configureEmployeeColumn(cell);
                break;
            case 1: // Período
                configurePeriodColumn(cell);
                break;
            case 2: // Dias
                configureDaysColumn(cell);
                break;
            case 3: // Tipo
                configureTypeColumn(cell);
                break;
            case 4: // Status
                configureStatusColumn(cell);
                break;
            case 5: // Solicitado em
                configureDateColumn(cell);
                break;
            case 6: // Ações
                configureActionsColumn(cell);
                break;
        }
    }
    
    // Configura coluna do funcionário
    function configureEmployeeColumn(cell) {
        const employeeSimple = cell.querySelector('.employee-simple');
        if (employeeSimple) {
            Object.assign(employeeSimple.style, {
                'display': 'flex',
                'align-items': 'center',
                'gap': '0.5rem',
                'width': '100%',
                'max-width': '100%'
            });
        }
        
        const avatar = cell.querySelector('.employee-avatar-simple');
        if (avatar) {
            Object.assign(avatar.style, {
                'width': '32px',
                'height': '32px',
                'flex-shrink': '0',
                'border-radius': '50%',
                'display': 'flex',
                'align-items': 'center',
                'justify-content': 'center',
                'font-size': '0.75rem',
                'background': 'linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%)',
                'color': 'white',
                'font-weight': '600'
            });
        }
        
        const info = cell.querySelector('.employee-info-simple');
        if (info) {
            Object.assign(info.style, {
                'flex': '1',
                'min-width': '0',
                'overflow': 'hidden'
            });
        }
        
        const name = cell.querySelector('.employee-name-simple');
        if (name) {
            Object.assign(name.style, {
                'font-size': '0.875rem',
                'font-weight': '600',
                'line-height': '1.2',
                'margin': '0',
                'overflow': 'hidden',
                'text-overflow': 'ellipsis',
                'white-space': 'nowrap',
                'color': '#111827'
            });
        }
        
        const code = cell.querySelector('.employee-code-simple');
        if (code) {
            Object.assign(code.style, {
                'font-size': '0.75rem',
                'color': '#6b7280',
                'margin': '0',
                'overflow': 'hidden',
                'text-overflow': 'ellipsis',
                'white-space': 'nowrap',
                'font-weight': '500'
            });
        }
    }
    
    // Configura coluna do período
    function configurePeriodColumn(cell) {
        const periodDates = cell.querySelector('.period-dates');
        if (periodDates) {
            Object.assign(periodDates.style, {
                'font-size': '0.875rem',
                'color': '#111827',
                'margin': '0',
                'overflow': 'hidden',
                'text-overflow': 'ellipsis',
                'white-space': 'nowrap'
            });
        }
    }
    
    // Configura coluna dos dias
    function configureDaysColumn(cell) {
        const daysInfo = cell.querySelector('.days-info');
        if (daysInfo) {
            Object.assign(daysInfo.style, {
                'text-align': 'center',
                'width': '100%'
            });
        }
        
        const daysNumber = cell.querySelector('.days-number');
        if (daysNumber) {
            Object.assign(daysNumber.style, {
                'display': 'block',
                'font-size': '1.25rem',
                'font-weight': '700',
                'color': '#2563eb',
                'line-height': '1',
                'margin': '0'
            });
        }
        
        const daysLabel = cell.querySelector('.days-label');
        if (daysLabel) {
            Object.assign(daysLabel.style, {
                'display': 'block',
                'font-size': '0.75rem',
                'color': '#6b7280',
                'text-transform': 'uppercase',
                'letter-spacing': '0.5px',
                'margin': '0'
            });
        }
    }
    
    // Configura coluna do tipo
    function configureTypeColumn(cell) {
        const typeInfo = cell.querySelector('.type-info');
        if (typeInfo) {
            Object.assign(typeInfo.style, {
                'font-weight': '500',
                'text-transform': 'capitalize',
                'text-align': 'center',
                'width': '100%',
                'overflow': 'hidden',
                'text-overflow': 'ellipsis',
                'white-space': 'nowrap'
            });
        }
    }
    
    // Configura coluna do status
    function configureStatusColumn(cell) {
        const statusBadge = cell.querySelector('.status-badge-simple');
        if (statusBadge) {
            Object.assign(statusBadge.style, {
                'display': 'inline-block',
                'padding': '0.375rem 0.75rem',
                'border-radius': '12px',
                'font-size': '0.75rem',
                'font-weight': '600',
                'text-transform': 'uppercase',
                'letter-spacing': '0.5px',
                'white-space': 'nowrap',
                'max-width': '100%',
                'overflow': 'hidden',
                'text-overflow': 'ellipsis'
            });
        }
    }
    
    // Configura coluna da data
    function configureDateColumn(cell) {
        const requestDate = cell.querySelector('.request-date');
        if (requestDate) {
            Object.assign(requestDate.style, {
                'text-align': 'center',
                'width': '100%'
            });
        }
        
        const dateMain = cell.querySelector('.date-main');
        if (dateMain) {
            Object.assign(dateMain.style, {
                'font-weight': '500',
                'font-size': '0.875rem',
                'color': '#111827',
                'line-height': '1.2',
                'margin': '0'
            });
        }
        
        const dateTime = cell.querySelector('.date-time');
        if (dateTime) {
            Object.assign(dateTime.style, {
                'font-size': '0.75rem',
                'color': '#6b7280',
                'margin': '0'
            });
        }
    }
    
    // Configura coluna das ações
    function configureActionsColumn(cell) {
        const actionsSimple = cell.querySelector('.actions-simple');
        if (actionsSimple) {
            Object.assign(actionsSimple.style, {
                'display': 'flex',
                'gap': '0.25rem',
                'justify-content': 'center',
                'align-items': 'center',
                'width': '100%'
            });
        }
        
        const buttons = cell.querySelectorAll('.btn-action');
        buttons.forEach(btn => {
            Object.assign(btn.style, {
                'width': '32px',
                'height': '32px',
                'border': 'none',
                'border-radius': '8px',
                'display': 'flex',
                'align-items': 'center',
                'justify-content': 'center',
                'cursor': 'pointer',
                'transition': 'all 0.2s ease',
                'font-size': '0.75rem',
                'flex-shrink': '0'
            });
        });
    }
    
    // Força recálculo do layout
    function forceLayoutRecalculation(table) {
        // Força repaint
        table.style.display = 'none';
        table.offsetHeight; // Trigger reflow
        table.style.display = '';
        
        // Força recálculo das larguras
        const container = table.closest('.table-responsive, .requests-table');
        if (container) {
            container.style.width = '99.9%';
            setTimeout(() => {
                container.style.width = '100%';
            }, 10);
        }
    }
    
    // Função para aplicar correção com retry
    function applyWithRetry(maxRetries = 5, delay = 100) {
        let retries = 0;
        
        function attempt() {
            const success = applyDefinitiveTableFix();
            
            if (!success && retries < maxRetries) {
                retries++;
                console.log(`🔄 Tentativa ${retries}/${maxRetries} em ${delay}ms...`);
                setTimeout(attempt, delay * retries);
            } else if (success) {
                console.log('✅ Correção aplicada com sucesso!');
            } else {
                console.error('❌ Falha ao aplicar correção após todas as tentativas');
            }
        }
        
        attempt();
    }
    
    // Observer para detectar mudanças na tabela
    function setupTableObserver() {
        const observer = new MutationObserver(function(mutations) {
            let shouldReapply = false;
            
            mutations.forEach(function(mutation) {
                if (mutation.type === 'childList') {
                    const addedNodes = Array.from(mutation.addedNodes);
                    const hasTableChanges = addedNodes.some(node => 
                        node.nodeType === 1 && (
                            node.tagName === 'TR' || 
                            node.tagName === 'TD' || 
                            node.tagName === 'TH' ||
                            (node.querySelector && node.querySelector('table, tr, td, th'))
                        )
                    );
                    
                    if (hasTableChanges) {
                        shouldReapply = true;
                    }
                }
            });
            
            if (shouldReapply) {
                console.log('🔄 Mudanças detectadas na tabela, reaplicando correção...');
                setTimeout(() => applyWithRetry(3, 50), 100);
            }
        });
        
        const tableContainer = document.querySelector('.requests-table, .table-responsive');
        if (tableContainer) {
            observer.observe(tableContainer, {
                childList: true,
                subtree: true
            });
        }
    }
    
    // Função para correção manual
    function manualFix() {
        console.log('🔧 Correção manual solicitada...');
        applyWithRetry(3, 100);
    }
    
    // Inicialização
    function initialize() {
        console.log('🚀 Inicializando sistema de correção definitiva da tabela...');
        
        // Aplica correção imediatamente se a tabela já existir
        if (document.querySelector('.table')) {
            applyWithRetry();
        }
        
        // Configura observer
        setupTableObserver();
        
        // Expõe funções globalmente
        window.applyDefinitiveTableFix = applyDefinitiveTableFix;
        window.manualTableFix = manualFix;
        
        // Aplica correção após carregamento completo
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                setTimeout(() => applyWithRetry(), 500);
            });
        } else {
            setTimeout(() => applyWithRetry(), 500);
        }
        
        // Aplica correção após carregamento da janela
        window.addEventListener('load', () => {
            setTimeout(() => applyWithRetry(), 1000);
        });
        
        // Reaplica correção ao redimensionar
        let resizeTimer;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(() => {
                console.log('🔄 Redimensionamento detectado, reaplicando correção...');
                applyWithRetry(2, 100);
            }, 250);
        });
        
        console.log('✅ Sistema de correção definitiva inicializado!');
    }
    
    // Inicia o sistema
    initialize();
    
})();