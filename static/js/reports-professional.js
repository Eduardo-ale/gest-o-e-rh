/* ===== REPORTS PROFESSIONAL JAVASCRIPT ===== */

// Variáveis globais
let graficoTendencia, graficoComparativo;
let dadosAtuais = {};

// Inicialização
document.addEventListener('DOMContentLoaded', function() {
    inicializarDashboard();
    configurarEventListeners();
    inicializarGraficos();
});

// ===== INICIALIZAÇÃO ===== //
function inicializarDashboard() {
    // Configurar data padrão se não estiver definida
    const hoje = new Date();
    const primeiroDiaMes = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
    
    if (!document.getElementById('dataInicio').value) {
        document.getElementById('dataInicio').value = formatarData(primeiroDiaMes);
    }
    
    if (!document.getElementById('dataFim').value) {
        document.getElementById('dataFim').value = formatarData(hoje);
    }
    
    // Carregar dados iniciais
    atualizarDashboard();
}

function configurarEventListeners() {
    // Filtros
    document.getElementById('dataInicio').addEventListener('change', validarPeriodo);
    document.getElementById('dataFim').addEventListener('change', validarPeriodo);
    
    // Controles de gráfico
    const periodoGrafico = document.getElementById('periodoGrafico');
    if (periodoGrafico) {
        periodoGrafico.addEventListener('change', atualizarGraficoTendencia);
    }
    
    const indicadorComparativo = document.getElementById('indicadorComparativo');
    if (indicadorComparativo) {
        indicadorComparativo.addEventListener('change', atualizarGraficoComparativo);
    }
    
    // Modal
    const modal = document.getElementById('modalSalvarRelatorio');
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                fecharModalSalvar();
            }
        });
    }
    
    // Form de salvar relatório
    const form = document.getElementById('formSalvarRelatorio');
    if (form) {
        form.addEventListener('submit', salvarRelatorio);
    }
    
    // Tecla ESC para fechar modal
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            fecharModalSalvar();
        }
    });
}

// ===== UTILITÁRIOS ===== //
function formatarData(data) {
    return data.toISOString().split('T')[0];
}

function formatarMoeda(valor) {
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(valor);
}

function formatarNumero(valor, decimais = 1) {
    return new Intl.NumberFormat('pt-BR', {
        minimumFractionDigits: decimais,
        maximumFractionDigits: decimais
    }).format(valor);
}

function mostrarLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.add('show');
    }
}

function ocultarLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.remove('show');
    }
}

function mostrarNotificacao(mensagem, tipo = 'info') {
    // Implementar sistema de notificações toast
    console.log(`${tipo.toUpperCase()}: ${mensagem}`);
    
    // Por enquanto, usar alert simples
    if (tipo === 'error') {
        alert(`Erro: ${mensagem}`);
    } else if (tipo === 'success') {
        alert(`Sucesso: ${mensagem}`);
    }
}

// ===== VALIDAÇÕES ===== //
function validarPeriodo() {
    const dataInicio = new Date(document.getElementById('dataInicio').value);
    const dataFim = new Date(document.getElementById('dataFim').value);
    
    if (dataInicio > dataFim) {
        mostrarNotificacao('Data de início não pode ser maior que data de fim', 'error');
        return false;
    }
    
    const diffTime = Math.abs(dataFim - dataInicio);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    
    if (diffDays > 365) {
        mostrarNotificacao('Período não pode ser maior que 1 ano', 'error');
        return false;
    }
    
    return true;
}

// ===== FILTROS ===== //
function toggleFilters() {
    const content = document.getElementById('filtersContent');
    const btn = document.querySelector('.btn-collapse i');
    
    if (content.style.display === 'none') {
        content.style.display = 'block';
        btn.className = 'fas fa-chevron-up';
    } else {
        content.style.display = 'none';
        btn.className = 'fas fa-chevron-down';
    }
}

function limparFiltros() {
    const hoje = new Date();
    const primeiroDiaMes = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
    
    document.getElementById('dataInicio').value = formatarData(primeiroDiaMes);
    document.getElementById('dataFim').value = formatarData(hoje);
    document.getElementById('departamento').value = '';
    document.getElementById('tipoComparacao').value = 'mensal';
    
    atualizarDashboard();
}

