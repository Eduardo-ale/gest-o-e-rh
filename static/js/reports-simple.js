/* ===== REPORTS SIMPLE JAVASCRIPT ===== */

// Variáveis globais
let graficoTendencia, graficoComparativo;

// Inicialização
document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard carregado');
    configurarEventListeners();
    inicializarGraficos();
});

// ===== EVENT LISTENERS ===== //
function configurarEventListeners() {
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
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            salvarRelatorio();
        });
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
    console.log(`${tipo.toUpperCase()}: ${mensagem}`);
    alert(mensagem);
}

// ===== FILTROS ===== //
function toggleFilters() {
    const content = document.getElementById('filtersContent');
    const btn = document.querySelector('.btn-collapse i');
    
    if (content && btn) {
        if (content.style.display === 'none') {
            content.style.display = 'block';
            btn.className = 'fas fa-chevron-up';
        } else {
            content.style.display = 'none';
            btn.className = 'fas fa-chevron-down';
        }
    }
}

function limparFiltros() {
    const hoje = new Date();
    const primeiroDiaMes = new Date(hoje.getFullYear(), hoje.getMonth(), 1);
    
    const dataInicio = document.getElementById('dataInicio');
    const dataFim = document.getElementById('dataFim');
    const departamento = document.getElementById('departamento');
    
    if (dataInicio) dataInicio.value = formatarData(primeiroDiaMes);
    if (dataFim) dataFim.value = formatarData(hoje);
    if (departamento) departamento.value = '';
}

// ===== DASHBOARD ===== //
function atualizarDashboard() {
    mostrarLoading();
    
    const dataInicio = document.getElementById('dataInicio')?.value;
    const dataFim = document.getElementById('dataFim')?.value;
    const departamento = document.getElementById('departamento')?.value;
    
    if (!dataInicio || !dataFim) {
        ocultarLoading();
        mostrarNotificacao('Por favor, selecione as datas', 'error');
        return;
    }
    
    const params = new URLSearchParams({
        data_inicio: dataInicio,
        data_fim: dataFim,
        indicadores: ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
    });
    
    if (departamento) {
        params.append('departamento', departamento);
    }
    
    fetch(`/relatorios/api/indicadores/?${params}`)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                atualizarCards(data.data);
                mostrarNotificacao('Dashboard atualizado com sucesso!', 'success');
            } else {
                throw new Error(data.error || 'Erro desconhecido');
            }
        })
        .catch(error => {
            console.error('Erro ao carregar dados:', error);
            mostrarNotificacao('Erro ao carregar dados: ' + error.message, 'error');
        })
        .finally(() => {
            ocultarLoading();
        });
}

function atualizarCards(dados) {
    // Absenteísmo
    if (dados.absenteismo) {
        const elemento = document.getElementById('valor-absenteismo');
        if (elemento) {
            elemento.textContent = (dados.absenteismo.percentual || 0) + '%';
        }
    }
    
    // Turnover
    if (dados.turnover) {
        const elemento = document.getElementById('valor-turnover');
        if (elemento) {
            elemento.textContent = (dados.turnover.percentual || 0) + '%';
        }
    }
    
    // Produtividade
    if (dados.produtividade) {
        const elemento = document.getElementById('valor-produtividade');
        if (elemento) {
            elemento.textContent = (dados.produtividade.produtividade_media || 0) + 'h';
        }
    }
    
    // Custo da Folha
    if (dados.custo_folha) {
        const elemento = document.getElementById('valor-custo');
        if (elemento) {
            elemento.textContent = formatarMoeda(dados.custo_folha.custo_total_bruto || 0);
        }
    }
}

// ===== ANÁLISE DETALHADA ===== //
function showAnalysis(tipo) {
    // Remover classe active de todas as abas
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Adicionar classe active na aba clicada
    if (event && event.target) {
        event.target.classList.add('active');
    }
    
    const content = document.getElementById('analysisContent');
    if (!content) return;
    
    let html = '<div class="analysis-item">Carregando análise...</div>';
    
    switch(tipo) {
        case 'absenteismo':
            html = `
                <div class="analysis-item">
                    <div class="analysis-metric">
                        <span class="metric-label">Análise de Absenteísmo</span>
                        <span class="metric-value">Em desenvolvimento</span>
                    </div>
                </div>
            `;
            break;
            
        case 'turnover':
            html = `
                <div class="analysis-item">
                    <div class="analysis-metric">
                        <span class="metric-label">Análise de Turnover</span>
                        <span class="metric-value">Em desenvolvimento</span>
                    </div>
                </div>
            `;
            break;
            
        case 'produtividade':
            html = `
                <div class="analysis-item">
                    <div class="analysis-metric">
                        <span class="metric-label">Análise de Produtividade</span>
                        <span class="metric-value">Em desenvolvimento</span>
                    </div>
                </div>
            `;
            break;
    }
    
    content.innerHTML = html;
}

