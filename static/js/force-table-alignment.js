/**
 * FORÇA ALINHAMENTO DA TABELA DE FÉRIAS - VERSÃO AGRESSIVA
 * Script que força o alinhamento correto independente do CSS
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('🔧 FORÇANDO ALINHAMENTO AGRESSIVO DA TABELA...');
    
    function forceTableAlignment() {
        const table = document.querySelector('.vacation-table');
        if (!table) {
            console.log('❌ Tabela não encontrada');
            return false;
        }
        
        console.log('✅ Tabela encontrada, aplicando correções AGRESSIVAS...');
        
        // Adiciona colgroup se não existir
        let colgroup = table.querySelector('colgroup');
        if (!colgroup) {
            colgroup = document.createElement('colgroup');
            table.insertBefore(colgroup, table.firstChild);
            
            const columnWidths = [280, 200, 80, 100, 120, 140, 100];
            columnWidths.forEach(width => {
                const col = document.createElement('col');
                col.style.width = width + 'px';
                colgroup.appendChild(col);
            });
        }
        
        // Força estilos na tabela com setAttribute
        table.setAttribute('style', `
            width: 100% !important;
            max-width: 100% !important;
            table-layout: fixed !important;
            border-collapse: collapse !important;
            min-width: 1020px !important;
            margin: 0 !important;
        `);
        
        table.setAttribute('data-aligned', 'true');
        
        // Larguras das colunas em pixels
        const columnWidths = [280, 200, 80, 100, 120, 140, 100];
        const columnAligns = ['left', 'left', 'center', 'center', 'center', 'center', 'center'];
        
        // Aplica larguras no cabeçalho com setAttribute
        const headerCells = table.querySelectorAll('thead th');
        headerCells.forEach((th, index) => {
            if (columnWidths[index]) {
                th.setAttribute('style', `
                    width: ${columnWidths[index]}px !important;
                    min-width: ${columnWidths[index]}px !important;
                    max-width: ${columnWidths[index]}px !important;
                    text-align: ${columnAligns[index]} !important;
                    box-sizing: border-box !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                    white-space: nowrap !important;
                    padding: 12px 8px !important;
                    vertical-align: middle !important;
                `);
                
                // Força propriedades individuais
                th.style.setProperty('width', columnWidths[index] + 'px', 'important');
                th.style.setProperty('min-width', columnWidths[index] + 'px', 'important');
                th.style.setProperty('max-width', columnWidths[index] + 'px', 'important');
                th.style.setProperty('text-align', columnAligns[index], 'important');
            }
        });
        
        // Aplica larguras no corpo com setAttribute
        const bodyRows = table.querySelectorAll('tbody tr');
        bodyRows.forEach(row => {
            const cells = row.querySelectorAll('td');
            cells.forEach((td, index) => {
                if (columnWidths[index]) {
                    td.setAttribute('style', `
                        width: ${columnWidths[index]}px !important;
                        min-width: ${columnWidths[index]}px !important;
                        max-width: ${columnWidths[index]}px !important;
                        text-align: ${columnAligns[index]} !important;
                        box-sizing: border-box !important;
                        overflow: hidden !important;
                        vertical-align: middle !important;
                        padding: 12px 8px !important;
                        position: relative !important;
                    `);
                    
                    // Força propriedades individuais
                    td.style.setProperty('width', columnWidths[index] + 'px', 'important');
                    td.style.setProperty('min-width', columnWidths[index] + 'px', 'important');
                    td.style.setProperty('max-width', columnWidths[index] + 'px', 'important');
                    td.style.setProperty('text-align', columnAligns[index], 'important');
                    
                    // Ajusta componentes específicos
                    adjustCellContent(td, index);
                }
            });
        });
        
        // Força container responsivo
        const container = table.closest('.table-container');
        if (container) {
            container.style.cssText = `
                overflow-x: auto !important;
                -webkit-overflow-scrolling: touch !important;
                width: 100% !important;
            `;
        }
        
        console.log('✅ Alinhamento AGRESSIVO aplicado com sucesso!');
        return true;
    }
    
    function adjustCellContent(cell, columnIndex) {
        // Coluna Funcionário (0)
        if (columnIndex === 0) {
            const employeeInfo = cell.querySelector('.employee-info');
            if (employeeInfo) {
                employeeInfo.style.cssText = `
                    display: flex !important;
                    align-items: center !important;
                    gap: 0.75rem !important;
                    width: 100% !important;
                `;
            }
            
            const avatar = cell.querySelector('.employee-avatar');
            if (avatar) {
                avatar.style.cssText = `
                    width: 36px !important;
                    height: 36px !important;
                    flex-shrink: 0 !important;
                    border-radius: 50% !important;
                    display: flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 0.875rem !important;
                    font-weight: 700 !important;
                `;
            }
            
            const details = cell.querySelector('.employee-details');
            if (details) {
                details.style.cssText = `
                    flex: 1 !important;
                    min-width: 0 !important;
                    overflow: hidden !important;
                `;
                
                const name = details.querySelector('h4');
                if (name) {
                    name.style.cssText = `
                        margin: 0 !important;
                        font-size: 0.8125rem !important;
                        font-weight: 600 !important;
                        overflow: hidden !important;
                        text-overflow: ellipsis !important;
                        white-space: nowrap !important;
                    `;
                }
                
                const code = details.querySelector('p');
                if (code) {
                    code.style.cssText = `
                        margin: 0.125rem 0 0 0 !important;
                        font-size: 0.6875rem !important;
                        overflow: hidden !important;
                        text-overflow: ellipsis !important;
                        white-space: nowrap !important;
                    `;
                }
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
                    font-size: 1.25rem !important;
                    font-weight: 800 !important;
                    line-height: 1 !important;
                    margin-bottom: 0.125rem !important;
                `;
            }
            
            const daysLabel = cell.querySelector('.days-label');
            if (daysLabel) {
                daysLabel.style.cssText = `
                    font-size: 0.6875rem !important;
                    text-transform: uppercase !important;
                    letter-spacing: 0.5px !important;
                    font-weight: 600 !important;
                `;
            }
        }
        
        // Coluna Status (4)
        if (columnIndex === 4) {
            const statusBadge = cell.querySelector('.status-badge');
            if (statusBadge) {
                statusBadge.style.cssText = `
                    padding: 0.375rem 0.75rem !important;
                    border-radius: 16px !important;
                    font-size: 0.6875rem !important;
                    font-weight: 700 !important;
                    text-transform: uppercase !important;
                    letter-spacing: 0.5px !important;
                    display: inline-block !important;
                    white-space: nowrap !important;
                    max-width: 100% !important;
                    overflow: hidden !important;
                    text-overflow: ellipsis !important;
                `;
            }
        }
        
        // Coluna Ações (6)
        if (columnIndex === 6) {
            const actionButtons = cell.querySelector('.action-buttons');
            if (actionButtons) {
                actionButtons.style.cssText = `
                    display: flex !important;
                    gap: 0.25rem !important;
                    justify-content: center !important;
                    align-items: center !important;
                    width: 100% !important;
                `;
            }
            
            const buttons = cell.querySelectorAll('.btn-action');
            buttons.forEach(btn => {
                btn.style.cssText = `
                    width: 28px !important;
                    height: 28px !important;
                    border: none !important;
                    border-radius: 8px !important;
                    display: flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                    font-size: 0.75rem !important;
                    cursor: pointer !important;
                    flex-shrink: 0 !important;
                `;
            });
        }
    }
    
    // Aplica correção imediatamente
    forceTableAlignment();
    
    // Reaplica após um tempo para garantir
    setTimeout(forceTableAlignment, 500);
    setTimeout(forceTableAlignment, 1000);
    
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
            console.log('🔄 Mudanças detectadas, reaplicando alinhamento...');
            setTimeout(forceTableAlignment, 100);
        }
    });
    
    // Observa mudanças na tabela
    const tableContainer = document.querySelector('.table-container');
    if (tableContainer) {
        observer.observe(tableContainer, {
            childList: true,
            subtree: true
        });
    }
    
    // Expõe função globalmente
    window.forceTableAlignment = forceTableAlignment;
    
    console.log('🎯 Sistema de alinhamento forçado inicializado!');
});

// Função para correção manual
function fixTableNow() {
    if (window.forceTableAlignment) {
        window.forceTableAlignment();
        console.log('✅ Correção manual aplicada!');
    }
}