// ===== DASHBOARD ===== //
function atualizarDashboard() {
    if (!validarPeriodo()) {
        return;
    }
    
    mostrarLoading();
    
    const params = obterParametrosFiltro();
    
    fetch(`/relatorios/api/indicadores/?${params}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                dadosAtuais = data.data;
                atualizarCards(data.data);
                atualizarDetalhes(data.data);
                atualizarGraficos(data.data);
            } else {
                throw new Error(data.error || 'Erro desconhecido');
            }
        })
        .catch(error => {
            console.error('Erro ao carregar dados:', error);
            mostrarNotificacao('Erro ao carregar dados do dashboard', 'error');
        })
        .finally(() => {
            ocultarLoading();
        });
}

function obterParametrosFiltro() {
    const params = new URLSearchParams({
        data_inicio: document.getElementById('dataInicio').value,
        data_fim: document.getElementById('dataFim').value,
        indicadores: ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
    });
    
    const departamento = document.getElementById('departamento').value;
    if (departamento) {
        params.append('departamento', departamento);
    }
    
    return params;
}

function atualizarCards(dados) {
    // Absenteísmo
    if (dados.absenteismo) {
        const elemento = document.getElementById('valor-absenteismo');
        if (elemento) {
            elemento.textContent = formatarNumero(dados.absenteismo.percentual) + '%';
        }
    }
    
    // Turnover
    if (dados.turnover) {
        const elemento = document.getElementById('valor-turnover');
        if (elemento) {
            elemento.textContent = formatarNumero(dados.turnover.percentual) + '%';
        }
    }
    
    // Produtividade
    if (dados.produtividade) {
        const elemento = document.getElementById('valor-produtividade');
        if (elemento) {
            elemento.textContent = formatarNumero(dados.produtividade.produtividade_media) + 'h';
        }
    }
    
    // Custo da Folha
    if (dados.custo_folha) {
        const elemento = document.getElementById('valor-custo');
        if (elemento) {
            elemento.textContent = formatarMoeda(dados.custo_folha.custo_total_bruto);
        }
    }
}

function atualizarDetalhes(dados) {
    // Atualizar análise detalhada baseada na aba ativa
    const tabAtiva = document.querySelector('.tab-btn.active');
    if (tabAtiva) {
        const tipo = tabAtiva.textContent.toLowerCase();
        showAnalysis(tipo);
    }
}

// ===== ANÁLISE DETALHADA ===== //
function showAnalysis(tipo) {
    // Remover classe active de todas as abas
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Adicionar classe active na aba clicada
    event.target.classList.add('active');
    
    const content = document.getElementById('analysisContent');
    if (!content) return;
    
    let html = '';
    
    switch(tipo) {
        case 'absenteismo':
            if (dadosAtuais.absenteismo) {
                html = `
                    <div class="analysis-item">
                        <div class="analysis-metric">
                            <span class="metric-label">Horas Perdidas</span>
                            <span class="metric-value">${dadosAtuais.absenteismo.horas_perdidas}h</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Funcionários Ativos</span>
                            <span class="metric-value">${dadosAtuais.absenteismo.funcionarios_ativos}</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Dias Úteis</span>
                            <span class="metric-value">${dadosAtuais.absenteismo.dias_uteis}</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Horas Previstas</span>
                            <span class="metric-value">${dadosAtuais.absenteismo.horas_previstas}h</span>
                        </div>
                    </div>
                `;
            }
            break;
            
        case 'turnover':
            if (dadosAtuais.turnover) {
                html = `
                    <div class="analysis-item">
                        <div class="analysis-metric">
                            <span class="metric-label">Admissões</span>
                            <span class="metric-value">${dadosAtuais.turnover.admissoes}</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Demissões</span>
                            <span class="metric-value">${dadosAtuais.turnover.demissoes}</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Funcionários Médio</span>
                            <span class="metric-value">${Math.round(dadosAtuais.turnover.funcionarios_medio)}</span>
                        </div>
                    </div>
                `;
            }
            break;
            
        case 'produtividade':
            if (dadosAtuais.produtividade) {
                html = `
                    <div class="analysis-item">
                        <div class="analysis-metric">
                            <span class="metric-label">Produtividade Média</span>
                            <span class="metric-value">${formatarNumero(dadosAtuais.produtividade.produtividade_media)}h</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Total de Funcionários</span>
                            <span class="metric-value">${dadosAtuais.produtividade.total_funcionarios}</span>
                        </div>
                        <div class="analysis-metric">
                            <span class="metric-label">Horas Extras Total</span>
                            <span class="metric-value">${dadosAtuais.produtividade.horas_extras_total}h</span>
                        </div>
                    </div>
                `;
            }
            break;
    }
    
    content.innerHTML = html;
}

// ===== GRÁFICOS ===== //
function inicializarGraficos() {
    inicializarGraficoTendencia();
    inicializarGraficoComparativo();
}

function inicializarGraficoTendencia() {
    const ctx = document.getElementById('graficoTendencia');
    if (!ctx) return;
    
    graficoTendencia = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun'],
            datasets: [{
                label: 'Absenteísmo (%)',
                data: [3.2, 2.8, 3.5, 2.9, 3.1, 2.7],
                borderColor: '#ef4444',
                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                tension: 0.4,
                fill: true
            }, {
                label: 'Turnover (%)',
                data: [4.1, 3.8, 4.2, 3.5, 3.9, 3.6],
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Período'
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Percentual (%)'
                    },
                    beginAtZero: true
                }
            },
            interaction: {
                mode: 'nearest',
                axis: 'x',
                intersect: false
            }
        }
    });
}

function inicializarGraficoComparativo() {
    const ctx = document.getElementById('graficoComparativo');
    if (!ctx) return;
    
    graficoComparativo = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Vendas', 'TI', 'RH', 'Financeiro', 'Operações'],
            datasets: [{
                label: 'Absenteísmo (%)',
                data: [2.5, 1.8, 3.2, 2.1, 2.8],
                backgroundColor: '#ef4444',
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Departamentos'
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Percentual (%)'
                    },
                    beginAtZero: true
                }
            }
        }
    });
}

function atualizarGraficos(dados) {
    // Atualizar com dados reais quando disponível
    // Por enquanto, manter dados de exemplo
}

function atualizarGraficoTendencia() {
    const periodo = document.getElementById('periodoGrafico').value;
    // Implementar lógica para atualizar baseado no período selecionado
}

function atualizarGraficoComparativo() {
    const indicador = document.getElementById('indicadorComparativo').value;
    
    if (!graficoComparativo) return;
    
    let dados, cor;
    
    switch(indicador) {
        case 'absenteismo':
            dados = [2.5, 1.8, 3.2, 2.1, 2.8];
            cor = '#ef4444';
            break;
        case 'turnover':
            dados = [3.8, 2.2, 4.1, 2.9, 3.5];
            cor = '#3b82f6';
            break;
        case 'produtividade':
            dados = [7.2, 8.1, 6.8, 7.5, 7.0];
            cor = '#10b981';
            break;
        default:
            return;
    }
    
    graficoComparativo.data.datasets[0].data = dados;
    graficoComparativo.data.datasets[0].backgroundColor = cor;
    graficoComparativo.data.datasets[0].label = indicador.charAt(0).toUpperCase() + indicador.slice(1) + ' (%)';
    graficoComparativo.update();
}

// ===== EXPORTAÇÃO ===== //
function exportarRelatorio(formato) {
    const params = obterParametrosFiltro();
    params.append('formato', formato);
    
    mostrarLoading();
    
    // Criar link temporário para download
    const url = `/relatorios/exportar/?${params}`;
    const link = document.createElement('a');
    link.href = url;
    link.download = `relatorio_${formato}_${new Date().toISOString().split('T')[0]}`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    setTimeout(() => {
        ocultarLoading();
        mostrarNotificacao(`Relatório ${formato.toUpperCase()} exportado com sucesso!`, 'success');
    }, 1000);
}

// ===== RELATÓRIOS SALVOS ===== //
function carregarRelatorio(relatorioId) {
    mostrarLoading();
    
    fetch(`/relatorios/carregar/${relatorioId}/`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const relatorio = data.relatorio;
                
                // Aplicar filtros do relatório
                if (relatorio.filtros.data_inicio) {
                    document.getElementById('dataInicio').value = relatorio.filtros.data_inicio;
                }
                if (relatorio.filtros.data_fim) {
                    document.getElementById('dataFim').value = relatorio.filtros.data_fim;
                }
                if (relatorio.filtros.departamento) {
                    document.getElementById('departamento').value = relatorio.filtros.departamento;
                }
                
                // Atualizar dashboard
                atualizarDashboard();
                
                mostrarNotificacao('Relatório carregado com sucesso!', 'success');
            } else {
                throw new Error(data.error || 'Erro ao carregar relatório');
            }
        })
        .catch(error => {
            console.error('Erro:', error);
            mostrarNotificacao('Erro ao carregar relatório', 'error');
        })
        .finally(() => {
            ocultarLoading();
        });
}

function editarRelatorio(relatorioId) {
    // Implementar edição de relatório
    console.log('Editar relatório:', relatorioId);
}

function excluirRelatorio(relatorioId) {
    if (!confirm('Tem certeza que deseja excluir este relatório?')) {
        return;
    }
    
    // Implementar exclusão de relatório
    console.log('Excluir relatório:', relatorioId);
}

// ===== MODAL ===== //
function abrirModalSalvar() {
    const modal = document.getElementById('modalSalvarRelatorio');
    if (modal) {
        modal.classList.add('show');
        document.body.style.overflow = 'hidden';
    }
}

function fecharModalSalvar() {
    const modal = document.getElementById('modalSalvarRelatorio');
    if (modal) {
        modal.classList.remove('show');
        document.body.style.overflow = '';
        
        // Limpar formulário
        const form = document.getElementById('formSalvarRelatorio');
        if (form) {
            form.reset();
        }
    }
}

function salvarRelatorio(event) {
    event.preventDefault();
    
    const dados = {
        nome: document.getElementById('nomeRelatorio').value,
        descricao: document.getElementById('descricaoRelatorio').value,
        publico: document.getElementById('publicoRelatorio').checked,
        filtros: {
            data_inicio: document.getElementById('dataInicio').value,
            data_fim: document.getElementById('dataFim').value,
            departamento: document.getElementById('departamento').value
        },
        indicadores: ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
    };
    
    mostrarLoading();
    
    fetch('/relatorios/salvar/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        },
        body: JSON.stringify(dados)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            mostrarNotificacao('Relatório salvo com sucesso!', 'success');
            fecharModalSalvar();
            
            // Recarregar página para mostrar novo relatório
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            throw new Error(data.error || 'Erro ao salvar relatório');
        }
    })
    .catch(error => {
        console.error('Erro:', error);
        mostrarNotificacao('Erro ao salvar relatório', 'error');
    })
    .finally(() => {
        ocultarLoading();
    });
}

function getCsrfToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}

// ===== UTILITÁRIOS DE INTERFACE ===== //
function toggleDropdown(element) {
    const dropdown = element.nextElementSibling;
    if (dropdown) {
        dropdown.classList.toggle('show');
    }
}

// Fechar dropdowns ao clicar fora
document.addEventListener('click', function(event) {
    const dropdowns = document.querySelectorAll('.dropdown-menu');
    dropdowns.forEach(dropdown => {
        if (!dropdown.parentElement.contains(event.target)) {
            dropdown.classList.remove('show');
        }
    });
});

// ===== PERFORMANCE ===== //
// Debounce para filtros
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Aplicar debounce nos filtros
const atualizarDashboardDebounced = debounce(atualizarDashboard, 500);

// Substituir event listeners dos filtros
document.addEventListener('DOMContentLoaded', function() {
    const dataInicio = document.getElementById('dataInicio');
    const dataFim = document.getElementById('dataFim');
    const departamento = document.getElementById('departamento');
    
    if (dataInicio) dataInicio.addEventListener('change', atualizarDashboardDebounced);
    if (dataFim) dataFim.addEventListener('change', atualizarDashboardDebounced);
    if (departamento) departamento.addEventListener('change', atualizarDashboardDebounced);
});