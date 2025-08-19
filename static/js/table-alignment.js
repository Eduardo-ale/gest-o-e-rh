/**
 * JavaScript para garantir alinhamento perfeito da tabela
 * Inclui suporte para DataTables e responsividade
 */

document.addEventListener('DOMContentLoaded', function() {
    
    // Função CORRIGIDA para garantir alinhamento das colunas com DataTables
    function ensureTableAlignment() {
        // Para tabelas com DataTables
        if (typeof $ !== 'undefined' && $.fn.DataTable) {
            $('.custom-table').each(function() {
                if ($.fn.DataTable.isDataTable(this)) {
                    const $table = $(this);
                    const $wrapper = $table.closest('.dataTables_wrapper');
                    
                    // Força recálculo das colunas primeiro
                    const api = $table.DataTable();
                    api.columns.adjust();
                    
                    // Aguarda um pouco para o DataTables terminar o ajuste
                    setTimeout(() => {
                        // Pega as células do cabeçalho e corpo
                        const $headerTable = $wrapper.find('.dataTables_scrollHead table');
                        const $bodyTable = $wrapper.find('.dataTables_scrollBody table');
                        
                        if ($headerTable.length && $bodyTable.length) {
                            const headerCells = $headerTable.find('thead th');
                            const bodyCells = $bodyTable.find('tbody tr:first td');
                            
                            // Força larguras específicas baseadas nas definições
                            const columnWidths = ['18%', '22%', '12%', '12%', '14%', '16%', '6%'];
                            
                            headerCells.each(function(index) {
                                const $headerCell = $(this);
                                const $bodyCell = bodyCells.eq(index);
                                const targetWidth = columnWidths[index] || 'auto';
                                
                                // Aplica largura fixa
                                $headerCell.css({
                                    'width': targetWidth,
                                    'min-width': targetWidth,
                                    'max-width': targetWidth
                                });
                                
                                if ($bodyCell.length) {
                                    $bodyCell.css({
                                        'width': targetWidth,
                                        'min-width': targetWidth,
                                        'max-width': targetWidth
                                    });
                                    
                                    // Aplica para todas as células da coluna
                                    $bodyTable.find('tbody td:nth-child(' + (index + 1) + ')').css({
                                        'width': targetWidth,
                                        'min-width': targetWidth,
                                        'max-width': targetWidth
                                    });
                                }
                            });
                            
                            // Força table-layout fixed
                            $headerTable.css('table-layout', 'fixed');
                            $bodyTable.css('table-layout', 'fixed');
                            
                            // Sincroniza larguras das tabelas
                            const totalWidth = $headerTable.outerWidth();
                            $bodyTable.css('width', totalWidth + 'px');
                        }
                    }, 100);
                    
                    return;
                }
            });
        }
        
        // Para tabelas normais (sem DataTables)
        const tables = document.querySelectorAll('.custom-table');
        tables.forEach(table => {
            if (!table.closest('.dataTables_wrapper')) {
                table.style.tableLayout = 'fixed';
                
                const headerCells = table.querySelectorAll('thead th');
                const firstRowCells = table.querySelector('tbody tr:first-child')?.querySelectorAll('td');
                
                if (headerCells && firstRowCells && headerCells.length === firstRowCells.length) {
                    headerCells.forEach((th, index) => {
                        const td = firstRowCells[index];
                        if (td) {
                            const computedWidth = window.getComputedStyle(th).width;
                            td.style.width = computedWidth;
                        }
                    });
                }
            }
        });
    }

    // Configuração CORRIGIDA do DataTables
    function initializeDataTables() {
        if (typeof $ !== 'undefined' && $.fn.DataTable) {
            $('.custom-table').each(function() {
                if (!$.fn.DataTable.isDataTable(this)) {
                    const table = $(this).DataTable({
                        scrollX: true,
                        scrollY: '400px',
                        scrollCollapse: true,
                        fixedHeader: {
                            header: true,
                            headerOffset: 0
                        },
                        responsive: false,
                        columnDefs: [
                            { width: '18%', targets: 0, className: 'text-start' }, // Funcionário
                            { width: '22%', targets: 1, className: 'text-start' }, // Período
                            { width: '12%', targets: 2, className: 'text-center' }, // Dias
                            { width: '12%', targets: 3, className: 'text-center' }, // Tipo
                            { width: '14%', targets: 4, className: 'text-center' }, // Status
                            { width: '16%', targets: 5, className: 'text-center' }, // Solicitado em
                            { width: '6%', targets: 6, orderable: false, className: 'text-center' } // Ações
                        ],
                        language: {
                            url: '//cdn.datatables.net/plug-ins/1.13.7/i18n/pt-BR.json'
                        },
                        
                        // CALLBACK CRÍTICO: Inicialização completa
                        initComplete: function() {
                            const api = this.api();
                            
                            // Múltiplas tentativas de alinhamento para garantir sucesso
                            const alignmentAttempts = [50, 150, 300, 500];
                            alignmentAttempts.forEach(delay => {
                                setTimeout(() => {
                                    api.columns.adjust();
                                    ensureTableAlignment();
                                }, delay);
                            });
                            
                            // Garante alinhamento sempre que mudar o tamanho da tela
                            $(window).off('resize.tableAlignment').on('resize.tableAlignment', function() {
                                clearTimeout(window.resizeTimer);
                                window.resizeTimer = setTimeout(function() {
                                    api.columns.adjust();
                                    ensureTableAlignment();
                                }, 250);
                            });
                            
                            // Observer para mudanças no DOM da tabela
                            const $wrapper = $(this).closest('.dataTables_wrapper');
                            if ($wrapper.length && window.MutationObserver) {
                                const observer = new MutationObserver(function(mutations) {
                                    let shouldRealign = false;
                                    mutations.forEach(function(mutation) {
                                        if (mutation.type === 'childList' || 
                                            (mutation.type === 'attributes' && 
                                             (mutation.attributeName === 'style' || mutation.attributeName === 'class'))) {
                                            shouldRealign = true;
                                        }
                                    });
                                    
                                    if (shouldRealign) {
                                        clearTimeout(window.mutationTimer);
                                        window.mutationTimer = setTimeout(ensureTableAlignment, 100);
                                    }
                                });
                                
                                observer.observe($wrapper[0], {
                                    childList: true,
                                    subtree: true,
                                    attributes: true,
                                    attributeFilter: ['style', 'class']
                                });
                            }
                        },
                        
                        // CALLBACK CRÍTICO: Após cada redesenho
                        drawCallback: function() {
                            // Múltiplas tentativas para garantir alinhamento
                            setTimeout(ensureTableAlignment, 10);
                            setTimeout(ensureTableAlignment, 50);
                            setTimeout(ensureTableAlignment, 150);
                        },
                        
                        // CALLBACK: Após ordenação
                        orderCallback: function() {
                            setTimeout(ensureTableAlignment, 50);
                        },
                        
                        // CALLBACK: Após busca/filtro
                        searchCallback: function() {
                            setTimeout(ensureTableAlignment, 50);
                        }
                    });
                }
            });
        }
    }

    // Função MELHORADA para lidar com redimensionamento
    function handleResize() {
        // O redimensionamento agora é tratado dentro do initComplete do DataTables
        // para evitar conflitos e garantir sincronização
        
        // Para tabelas sem DataTables
        let resizeTimer;
        window.addEventListener('resize', function() {
            clearTimeout(resizeTimer);
            resizeTimer = setTimeout(function() {
                // Só aplica para tabelas que não são DataTables
                const nonDataTables = document.querySelectorAll('.custom-table:not(.dataTable)');
                if (nonDataTables.length > 0) {
                    ensureTableAlignment();
                }
            }, 250);
        });
    }

    // Função para adicionar funcionalidade aos botões de ação
    function initializeActionButtons() {
        document.addEventListener('click', function(e) {
            if (e.target.matches('.btn-view')) {
                const row = e.target.closest('tr');
                const funcionario = row.cells[0].textContent;
                alert(`Visualizar detalhes de: ${funcionario}`);
            }
            
            if (e.target.matches('.btn-approve')) {
                const row = e.target.closest('tr');
                const funcionario = row.cells[0].textContent;
                if (confirm(`Aprovar solicitação de ${funcionario}?`)) {
                    const statusCell = row.querySelector('.status');
                    statusCell.className = 'status aprovado';
                    statusCell.textContent = 'APROVADA';
                }
            }
            
            if (e.target.matches('.btn-reject')) {
                const row = e.target.closest('tr');
                const funcionario = row.cells[0].textContent;
                if (confirm(`Rejeitar solicitação de ${funcionario}?`)) {
                    const statusCell = row.querySelector('.status');
                    statusCell.className = 'status rejeitada';
                    statusCell.textContent = 'REJEITADA';
                }
            }
        });
    }

    // Função para adicionar loading state
    function addLoadingState(table) {
        table.classList.add('table-loading');
    }

    function removeLoadingState(table) {
        table.classList.remove('table-loading');
    }

    // Função para lidar com tabelas vazias
    function handleEmptyTable() {
        const tables = document.querySelectorAll('.custom-table');
        
        tables.forEach(table => {
            const tbody = table.querySelector('tbody');
            if (!tbody || tbody.children.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="7" class="table-empty">
                            Nenhuma solicitação encontrada
                        </td>
                    </tr>
                `;
            }
        });
    }

    // Função para otimizar performance em tabelas grandes
    function optimizePerformance() {
        const tables = document.querySelectorAll('.custom-table');
        
        tables.forEach(table => {
            // Virtualização simples para tabelas muito grandes
            const tbody = table.querySelector('tbody');
            if (tbody && tbody.children.length > 100) {
                // Implementar virtualização se necessário
                console.log('Tabela grande detectada, considere implementar virtualização');
            }
        });
    }

    // Função para adicionar filtros personalizados
    function addCustomFilters() {
        const filterContainer = document.querySelector('.table-filters');
        if (filterContainer) {
            // Adicionar filtros por status, funcionário, etc.
            const statusFilter = document.createElement('select');
            statusFilter.innerHTML = `
                <option value="">Todos os Status</option>
                <option value="aprovado">Aprovada</option>
                <option value="pendente">Pendente</option>
                <option value="rejeitada">Rejeitada</option>
            `;
            
            statusFilter.addEventListener('change', function() {
                const filterValue = this.value;
                const rows = document.querySelectorAll('.custom-table tbody tr');
                
                rows.forEach(row => {
                    const statusCell = row.querySelector('.status');
                    if (!filterValue || statusCell.classList.contains(filterValue)) {
                        row.style.display = '';
                    } else {
                        row.style.display = 'none';
                    }
                });
            });
            
            filterContainer.appendChild(statusFilter);
        }
    }

    // Inicialização principal
    function initialize() {
        // Garante alinhamento inicial
        ensureTableAlignment();
        
        // Inicializa DataTables se disponível
        initializeDataTables();
        
        // Configura redimensionamento
        handleResize();
        
        // Inicializa botões de ação
        initializeActionButtons();
        
        // Lida com tabelas vazias
        handleEmptyTable();
        
        // Otimiza performance
        optimizePerformance();
        
        // Adiciona filtros personalizados
        addCustomFilters();
        
        console.log('Sistema de tabelas alinhadas inicializado com sucesso!');
    }

    // Executa inicialização
    initialize();

    // Função AGRESSIVA para forçar alinhamento quando tudo mais falha
    function forceTableAlignment() {
        if (typeof $ !== 'undefined' && $.fn.DataTable) {
            $('.custom-table').each(function() {
                if ($.fn.DataTable.isDataTable(this)) {
                    const $wrapper = $(this).closest('.dataTables_wrapper');
                    
                    // Remove classes que podem interferir
                    $wrapper.removeClass('force-recalc');
                    
                    // Força recálculo completo
                    setTimeout(() => {
                        $wrapper.addClass('force-recalc');
                        
                        setTimeout(() => {
                            $wrapper.removeClass('force-recalc');
                            ensureTableAlignment();
                        }, 50);
                    }, 10);
                }
            });
        }
    }

    // Função para detectar desalinhamento e corrigir automaticamente
    function detectAndFixMisalignment() {
        if (typeof $ !== 'undefined' && $.fn.DataTable) {
            $('.custom-table').each(function() {
                if ($.fn.DataTable.isDataTable(this)) {
                    const $wrapper = $(this).closest('.dataTables_wrapper');
                    const $headerTable = $wrapper.find('.dataTables_scrollHead table');
                    const $bodyTable = $wrapper.find('.dataTables_scrollBody table');
                    
                    if ($headerTable.length && $bodyTable.length) {
                        const headerWidth = $headerTable.outerWidth();
                        const bodyWidth = $bodyTable.outerWidth();
                        
                        // Se há diferença significativa, força realinhamento
                        if (Math.abs(headerWidth - bodyWidth) > 5) {
                            console.log('Desalinhamento detectado, forçando correção...');
                            forceTableAlignment();
                        }
                    }
                }
            });
        }
    }

    // Monitora continuamente o alinhamento
    setInterval(detectAndFixMisalignment, 2000);

    // Expõe funções globalmente para uso externo
    window.TableAlignment = {
        ensureAlignment: ensureTableAlignment,
        forceAlignment: forceTableAlignment,
        detectMisalignment: detectAndFixMisalignment,
        addLoading: addLoadingState,
        removeLoading: removeLoadingState,
        refresh: initialize
    };
});

// Função para atualizar dados da tabela via AJAX
function updateTableData(endpoint, tableSelector = '.custom-table') {
    const table = document.querySelector(tableSelector);
    if (!table) return;

    window.TableAlignment.addLoading(table);

    fetch(endpoint)
        .then(response => response.json())
        .then(data => {
            const tbody = table.querySelector('tbody');
            tbody.innerHTML = '';

            data.forEach(item => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${item.funcionario}</td>
                    <td>${item.periodo}</td>
                    <td>${item.dias}</td>
                    <td>${item.tipo}</td>
                    <td class="status ${item.status.toLowerCase()}">${item.status.toUpperCase()}</td>
                    <td>${item.solicitado_em}</td>
                    <td class="acoes">
                        <button class="btn-view" title="Visualizar">👁</button>
                        <button class="btn-approve" title="Aprovar">✔</button>
                        <button class="btn-reject" title="Rejeitar">❌</button>
                    </td>
                `;
                tbody.appendChild(row);
            });

            window.TableAlignment.removeLoading(table);
            window.TableAlignment.ensureAlignment();
        })
        .catch(error => {
            console.error('Erro ao atualizar dados da tabela:', error);
            window.TableAlignment.removeLoading(table);
        });
}