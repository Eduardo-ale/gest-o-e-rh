/**
 * SOLUÇÃO DEFINITIVA PARA ALINHAMENTO DA TABELA
 * Força alinhamento sem depender do DataTables
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Iniciando correção de alinhamento da tabela...');
    
    // Função para forçar alinhamento da tabela
    function forceTableAlignment() {
        const tables = document.querySelectorAll('.table, table');
        
        tables.forEach(table => {
            // Força table-layout fixed
            table.style.tableLayout = 'fixed';
            table.style.width = '100%';
            table.style.borderCollapse = 'collapse';
            table.classList.add('table-force-layout');
            
            // Define larguras específicas para cada coluna (em percentual)
            const columnWidths = ['25%', '20%', '10%', '12%', '13%', '15%', '5%'];
            const columnAlignments = ['left', 'left', 'center', 'center', 'center', 'center', 'center'];
            
            // Aplica larguras no cabeçalho
            const headerCells = table.querySelectorAll('thead th');
            headerCells.forEach((th, index) => {
                if (columnWidths[index]) {
                    th.style.width = columnWidths[index];
                    th.style.minWidth = columnWidths[index];
                    th.style.maxWidth = columnWidths[index];
                    th.style.boxSizing = 'border-box';
                    th.style.padding = '8px 12px';
                    th.style.textAlign = columnAlignments[index];
                    th.style.overflow = 'hidden';
                    th.style.textOverflow = 'ellipsis';
                    th.style.whiteSpace = 'nowrap';
                }
            });
            
            // Aplica larguras no corpo da tabela
            const bodyRows = table.querySelectorAll('tbody tr');
            bodyRows.forEach(row => {
                const cells = row.querySelectorAll('td');
                cells.forEach((td, index) => {
                    if (columnWidths[index]) {
                        td.style.width = columnWidths[index];
                        td.style.minWidth = columnWidths[index];
                        td.style.maxWidth = columnWidths[index];
                        td.style.boxSizing = 'border-box';
                        td.style.padding = '8px 12px';
                        td.style.textAlign = columnAlignments[index];
                        td.style.verticalAlign = 'middle';
                        td.style.overflow = 'hidden';
                        td.style.position = 'relative';
                        
                        // Controla elementos específicos dentro das células
                        controlCellContent(td, index);
                    }
                });
            });
            
            console.log('Alinhamento aplicado à tabela:', table);
        });
    }
    
    // Função para controlar conteúdo específico das células
    function controlCellContent(cell, columnIndex) {
        // Coluna Funcionário (0)
        if (columnIndex === 0) {
            const employeeSimple = cell.querySelector('.employee-simple');
            if (employeeSimple) {
                employeeSimple.style.display = 'flex';
                employeeSimple.style.alignItems = 'center';
                employeeSimple.style.gap = '8px';
                employeeSimple.style.width = '100%';
                employeeSimple.style.maxWidth = '100%';
            }
            
            const employeeName = cell.querySelector('.employee-name-simple');
            if (employeeName) {
                employeeName.style.fontSize = '13px';
                employeeName.style.fontWeight = '600';
                employeeName.style.overflow = 'hidden';
                employeeName.style.textOverflow = 'ellipsis';
                employeeName.style.whiteSpace = 'nowrap';
                employeeName.style.margin = '0';
            }
            
            const employeeCode = cell.querySelector('.employee-code-simple');
            if (employeeCode) {
                employeeCode.style.fontSize = '11px';
                employeeCode.style.color = '#666';
                employeeCode.style.overflow = 'hidden';
                employeeCode.style.textOverflow = 'ellipsis';
                employeeCode.style.whiteSpace = 'nowrap';
                employeeCode.style.margin = '0';
            }
        }
        
        // Coluna Período (1)
        if (columnIndex === 1) {
            const periodDates = cell.querySelector('.period-dates');
            if (periodDates) {
                periodDates.style.fontSize = '12px';
                periodDates.style.overflow = 'hidden';
                periodDates.style.textOverflow = 'ellipsis';
                periodDates.style.whiteSpace = 'nowrap';
                periodDates.style.margin = '0';
            }
        }
        
        // Coluna Dias (2)
        if (columnIndex === 2) {
            const daysNumber = cell.querySelector('.days-number');
            if (daysNumber) {
                daysNumber.style.display = 'block';
                daysNumber.style.fontSize = '16px';
                daysNumber.style.fontWeight = '700';
                daysNumber.style.lineHeight = '1';
                daysNumber.style.margin = '0';
            }
            
            const daysLabel = cell.querySelector('.days-label');
            if (daysLabel) {
                daysLabel.style.display = 'block';
                daysLabel.style.fontSize = '10px';
                daysLabel.style.color = '#666';
                daysLabel.style.margin = '0';
            }
        }
        
        // Coluna Status (4)
        if (columnIndex === 4) {
            const statusBadge = cell.querySelector('.status-badge-simple');
            if (statusBadge) {
                statusBadge.style.display = 'inline-block';
                statusBadge.style.padding = '4px 8px';
                statusBadge.style.borderRadius = '12px';
                statusBadge.style.fontSize = '10px';
                statusBadge.style.fontWeight = '600';
                statusBadge.style.textTransform = 'uppercase';
                statusBadge.style.whiteSpace = 'nowrap';
                statusBadge.style.maxWidth = '100%';
                statusBadge.style.overflow = 'hidden';
                statusBadge.style.textOverflow = 'ellipsis';
            }
        }
        
        // Coluna Ações (6)
        if (columnIndex === 6) {
            const actionsSimple = cell.querySelector('.actions-simple');
            if (actionsSimple) {
                actionsSimple.style.display = 'flex';
                actionsSimple.style.justifyContent = 'center';
                actionsSimple.style.alignItems = 'center';
                actionsSimple.style.gap = '2px';
                actionsSimple.style.width = '100%';
            }
            
            const buttons = cell.querySelectorAll('.btn-action');
            buttons.forEach(btn => {
                btn.style.width = '24px';
                btn.style.height = '24px';
                btn.style.padding = '0';
                btn.style.border = 'none';
                btn.style.borderRadius = '4px';
                btn.style.display = 'flex';
                btn.style.alignItems = 'center';
                btn.style.justifyContent = 'center';
                btn.style.fontSize = '10px';
                btn.style.cursor = 'pointer';
                btn.style.flexShrink = '0';
            });
        }
    }
    
    // Função para desabilitar DataTables se estiver causando problemas
    function disableDataTables() {
        // Remove qualquer inicialização do DataTables
        if (typeof $ !== 'undefined' && $.fn.DataTable) {
            $('.table').each(function() {
                if ($.fn.DataTable.isDataTable(this)) {
                    $(this).DataTable().destroy();
                    console.log('DataTables removido da tabela');
                }
            });
        }
    }
    
    // Função para aplicar correções específicas
    function applyTableFixes() {
        // Força container responsivo
        const tableContainer = document.querySelector('.table-responsive');
        if (tableContainer) {
            tableContainer.style.overflowX = 'auto';
            tableContainer.style.overflowY = 'visible';
        }
        
        // Força largura do container da tabela
        const requestsTable = document.querySelector('.requests-table');
        if (requestsTable) {
            requestsTable.style.minWidth = '920px';
        }
    }
    
    // Executa as correções
    function executeTableFix() {
        console.log('Executando correção da tabela...');
        
        // Desabilita DataTables primeiro
        disableDataTables();
        
        // Aguarda um pouco e aplica as correções
        setTimeout(() => {
            forceTableAlignment();
            applyTableFixes();
            
            // Aplica novamente após um tempo para garantir
            setTimeout(forceTableAlignment, 500);
            setTimeout(forceTableAlignment, 1000);
        }, 100);
    }
    
    // Executa imediatamente
    executeTableFix();
    
    // Executa novamente quando a janela for redimensionada
    window.addEventListener('resize', function() {
        clearTimeout(window.resizeTimer);
        window.resizeTimer = setTimeout(forceTableAlignment, 250);
    });
    
    // Observer para detectar mudanças na tabela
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
                        node.querySelector && node.querySelector('table, tr, td, th')
                    )
                );
                
                if (hasTableChanges) {
                    shouldReapply = true;
                }
            }
        });
        
        if (shouldReapply) {
            console.log('Mudanças detectadas na tabela, reaplicando correções...');
            setTimeout(forceTableAlignment, 100);
        }
    });
    
    // Observa mudanças no container da tabela
    const tableContainer = document.querySelector('.requests-table, .table-responsive');
    if (tableContainer) {
        observer.observe(tableContainer, {
            childList: true,
            subtree: true
        });
    }
    
    // Expõe função globalmente para uso manual
    window.fixTableAlignment = forceTableAlignment;
    
    console.log('Sistema de correção de tabela inicializado');
});

// Função para executar correção manual
function fixTable() {
    if (window.fixTableAlignment) {
        window.fixTableAlignment();
        console.log('Correção manual executada');
    }
}

// Executa correção adicional após carregamento completo
window.addEventListener('load', function() {
    setTimeout(() => {
        if (window.fixTableAlignment) {
            window.fixTableAlignment();
            console.log('Correção pós-carregamento executada');
        }
    }, 1000);
});