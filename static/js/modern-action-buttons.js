/**
 * Componentes React modernos para botões de ação do sistema
 * Inclui: Atualizar Dados e Sair do Sistema
 */

// Componente para botão de atualizar dados
const RefreshButton = ({ onRefresh, isLoading = false, className = '' }) => {
    const [isRefreshing, setIsRefreshing] = React.useState(false);
    const [lastUpdate, setLastUpdate] = React.useState(null);

    const handleRefresh = async () => {
        if (isRefreshing) return;
        
        setIsRefreshing(true);
        try {
            if (onRefresh) {
                await onRefresh();
            }
            setLastUpdate(new Date());
            
            // Mostrar feedback visual de sucesso
            showNotification('Dados atualizados com sucesso!', 'success');
        } catch (error) {
            console.error('Erro ao atualizar dados:', error);
            showNotification('Erro ao atualizar dados. Tente novamente.', 'error');
        } finally {
            setIsRefreshing(false);
        }
    };

    return React.createElement('button', {
        type: 'button',
        className: `modern-refresh-btn group relative inline-flex items-center px-6 py-3 border border-transparent text-sm font-medium rounded-lg text-white bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transform transition-all duration-200 hover:scale-105 shadow-lg hover:shadow-xl ${className}`,
        onClick: handleRefresh,
        disabled: isRefreshing || isLoading,
        'aria-label': 'Atualizar dados do sistema'
    }, [
        // Ícone com animação
        React.createElement('div', {
            key: 'icon',
            className: `mr-3 transition-transform duration-500 ${isRefreshing ? 'animate-spin' : 'group-hover:rotate-180'}`
        }, [
            React.createElement('i', {
                key: 'icon-element',
                className: 'fas fa-sync-alt text-lg'
            })
        ]),
        
        // Texto do botão
        React.createElement('span', {
            key: 'text',
            className: 'font-semibold'
        }, isRefreshing ? 'Atualizando...' : 'Atualizar Dados'),
        
        // Indicador de última atualização
        lastUpdate && React.createElement('div', {
            key: 'last-update',
            className: 'absolute -bottom-6 left-1/2 transform -translate-x-1/2 text-xs text-gray-500 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity duration-200'
        }, `Última atualização: ${lastUpdate.toLocaleTimeString()}`),
        
        // Efeito de brilho
        React.createElement('div', {
            key: 'shine',
            className: 'absolute inset-0 rounded-lg bg-gradient-to-r from-transparent via-white to-transparent opacity-0 group-hover:opacity-20 transform -skew-x-12 -translate-x-full group-hover:translate-x-full transition-all duration-700'
        })
    ]);
};

// Componente para botão de sair do sistema
const LogoutButton = ({ onLogout, className = '' }) => {
    const [isLoggingOut, setIsLoggingOut] = React.useState(false);
    const [showConfirm, setShowConfirm] = React.useState(false);

    const handleLogout = async () => {
        if (isLoggingOut) return;
        
        setIsLoggingOut(true);
        try {
            if (onLogout) {
                await onLogout();
            } else {
                // Logout padrão
                window.location.href = '/logout/';
            }
        } catch (error) {
            console.error('Erro ao fazer logout:', error);
            showNotification('Erro ao sair do sistema. Tente novamente.', 'error');
            setIsLoggingOut(false);
        }
    };

    const confirmLogout = () => {
        setShowConfirm(true);
    };

    const cancelLogout = () => {
        setShowConfirm(false);
    };

    return React.createElement('div', {
        className: 'relative'
    }, [
        // Botão principal
        React.createElement('button', {
            key: 'main-button',
            type: 'button',
            className: `modern-logout-btn group relative inline-flex items-center px-6 py-3 border border-transparent text-sm font-medium rounded-lg text-white bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 transform transition-all duration-200 hover:scale-105 shadow-lg hover:shadow-xl ${className}`,
            onClick: confirmLogout,
            disabled: isLoggingOut,
            'aria-label': 'Sair do sistema'
        }, [
            // Ícone com animação
            React.createElement('div', {
                key: 'icon',
                className: `mr-3 transition-transform duration-300 ${isLoggingOut ? 'animate-pulse' : 'group-hover:translate-x-1'}`
            }, [
                React.createElement('i', {
                    key: 'icon-element',
                    className: 'fas fa-sign-out-alt text-lg'
                })
            ]),
            
            // Texto do botão
            React.createElement('span', {
                key: 'text',
                className: 'font-semibold'
            }, isLoggingOut ? 'Saindo...' : 'Sair do Sistema'),
            
            // Efeito de brilho
            React.createElement('div', {
                key: 'shine',
                className: 'absolute inset-0 rounded-lg bg-gradient-to-r from-transparent via-white to-transparent opacity-0 group-hover:opacity-20 transform -skew-x-12 -translate-x-full group-hover:translate-x-full transition-all duration-700'
            })
        ]),
        
        // Modal de confirmação
        showConfirm && React.createElement('div', {
            key: 'confirm-modal',
            className: 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50',
            onClick: (e) => {
                if (e.target === e.currentTarget) {
                    cancelLogout();
                }
            }
        }, [
            React.createElement('div', {
                key: 'modal-content',
                className: 'bg-white rounded-xl p-6 max-w-sm mx-4 transform transition-all duration-300 scale-100'
            }, [
                // Ícone de aviso
                React.createElement('div', {
                    key: 'warning-icon',
                    className: 'mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-red-100 mb-4'
                }, [
                    React.createElement('i', {
                        key: 'warning-icon-element',
                        className: 'fas fa-exclamation-triangle text-red-600 text-xl'
                    })
                ]),
                
                // Título
                React.createElement('h3', {
                    key: 'title',
                    className: 'text-lg font-medium text-gray-900 text-center mb-2'
                }, 'Confirmar Saída'),
                
                // Mensagem
                React.createElement('p', {
                    key: 'message',
                    className: 'text-sm text-gray-500 text-center mb-6'
                }, 'Tem certeza de que deseja sair do sistema?'),
                
                // Botões de ação
                React.createElement('div', {
                    key: 'actions',
                    className: 'flex space-x-3'
                }, [
                    React.createElement('button', {
                        key: 'cancel',
                        type: 'button',
                        className: 'flex-1 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500 transition-colors duration-200',
                        onClick: cancelLogout
                    }, 'Cancelar'),
                    
                    React.createElement('button', {
                        key: 'confirm',
                        type: 'button',
                        className: 'flex-1 px-4 py-2 text-sm font-medium text-white bg-red-600 border border-transparent rounded-lg hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 transition-colors duration-200',
                        onClick: handleLogout
                    }, 'Sair')
                ])
            ])
        ])
    ]);
};