// ===== GRÁFICOS ===== //
function inicializarGraficos() {
    try {
        inicializarGraficoTendencia();
        inicializarGraficoComparativo();
    } catch (error) {
        console.error('Erro ao inicializar gráficos:', error);
    }
}

function inicializarGraficoTendencia() {
    const ctx = document.getElementById('graficoTendencia');
    if (!ctx || typeof Chart === 'undefined') return;
    
    try {
        graficoTendencia = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun'],
                datasets: [{
                    label: 'Absenteísmo (%)',
                    data: [3.2, 2.8, 3.5, 2.9, 3.1, 2.7],
                    borderColor: '#ef4444',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    tension: 0.4
                }, {
                    label: 'Turnover (%)',
                    data: [4.1, 3.8, 4.2, 3.5, 3.9, 3.6],
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    } catch (error) {
        console.error('Erro no gráfico de tendência:', error);
    }
}

function inicializarGraficoComparativo() {
    const ctx = document.getElementById('graficoComparativo');
    if (!ctx || typeof Chart === 'undefined') return;
    
    try {
        graficoComparativo = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Vendas', 'TI', 'RH', 'Financeiro'],
                datasets: [{
                    label: 'Absenteísmo (%)',
                    data: [2.5, 1.8, 3.2, 2.1],
                    backgroundColor: '#ef4444'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    } catch (error) {
        console.error('Erro no gráfico comparativo:', error);
    }
}

// ===== EXPORTAÇÃO ===== //
function exportarRelatorio(formato) {
    const dataInicio = document.getElementById('dataInicio')?.value;
    const dataFim = document.getElementById('dataFim')?.value;
    const departamento = document.getElementById('departamento')?.value;
    
    if (!dataInicio || !dataFim) {
        mostrarNotificacao('Por favor, selecione as datas', 'error');
        return;
    }
    
    const params = new URLSearchParams({
        formato: formato,
        data_inicio: dataInicio,
        data_fim: dataFim,
        indicadores: ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
    });
    
    if (departamento) {
        params.append('departamento', departamento);
    }
    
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
        mostrarNotificacao(`Relatório ${formato.toUpperCase()} exportado!`, 'success');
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
                    const dataInicio = document.getElementById('dataInicio');
                    if (dataInicio) dataInicio.value = relatorio.filtros.data_inicio;
                }
                if (relatorio.filtros.data_fim) {
                    const dataFim = document.getElementById('dataFim');
                    if (dataFim) dataFim.value = relatorio.filtros.data_fim;
                }
                if (relatorio.filtros.departamento) {
                    const departamento = document.getElementById('departamento');
                    if (departamento) departamento.value = relatorio.filtros.departamento;
                }
                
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

function salvarRelatorio() {
    const nomeRelatorio = document.getElementById('nomeRelatorio')?.value;
    const descricaoRelatorio = document.getElementById('descricaoRelatorio')?.value;
    const publicoRelatorio = document.getElementById('publicoRelatorio')?.checked;
    
    if (!nomeRelatorio) {
        mostrarNotificacao('Por favor, informe o nome do relatório', 'error');
        return;
    }
    
    const dados = {
        nome: nomeRelatorio,
        descricao: descricaoRelatorio || '',
        publico: publicoRelatorio || false,
        filtros: {
            data_inicio: document.getElementById('dataInicio')?.value || '',
            data_fim: document.getElementById('dataFim')?.value || '',
            departamento: document.getElementById('departamento')?.value || ''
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
            
            // Recarregar página após 1 segundo
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            throw new Error(data.error || 'Erro ao salvar relatório');
        }
    })
    .catch(error => {
        console.error('Erro:', error);
        mostrarNotificacao('Erro ao salvar relatório: ' + error.message, 'error');
    })
    .finally(() => {
        ocultarLoading();
    });
}

function getCsrfToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}