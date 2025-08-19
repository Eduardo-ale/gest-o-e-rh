/**
 * Sistema de Help Contextual
 * Fornece ajuda contextual baseada na página atual e elementos da interface
 */

class ContextualHelp {
    constructor() {
        this.helpData = {};
        this.currentPage = this.getCurrentPage();
        this.isVisible = false;
        this.init();
    }

    init() {
        this.loadHelpData();
        this.createHelpButton();
        this.createHelpPanel();
        this.bindEvents();
        this.loadPageSpecificHelp();
    }

    getCurrentPage() {
        const path = window.location.pathname;
        const segments = path.split('/').filter(segment => segment);
        
        if (segments.length === 0) return 'dashboard';
        if (segments.includes('employees')) return 'employees';
        if (segments.includes('timetracking')) return 'timetracking';
        if (segments.includes('payroll')) return 'payroll';
        if (segments.includes('vacation')) return 'vacation';
        if (segments.includes('hiring')) return 'hiring';
        if (segments.includes('reports')) return 'reports';
        
        return segments[0] || 'dashboard';
    }

    loadHelpData() {
        this.helpData = {
            dashboard: {
                title: 'Dashboard Principal',
                description: 'Visão geral do sistema com resumos e atalhos principais.',
                sections: [
                    {
                        title: 'Resumo de Atividades',
                        content: 'Mostra suas atividades recentes e pendências importantes.',
                        selector: '.activity-summary'
                    },
                    {
                        title: 'Atalhos Rápidos',
                        content: 'Acesso direto às funcionalidades mais utilizadas.',
                        selector: '.quick-actions'
                    },
                    {
                        title: 'Notificações',
                        content: 'Alertas e lembretes importantes para sua atenção.',
                        selector: '.notifications'
                    }
                ]
            },
            employees: {
                title: 'Gestão de Funcionários',
                description: 'Cadastro e gerenciamento de informações dos funcionários.',
                sections: [
                    {
                        title: 'Lista de Funcionários',
                        content: 'Visualize todos os funcionários cadastrados. Use os filtros para encontrar funcionários específicos.',
                        selector: '.employee-list'
                    },
                    {
                        title: 'Filtros',
                        content: 'Filtre por departamento, status, cargo ou use a busca por nome.',
                        selector: '.filters'
                    },
                    {
                        title: 'Novo Funcionário',
                        content: 'Clique aqui para cadastrar um novo funcionário no sistema.',
                        selector: '.btn-new-employee'
                    }
                ]
            },
            timetracking: {
                title: 'Controle de Ponto',
                description: 'Registro e acompanhamento de horários de trabalho.',
                sections: [
                    {
                        title: 'Registrar Ponto',
                        content: 'Clique para registrar entrada, saída ou intervalo. O sistema detecta automaticamente o tipo.',
                        selector: '.btn-clock-in'
                    },
                    {
                        title: 'Histórico de Registros',
                        content: 'Visualize seus registros de ponto por período. Você pode solicitar correções se necessário.',
                        selector: '.time-records'
                    },
                    {
                        title: 'Banco de Horas',
                        content: 'Acompanhe seu saldo de horas extras e compensações.',
                        selector: '.hour-bank'
                    }
                ]
            },
            payroll: {
                title: 'Folha de Pagamento',
                description: 'Gestão de salários, cálculos e contracheques.',
                sections: [
                    {
                        title: 'Contracheques',
                        content: 'Visualize e baixe seus contracheques mensais em PDF.',
                        selector: '.payslips'
                    },
                    {
                        title: 'Histórico Salarial',
                        content: 'Acompanhe o histórico de alterações salariais e benefícios.',
                        selector: '.salary-history'
                    },
                    {
                        title: 'Cálculos Detalhados',
                        content: 'Veja os detalhes dos cálculos de salário, descontos e benefícios.',
                        selector: '.calculation-details'
                    }
                ]
            },
            vacation: {
                title: 'Gestão de Férias',
                description: 'Solicitação e acompanhamento de férias.',
                sections: [
                    {
                        title: 'Solicitar Férias',
                        content: 'Faça uma nova solicitação de férias. Verifique seu saldo disponível antes.',
                        selector: '.btn-request-vacation'
                    },
                    {
                        title: 'Minhas Solicitações',
                        content: 'Acompanhe o status das suas solicitações de férias.',
                        selector: '.vacation-requests'
                    },
                    {
                        title: 'Saldo de Férias',
                        content: 'Visualize quantos dias de férias você tem disponível.',
                        selector: '.vacation-balance'
                    }
                ]
            },
            hiring: {
                title: 'Processo de Admissão',
                description: 'Gerenciamento do processo de contratação de novos funcionários.',
                sections: [
                    {
                        title: 'Novo Processo',
                        content: 'Inicie um novo processo de admissão para um candidato.',
                        selector: '.btn-new-hiring'
                    },
                    {
                        title: 'Checklist de Documentos',
                        content: 'Acompanhe a coleta de documentos necessários para admissão.',
                        selector: '.document-checklist'
                    },
                    {
                        title: 'Status do Processo',
                        content: 'Visualize o andamento de cada processo de admissão.',
                        selector: '.hiring-status'
                    }
                ]
            },
            reports: {
                title: 'Relatórios Gerenciais',
                description: 'Visualização de indicadores e geração de relatórios.',
                sections: [
                    {
                        title: 'Dashboard de Indicadores',
                        content: 'Visualize os principais indicadores de RH da empresa.',
                        selector: '.kpi-dashboard'
                    },
                    {
                        title: 'Filtros de Relatório',
                        content: 'Configure período, departamentos e outros filtros para personalizar relatórios.',
                        selector: '.report-filters'
                    },
                    {
                        title: 'Exportar Relatórios',
                        content: 'Exporte relatórios em Excel ou PDF para análise externa.',
                        selector: '.btn-export'
                    }
                ]
            }
        };
    }

