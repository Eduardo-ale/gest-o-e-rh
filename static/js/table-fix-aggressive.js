/**
 * CORREÇÃO AGRESSIVA PARA ALINHAMENTO DA TABELA
 * Aplica estilos inline diretamente nos elementos
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Iniciando correção agressiva da tabela...');
    
    function applyAggressiveTableFix() {
        const table = document.querySelector('.table');
        if (!table) {
            console.log('Tabela não encontrada');
            return;
        }
        
        console.log('Aplicando correção agressiva...');
        
        // Força estilos na tabela principal
        table.style.cssText = `
            table-layout: fixed !important;
            width: 100% !important;
            border-collapse: collapse !important;
            margin: 0 !important;
        `;
        
        // Define larguras e estilos para cabeçalho
        const headerCells = table.querySelectorAll('thead th');
        const columnWidths = ['25%', '20%', '10%', '12%', '13%', '15%', '5%'];
        const columnAligns = ['left', 'left', 'center', 'center', 'center', 'center', 'center'];
        
        headerCells.forEach((th, index) => {
            if (columnWidths[index]) {
                th.style.cssText = `
                    width: ${columnWidths[index]} !important;
                    min-width: ${columnWidths[index]} !important;
                    max-width: ${columnWidths[index]} !important;
                    text-align: ${columnAligns[index]} !important;
                    padding: 8px 12px !important;
                    box-sizing: border-box !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                    background: #f8fafc !important;
                    font-weight: 600 !important;
                    font-size: 12px !important;
                    text-transform: uppercase !important;
                    color: #374151 !important;
                    border-bottom: 1px solid #e5e7eb !important;
                `;
            }
        });
        
        // Define larguras e estilos para células do corpo
        const bodyRows = table.querySelectorAll('tbody tr');
        bodyRows.forEach(row => {
            const cells = row.querySelectorAll('td');
            cells.forEach((td, index) => {
                if (columnWidths[index]) {
                    td.style.cssText = `
                        width: ${columnWidths[index]} !important;
                        min-width: ${columnWidths[index]} !important;
                        max-width: ${columnWidths[index]} !important;
                        text-align: ${columnAligns[index]} !important;
                        padding: 8px 12px !important;
                        box-sizing: border-box !important;
                        overflow: hidden !important;
                        vertical-align: middle !important;
                        border-bottom: 1px solid #e5e7eb !important;
                        position: relative !important;
                    `;
                    
                    // Aplica estilos específicos por coluna
                    applyColumnSpecificStyles(td, index);
                }
            });
        });
        
        console.log('Correção agressiva aplicada com sucesso!');
    }
    
    function applyColumnSpecificStyles(cell, columnIndex) {
        // Coluna Funcionário (0)
        if (columnIndex === 0) {
            const employeeSimple = cell.querySelector('.employee-simple');
            if (employeeSimple) {
                employeeSimple.style.cssText = `
                    display: flex !important;
                    align-items: center !important;
                    gap: 8px !important;
                    width: 100% !important;
                    max-width: 100% !important;
                `;
            }
            
            const avatar = cell.querySelector('.employee-avatar-simple');
            if (avatar) {
                avatar.style.cssText = `
                    width: 32px !important;
                    height: 32px !important;
                    flex-shrink: 0 !important;
                    border-radius: 50% !important;
                    display: flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 12px !important;
                    background: #3b82f6 !important;
                    color: white !important;
                `;
            }
            
            const info = cell.querySelector('.employee-info-simple');
            if (info) {
                info.style.cssText = `
                    flex: 1 !important;
                    min-width: 0 !important;
                    overflow: hidden !important;
                `;
            }
            
            const name = cell.querySelector('.employee-name-simple');
            if (name) {
                name.style.cssText = `
                    font-size: 13px !important;
                    font-weight: 600 !important;
                    line-height: 1.2 !important;
                    margin: 0 !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                    color: #111827 !important;
                `;
            }
            
            const code = cell.querySelector('.employee-code-simple');
            if (code) {
                code.style.cssText = `
                    font-size: 11px !important;
                    color: #6b7280 !important;
                    margin: 0 !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                `;
            }
        }
        
        // Coluna Período (1)
        if (columnIndex === 1) {
            const periodInfo = cell.querySelector('.period-info');
            if (periodInfo) {
                periodInfo.style.cssText = `
                    width: 100% !important;
                    text-align: left !important;
                `;
            }
            
            const periodDates = cell.querySelector('.period-dates');
            if (periodDates) {
                periodDates.style.cssText = `
                    font-size: 12px !important;
                    line-height: 1.3 !important;
                    margin: 0 !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                    color: #111827 !important;
                `;
            }
        }
        
        // Coluna Dias (2)
        if (columnIndex === 2) {
            const daysInfo = cell.querySelector('.days-info');
            if (daysInfo) {
                daysInfo.style.cssText = `
                    text-align: center !important;
                    width: 100% !important;
                `;
            }
            
            const daysNumber = cell.querySelector('.days-number');
            if (daysNumber) {
                daysNumber.style.cssText = `
                    display: block !important;
                    font-size: 16px !important;
                    font-weight: 700 !important;
                    line-height: 1 !important;
                    margin: 0 !important;
                    color: #3b82f6 !important;
                `;
            }
            
            const daysLabel = cell.querySelector('.days-label');
            if (daysLabel) {
                daysLabel.style.cssText = `
                    display: block !important;
                    font-size: 10px !important;
                    color: #6b7280 !important;
                    margin: 0 !important;
                `;
            }
        }
        
        // Coluna Tipo (3)
        if (columnIndex === 3) {
            const typeInfo = cell.querySelector('.type-info');
            if (typeInfo) {
                typeInfo.style.cssText = `
                    font-size: 12px !important;
                    text-align: center !important;
                    width: 100% !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                    color: #111827 !important;
                `;
            }
        }
        
        // Coluna Status (4)
        if (columnIndex === 4) {
            const statusBadge = cell.querySelector('.status-badge-simple');
            if (statusBadge) {
                statusBadge.style.cssText = `
                    display: inline-block !important;
                    padding: 4px 8px !important;
                    border-radius: 12px !important;
                    font-size: 10px !important;
                    font-weight: 600 !important;
                    text-transform: uppercase !important;
                    white-space: nowrap !important;
                    max-width: 100% !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                `;
                
                // Cores específicas por status
                if (statusBadge.classList.contains('status-aprovada')) {
                    statusBadge.style.background = '#dcfce7';
                    statusBadge.style.color = '#166534';
                } else if (statusBadge.classList.contains('status-pendente')) {
                    statusBadge.style.background = '#fef3c7';
                    statusBadge.style.color = '#92400e';
                } else if (statusBadge.classList.contains('status-rejeitada')) {
                    statusBadge.style.background = '#fee2e2';
                    statusBadge.style.color = '#991b1b';
                }
            }
        }
        
        // Coluna Solicitado em (5)
        if (columnIndex === 5) {
            const requestDate = cell.querySelector('.request-date');
            if (requestDate) {
                requestDate.style.cssText = `
                    text-align: center !important;
                    width: 100% !important;
                `;
            }
            
            const dateMain = cell.querySelector('.date-main');
            if (dateMain) {
                dateMain.style.cssText = `
                    font-size: 12px !important;
                    font-weight: 500 !important;
                    line-height: 1.2 !important;
                    margin: 0 !important;
                    color: #111827 !important;
                `;
            }
            
            const dateTime = cell.querySelector('.date-time');
            if (dateTime) {
                dateTime.style.cssText = `
                    font-size: 10px !important;
                    color: #6b7280 !important;
                    margin: 0 !important;
                `;
            }
        }
        
        // Coluna Ações (6)
        if (columnIndex === 6) {
            const actionsSimple = cell.querySelector('.actions-simple');
            if (actionsSimple) {
                actionsSimple.style.cssText = `
                    display: flex !important;
                    justify-content: center !important;
                    align-items: center !important;
                    gap: 2px !important;
                    width: 100% !important;
                `;
            }
            
            const buttons = cell.querySelectorAll('.btn-action');
            buttons.forEach((btn, btnIndex) => {
                btn.style.cssText = `
                    width: 24px !important;
                    height: 24px !important;
                    padding: 0 !important;
                    border: none !important;
                    border-radius: 4px !important;
                    display: flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 10px !important;
                    cursor: pointer !important;
                    flex-shrink: 0 !important;
                    color: white !important;
                `;
                
                // Cores específicas por tipo de botão
                if (btn.classList.contains('btn-view')) {
                    btn.style.background = '#3b82f6';
                } else if (btn.classList.contains('btn-approve')) {
                    btn.style.background = '#10b981';
                } else if (btn.classList.contains('btn-reject')) {
                    btn.style.background = '#ef4444';
                }
            });
        }
    }
    
    // Aplica a correção imediatamente
    applyAggressiveTableFix();
    
    // Aplica novamente após um tempo para garantir
    setTimeout(applyAggressiveTableFix, 500);
    setTimeout(applyAggressiveTableFix, 1000);
    setTimeout(applyAggressiveTableFix, 2000);
    
    // Observer para reaplicar quando necessário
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
            console.log('Mudanças detectadas, reaplicando correção agressiva...');
            setTimeout(applyAggressiveTableFix, 100);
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
    
    // Expõe função globalmente
    window.applyAggressiveTableFix = applyAggressiveTableFix;
    
    console.log('Correção agressiva da tabela inicializada');
});

// Função para correção manual
function fixTableAggressively() {
    if (window.applyAggressiveTableFix) {
        window.applyAggressiveTableFix();
        console.log('Correção agressiva aplicada manualmente');
        alert('Correção agressiva aplicada!');
    }
}