// Componente combinado para barra de ações
const ActionButtonsBar = ({ 
    onRefresh, 
    onLogout, 
    showRefresh = true, 
    showLogout = true,
    className = '' 
}) => {
    return React.createElement('div', {
        className: `action-buttons-bar flex items-center space-x-4 ${className}`
    }, [
        showRefresh && React.createElement(RefreshButton, {
            key: 'refresh',
            onRefresh: onRefresh,
            className: 'flex-shrink-0'
        }),
        
        showLogout && React.createElement(LogoutButton, {
            key: 'logout',
            onLogout: onLogout,
            className: 'flex-shrink-0'
        })
    ]);
};

// Função utilitária para mostrar notificações
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 z-50 max-w-sm w-full bg-white rounded-lg shadow-lg border-l-4 ${
        type === 'success' ? 'border-green-500' : 
        type === 'error' ? 'border-red-500' : 
        type === 'warning' ? 'border-yellow-500' : 'border-blue-500'
    } transform transition-all duration-300 translate-x-full`;
    
    notification.innerHTML = `
        <div class="p-4">
            <div class="flex items-center">
                <div class="flex-shrink-0">
                    <i class="fas ${
                        type === 'success' ? 'fa-check-circle text-green-500' : 
                        type === 'error' ? 'fa-exclamation-circle text-red-500' : 
                        type === 'warning' ? 'fa-exclamation-triangle text-yellow-500' : 'fa-info-circle text-blue-500'
                    }"></i>
                </div>
                <div class="ml-3 flex-1">
                    <p class="text-sm font-medium text-gray-900">${message}</p>
                </div>
                <div class="ml-4 flex-shrink-0">
                    <button class="notification-close inline-flex text-gray-400 hover:text-gray-600 focus:outline-none">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    // Animar entrada
    setTimeout(() => {
        notification.classList.remove('translate-x-full');
    }, 100);
    
    // Configurar botão de fechar
    const closeBtn = notification.querySelector('.notification-close');
    closeBtn.addEventListener('click', () => {
        notification.classList.add('translate-x-full');
        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, 300);
    });
    
    // Auto-remover após 5 segundos
    setTimeout(() => {
        if (notification.parentNode) {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }
    }, 5000);
}

// Função para inicializar os botões em elementos existentes
function initializeActionButtons() {
    // Substituir botão de atualizar existente
    const existingRefreshBtn = document.querySelector('button[class*="sync-alt"], button[class*="refresh"]');
    if (existingRefreshBtn) {
        const container = document.createElement('div');
        existingRefreshBtn.parentNode.insertBefore(container, existingRefreshBtn);
        existingRefreshBtn.remove();
        
        ReactDOM.render(React.createElement(RefreshButton, {
            onRefresh: async () => {
                // Recarregar dados do dashboard
                if (window.location.pathname === '/') {
                    window.location.reload();
                } else {
                    // Fazer requisição AJAX para atualizar dados
                    try {
                        const response = await fetch(window.location.pathname, {
                            headers: {
                                'X-Requested-With': 'XMLHttpRequest'
                            }
                        });
                        if (response.ok) {
                            const data = await response.text();
                            // Atualizar conteúdo específico se necessário
                            console.log('Dados atualizados');
                        }
                    } catch (error) {
                        console.error('Erro ao atualizar:', error);
                        throw error;
                    }
                }
            }
        }), container);
    }
    
    // Substituir links de logout existentes
    const existingLogoutLinks = document.querySelectorAll('a[href="/logout/"]');
    existingLogoutLinks.forEach(link => {
        const container = document.createElement('div');
        container.className = link.className;
        link.parentNode.insertBefore(container, link);
        link.remove();
        
        ReactDOM.render(React.createElement(LogoutButton, {
            className: 'w-full',
            onLogout: async () => {
                // Fazer logout via AJAX
                try {
                    const response = await fetch('/logout/', {
                        method: 'POST',
                        headers: {
                            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value || '',
                            'Content-Type': 'application/json'
                        }
                    });
                    
                    if (response.ok) {
                        window.location.href = '/login/';
                    } else {
                        throw new Error('Erro no logout');
                    }
                } catch (error) {
                    console.error('Erro no logout:', error);
                    // Fallback para logout tradicional
                    window.location.href = '/logout/';
                }
            }
        }), container);
    });
}

// Exportar componentes para uso global
window.ModernActionButtons = {
    RefreshButton,
    LogoutButton,
    ActionButtonsBar,
    showNotification,
    initializeActionButtons
};

// Auto-inicializar quando o DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeActionButtons);
} else {
    initializeActionButtons();
}