    createHelpButton() {
        const helpButton = document.createElement('button');
        helpButton.id = 'contextual-help-btn';
        helpButton.className = 'help-button';
        helpButton.innerHTML = `
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"></circle>
                <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"></path>
                <line x1="12" y1="17" x2="12.01" y2="17"></line>
            </svg>
            <span>Ajuda</span>
        `;
        helpButton.title = 'Ajuda Contextual (F1)';
        
        document.body.appendChild(helpButton);
    }

    createHelpPanel() {
        const helpPanel = document.createElement('div');
        helpPanel.id = 'contextual-help-panel';
        helpPanel.className = 'help-panel hidden';
        helpPanel.innerHTML = `
            <div class="help-header">
                <h3 class="help-title">Ajuda</h3>
                <button class="help-close" title="Fechar (Esc)">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
            <div class="help-content">
                <div class="help-loading">Carregando ajuda...</div>
            </div>
            <div class="help-footer">
                <a href="/docs/user-guide/" target="_blank" class="help-link">
                    📚 Manual Completo
                </a>
                <a href="/docs/faq/" target="_blank" class="help-link">
                    ❓ FAQ
                </a>
                <button class="help-contact">
                    💬 Contato
                </button>
            </div>
        `;
        
        document.body.appendChild(helpPanel);
    }

    bindEvents() {
        // Botão de ajuda
        document.getElementById('contextual-help-btn').addEventListener('click', () => {
            this.toggleHelp();
        });

        // Botão fechar
        document.querySelector('.help-close').addEventListener('click', () => {
            this.hideHelp();
        });

        // Botão contato
        document.querySelector('.help-contact').addEventListener('click', () => {
            this.showContactModal();
        });

        // Teclas de atalho
        document.addEventListener('keydown', (e) => {
            if (e.key === 'F1') {
                e.preventDefault();
                this.toggleHelp();
            } else if (e.key === 'Escape' && this.isVisible) {
                this.hideHelp();
            }
        });

        // Clique fora do painel
        document.addEventListener('click', (e) => {
            const panel = document.getElementById('contextual-help-panel');
            const button = document.getElementById('contextual-help-btn');
            
            if (this.isVisible && !panel.contains(e.target) && !button.contains(e.target)) {
                this.hideHelp();
            }
        });

        // Tooltips interativos
        this.bindTooltips();
    }

    bindTooltips() {
        // Adiciona tooltips em elementos com data-help
        document.querySelectorAll('[data-help]').forEach(element => {
            element.addEventListener('mouseenter', (e) => {
                this.showTooltip(e.target, e.target.dataset.help);
            });

            element.addEventListener('mouseleave', () => {
                this.hideTooltip();
            });
        });
    }

