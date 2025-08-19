/**
 * Implementação dos botões de ação para a página principal
 * Botões: "Atualizar Dados" e "Sair do Sistema"
 */

// Definir componentes diretamente
function initializeHeaderButtons() {
    // Verificar se o elemento header-buttons existe
    const headerButtonsContainer = document.getElementById('header-buttons');
    if (!headerButtonsContainer) {
        console.error('Elemento header-buttons não encontrado');
        return;
    }
    
    // Componente para botão de atualizar dados
    const RefreshButton = () => {
        const [isRefreshing, setIsRefreshing] = React.useState(false);
        
        const handleRefresh = async () => {
            if (isRefreshing) return;
            
            setIsRefreshing(true);
            try {
                // Mostrar notificação de carregamento
                showNotification('Atualizando dados...', 'info');
                
                // Recarregar a página após um breve delay para mostrar a animação
                setTimeout(() => {
                    window.location.reload();
                }, 500);
            } catch (error) {
                console.error('Erro ao atualizar dados:', error);
                showNotification('Erro ao atualizar dados', 'error');
            } finally {
                setIsRefreshing(false);
            }
        };
        
        return React.createElement('button', {
            type: 'button',
            className: 'group relative inline-flex items-center px-6 py-3 border border-transparent text-sm font-medium rounded-lg text-white bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transform transition-all duration-200 hover:scale-105 shadow-lg hover:shadow-xl',
            onClick: handleRefresh,
            disabled: isRefreshing,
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
            }, isRefreshing ? 'Atualizando...' : 'Atualizar Dados')
        ]);
    };
    
    // Componente para botão de sair do sistema
    const LogoutButton = () => {
        const [isLoggingOut, setIsLoggingOut] = React.useState(false);
        const [showConfirm, setShowConfirm] = React.useState(false);
        
        const handleLogout = async () => {
            if (isLoggingOut) return;
            
            setIsLoggingOut(true);
            try {
                // Mostrar notificação de carregamento
                showNotification('Saindo do sistema...', 'info');
                
                // Redirecionar para a página de logout
                setTimeout(() => {
                    window.location.href = '/logout/';
                }, 500);
            } catch (error) {
                console.error('Erro ao sair do sistema:', error);
                showNotification('Erro ao sair do sistema', 'error');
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
                className: 'group relative inline-flex items-center px-6 py-3 border border-transparent text-sm font-medium rounded-lg text-white bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 transform transition-all duration-200 hover:scale-105 shadow-lg hover:shadow-xl',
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
                }, isLoggingOut ? 'Saindo...' : 'Sair do Sistema')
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
    
    // Função para mostrar notificações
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
    
    // Componente combinado para barra de ações
    const ActionButtonsBar = () => {
        return React.createElement('div', {
            className: 'action-buttons-bar flex items-center space-x-4 header-main-buttons'
        }, [
            React.createElement(RefreshButton, {
                key: 'refresh'
            }),
            
            React.createElement(LogoutButton, {
                key: 'logout'
            })
        ]);
    };
    
    // Renderizar o componente
    ReactDOM.render(
        React.createElement(ActionButtonsBar),
        headerButtonsContainer
    );
};

// Inicializar quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', initializeHeaderButtons);