    showTooltip(element, text) {
        const tooltip = document.createElement('div');
        tooltip.className = 'help-tooltip';
        tooltip.textContent = text;
        
        document.body.appendChild(tooltip);
        
        const rect = element.getBoundingClientRect();
        tooltip.style.left = rect.left + (rect.width / 2) - (tooltip.offsetWidth / 2) + 'px';
        tooltip.style.top = rect.top - tooltip.offsetHeight - 8 + 'px';
        
        setTimeout(() => tooltip.classList.add('visible'), 10);
    }

    hideTooltip() {
        const tooltip = document.querySelector('.help-tooltip');
        if (tooltip) {
            tooltip.remove();
        }
    }

    toggleHelp() {
        if (this.isVisible) {
            this.hideHelp();
        } else {
            this.showHelp();
        }
    }

    showHelp() {
        const panel = document.getElementById('contextual-help-panel');
        panel.classList.remove('hidden');
        this.isVisible = true;
        
        this.loadHelpContent();
        
        // Analytics
        this.trackHelpUsage('help_opened', this.currentPage);
    }

    hideHelp() {
        const panel = document.getElementById('contextual-help-panel');
        panel.classList.add('hidden');
        this.isVisible = false;
    }

    loadHelpContent() {
        const helpContent = document.querySelector('.help-content');
        const pageHelp = this.helpData[this.currentPage];
        
        if (!pageHelp) {
            helpContent.innerHTML = `
                <div class="help-section">
                    <h4>Ajuda não disponível</h4>
                    <p>Não há ajuda específica para esta página.</p>
                    <p>Consulte o <a href="/docs/user-guide/" target="_blank">manual completo</a> ou entre em contato conosco.</p>
                </div>
            `;
            return;
        }

        let content = `
            <div class="help-page-info">
                <h4>${pageHelp.title}</h4>
                <p>${pageHelp.description}</p>
            </div>
        `;

        if (pageHelp.sections && pageHelp.sections.length > 0) {
            content += '<div class="help-sections">';
            
            pageHelp.sections.forEach(section => {
                const isElementVisible = section.selector ? 
                    document.querySelector(section.selector) !== null : true;
                
                content += `
                    <div class="help-section ${isElementVisible ? '' : 'help-section-hidden'}">
                        <h5>${section.title}</h5>
                        <p>${section.content}</p>
                        ${section.selector && isElementVisible ? 
                            `<button class="help-highlight-btn" data-selector="${section.selector}">
                                🎯 Destacar elemento
                            </button>` : ''}
                    </div>
                `;
            });
            
            content += '</div>';
        }

        // Adiciona dicas específicas da página
        const pageTips = this.getPageSpecificTips();
        if (pageTips.length > 0) {
            content += `
                <div class="help-tips">
                    <h5>💡 Dicas</h5>
                    <ul>
                        ${pageTips.map(tip => `<li>${tip}</li>`).join('')}
                    </ul>
                </div>
            `;
        }

        helpContent.innerHTML = content;

        // Bind eventos dos botões de destaque
        document.querySelectorAll('.help-highlight-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const selector = e.target.dataset.selector;
                this.highlightElement(selector);
            });
        });
    }

    getPageSpecificTips() {
        const tips = {
            dashboard: [
                'Use os atalhos rápidos para acessar funcionalidades frequentes',
                'Verifique as notificações regularmente para não perder prazos',
                'O dashboard é atualizado em tempo real'
            ],
            employees: [
                'Use Ctrl+F para busca rápida na lista',
                'Clique no nome do funcionário para ver detalhes completos',
                'Os filtros podem ser combinados para busca mais específica'
            ],
            timetracking: [
                'Você pode registrar ponto mesmo offline (sincroniza depois)',
                'Use a correção de ponto para ajustar registros incorretos',
                'O banco de horas é calculado automaticamente'
            ],
            payroll: [
                'Contracheques ficam disponíveis até o dia 30 de cada mês',
                'Você pode baixar contracheques de meses anteriores',
                'Dúvidas sobre cálculos? Entre em contato com o RH'
            ],
            vacation: [
                'Verifique seu saldo antes de solicitar férias',
                'Férias podem ser parceladas em até 3 períodos',
                'Solicitações são aprovadas pelo seu gestor direto'
            ],
            hiring: [
                'Todos os documentos são obrigatórios para finalizar admissão',
                'Use a validação automática para verificar CPF e PIS',
                'O contrato pode ser assinado eletronicamente'
            ],
            reports: [
                'Relatórios podem ser exportados em Excel ou PDF',
                'Use filtros para personalizar os dados exibidos',
                'Alguns relatórios podem ser agendados automaticamente'
            ]
        };

        return tips[this.currentPage] || [];
    }

    highlightElement(selector) {
        // Remove destaques anteriores
        document.querySelectorAll('.help-highlighted').forEach(el => {
            el.classList.remove('help-highlighted');
        });

        // Adiciona destaque ao elemento
        const element = document.querySelector(selector);
        if (element) {
            element.classList.add('help-highlighted');
            element.scrollIntoView({ behavior: 'smooth', block: 'center' });
            
            // Remove destaque após 3 segundos
            setTimeout(() => {
                element.classList.remove('help-highlighted');
            }, 3000);
        }
    }

    loadPageSpecificHelp() {
        // Adiciona ajuda específica baseada em elementos da página
        this.addFormHelp();
        this.addTableHelp();
        this.addButtonHelp();
    }

    addFormHelp() {
        // Adiciona ajuda em campos de formulário
        document.querySelectorAll('input, select, textarea').forEach(field => {
            if (!field.dataset.help && field.labels && field.labels.length > 0) {
                const label = field.labels[0].textContent;
                field.dataset.help = `Campo: ${label}`;
            }
        });
    }

    addTableHelp() {
        // Adiciona ajuda em cabeçalhos de tabela
        document.querySelectorAll('th').forEach(header => {
            if (!header.dataset.help) {
                header.dataset.help = `Coluna: ${header.textContent}. Clique para ordenar.`;
            }
        });
    }

    addButtonHelp() {
        // Adiciona ajuda em botões sem título
        document.querySelectorAll('button:not([title]):not([data-help])').forEach(button => {
            const text = button.textContent.trim();
            if (text) {
                button.dataset.help = `Botão: ${text}`;
            }
        });
    }

    showContactModal() {
        const modal = document.createElement('div');
        modal.className = 'help-contact-modal';
        modal.innerHTML = `
            <div class="modal-overlay">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3>Entre em Contato</h3>
                        <button class="modal-close">×</button>
                    </div>
                    <div class="modal-body">
                        <div class="contact-options">
                            <a href="mailto:core.ms.suporteti@gmail.com" class="contact-option">
                                <span class="contact-icon-gif">
                                    <img src="/static/email ajuda.gif" alt="Email" class="contact-gif">
                                </span>
                                <div>
                                    <strong>Email</strong>
                                    <p>core.ms.suporteti@gmail.com</p>
                                </div>
                            </a>
                            <a href="tel:+556733783556" class="contact-option">
                                <span class="contact-icon-gif">
                                    <img src="/static/telefone ajuda_9336444.png" alt="Telefone" class="contact-gif">
                                </span>
                                <div>
                                    <strong>Telefone</strong>
                                    <p>(67) 3378-3556</p>
                                </div>
                            </a>
                            <a href="https://wa.me/5567992644308" target="_blank" class="contact-option">
                                <span class="contact-icon-gif">
                                    <img src="/static/whats ajuda.gif" alt="WhatsApp" class="contact-gif">
                                </span>
                                <div>
                                    <strong>WhatsApp</strong>
                                    <p>(67) 99264-4308</p>
                                </div>
                            </a>
                        </div>
                        <div class="contact-hours">
                            <h4>Horário de Atendimento</h4>
                            <p>Segunda a Sexta: 8h às 18h<br>
                            Sábado: 8h às 12h (urgências)</p>
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(modal);

        // Eventos do modal
        modal.querySelector('.modal-close').addEventListener('click', () => {
            modal.remove();
        });

        modal.querySelector('.modal-overlay').addEventListener('click', (e) => {
            if (e.target === e.currentTarget) {
                modal.remove();
            }
        });
    }

    trackHelpUsage(action, page) {
        // Analytics para melhorar o sistema de ajuda
        if (typeof gtag !== 'undefined') {
            gtag('event', action, {
                'event_category': 'help_system',
                'event_label': page,
                'value': 1
            });
        }
    }
}

// Inicializa o sistema quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', () => {
    window.contextualHelp = new ContextualHelp();
});

// Atualiza ajuda quando a página muda (para SPAs)
window.addEventListener('popstate', () => {
    if (window.contextualHelp) {
        window.contextualHelp.currentPage = window.contextualHelp.getCurrentPage();
        window.contextualHelp.loadPageSpecificHelp();
    }
});