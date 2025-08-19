/**
 * Componente React para botões de ação no header do sistema
 * Versão otimizada para o cabeçalho com design responsivo
 */

const HeaderActionButtons = ({ 
    showRefresh = true, 
    showLogout = true,
    onRefresh,
    onLogout,
    className = '' 
}) => {
    const [isRefreshing, setIsRefreshing] = React.useState(false);
    const [showUserMenu, setShowUserMenu] = React.useState(false);
    const [user, setUser] = React.useState(null);

    React.useEffect(() => {
        // Obter informações do usuário do DOM
        const userButton = document.getElementById('user-menu-button');
        if (userButton) {
            const userInfo = {
                name: userButton.querySelector('span')?.textContent || 'U',
                fullName: document.querySelector('.user-menu-dropdown .font-medium')?.textContent || 'Usuário',
                email: document.querySelector('.user-menu-dropdown .text-gray-500')?.textContent || ''
            };
            setUser(userInfo);
        }
    }, []);

    const handleRefresh = async () => {
        if (isRefreshing) return;
        
        setIsRefreshing(true);
        try {
            if (onRefresh) {
                await onRefresh();
            } else {
                // Refresh padrão
                window.location.reload();
            }
            
            window.ModernActionButtons.showNotification('Dados atualizados com sucesso!', 'success');
        } catch (error) {
            console.error('Erro ao atualizar:', error);
            window.ModernActionButtons.showNotification('Erro ao atualizar dados', 'error');
        } finally {
            setIsRefreshing(false);
        }
    };

    const handleLogout = async () => {
        try {
            if (onLogout) {
                await onLogout();
            } else {
                window.location.href = '/logout/';
            }
        } catch (error) {
            console.error('Erro no logout:', error);
            window.location.href = '/logout/';
        }
    };

    const toggleUserMenu = () => {
        setShowUserMenu(!showUserMenu);
    };

    return React.createElement('div', {
        className: `header-action-buttons flex items-center space-x-3 ${className}`
    }, [
        // Botão de atualizar (versão compacta para header)
        showRefresh && React.createElement('button', {
            key: 'refresh-header',
            type: 'button',
            className: 'header-refresh-btn relative inline-flex items-center p-2 border border-transparent rounded-full text-white bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transform transition-all duration-200 hover:scale-110 shadow-lg hover:shadow-xl',
            onClick: handleRefresh,
            disabled: isRefreshing,
            'aria-label': 'Atualizar dados',
            title: 'Atualizar dados'
        }, [
            React.createElement('i', {
                key: 'refresh-icon',
                className: `fas fa-sync-alt text-sm transition-transform duration-500 ${isRefreshing ? 'animate-spin' : 'hover:rotate-180'}`
            }),
            
            // Indicador de loading
            isRefreshing && React.createElement('div', {
                key: 'loading-indicator',
                className: 'absolute inset-0 rounded-full bg-blue-600 bg-opacity-50 flex items-center justify-center'
            }, [
                React.createElement('div', {
                    key: 'spinner',
                    className: 'w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin'
                })
            ])
        ]),

        // Menu do usuário com botão de logout integrado
        user && React.createElement('div', {
            key: 'user-menu',
            className: 'relative'
        }, [
            // Avatar do usuário
            React.createElement('button', {
                key: 'user-avatar',
                type: 'button',
                className: 'user-avatar-btn flex items-center space-x-3 p-2 rounded-full bg-white bg-opacity-10 hover:bg-opacity-20 transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-white',
                onClick: toggleUserMenu,
                'aria-expanded': showUserMenu,
                'aria-haspopup': true
            }, [
                React.createElement('div', {
                    key: 'avatar',
                    className: 'h-8 w-8 rounded-full bg-gradient-to-r from-purple-500 to-pink-500 flex items-center justify-center shadow-lg'
                }, [
                    React.createElement('span', {
                        key: 'initial',
                        className: 'text-white text-sm font-bold'
                    }, user.name)
                ]),
                
                React.createElement('div', {
                    key: 'user-info',
                    className: 'hidden md:block text-left'
                }, [
                    React.createElement('div', {
                        key: 'name',
                        className: 'text-sm font-medium text-white'
                    }, user.fullName),
                    React.createElement('div', {
                        key: 'email',
                        className: 'text-xs text-gray-200'
                    }, user.email)
                ]),
                
                React.createElement('i', {
                    key: 'chevron',
                    className: `fas fa-chevron-down text-white text-xs transition-transform duration-200 ${showUserMenu ? 'rotate-180' : ''}`
                })
            ]),

            // Dropdown menu
            showUserMenu && React.createElement('div', {
                key: 'dropdown',
                className: 'absolute right-0 mt-2 w-64 bg-white rounded-xl shadow-2xl ring-1 ring-black ring-opacity-5 z-50 transform transition-all duration-200 scale-100 opacity-100',
                style: { transformOrigin: 'top right' }
            }, [
                React.createElement('div', {
                    key: 'dropdown-content',
                    className: 'py-2'
                }, [
                    // Header do usuário
                    React.createElement('div', {
                        key: 'user-header',
                        className: 'px-4 py-3 border-b border-gray-100'
                    }, [
                        React.createElement('div', {
                            key: 'user-details',
                            className: 'flex items-center space-x-3'
                        }, [
                            React.createElement('div', {
                                key: 'avatar-large',
                                className: 'h-10 w-10 rounded-full bg-gradient-to-r from-purple-500 to-pink-500 flex items-center justify-center'
                            }, [
                                React.createElement('span', {
                                    key: 'initial-large',
                                    className: 'text-white font-bold'
                                }, user.name)
                            ]),
                            React.createElement('div', {
                                key: 'user-text'
                            }, [
                                React.createElement('div', {
                                    key: 'full-name',
                                    className: 'font-medium text-gray-900'
                                }, user.fullName),
                                React.createElement('div', {
                                    key: 'email-text',
                                    className: 'text-sm text-gray-500'
                                }, user.email)
                            ])
                        ])
                    ]),

                    // Opções do menu
                    React.createElement('div', {
                        key: 'menu-options',
                        className: 'py-2'
                    }, [
                        React.createElement('a', {
                            key: 'admin-link',
                            href: '/admin/',
                            className: 'flex items-center px-4 py-3 text-sm text-gray-700 hover:bg-gray-50 transition-colors duration-200'
                        }, [
                            React.createElement('i', {
                                key: 'admin-icon',
                                className: 'fas fa-cog mr-3 text-gray-400'
                            }),
                            'Administração'
                        ]),

                        showLogout && React.createElement('button', {
                            key: 'logout-option',
                            type: 'button',
                            className: 'w-full flex items-center px-4 py-3 text-sm text-red-700 hover:bg-red-50 transition-colors duration-200',
                            onClick: handleLogout
                        }, [
                            React.createElement('i', {
                                key: 'logout-icon',
                                className: 'fas fa-sign-out-alt mr-3 text-red-500'
                            }),
                            'Sair do Sistema'
                        ])
                    ])
                ])
            ])
        ])
    ]);
};

// Função para substituir o menu de usuário existente
function replaceUserMenu() {
    const existingUserMenu = document.querySelector('.user-menu-button')?.parentElement;
    if (existingUserMenu) {
        const container = document.createElement('div');
        existingUserMenu.parentNode.insertBefore(container, existingUserMenu);
        existingUserMenu.style.display = 'none'; // Manter para fallback
        
        ReactDOM.render(React.createElement(HeaderActionButtons, {
            onRefresh: async () => {
                // Lógica de refresh específica da página
                const currentPath = window.location.pathname;
                
                if (currentPath === '/') {
                    // Dashboard principal
                    try {
                        const response = await fetch('/api/dashboard/stats/');
                        if (response.ok) {
                            const data = await response.json();
                            // Atualizar estatísticas
                            console.log('Dashboard atualizado');
                        }
                    } catch (error) {
                        window.location.reload();
                    }
                } else {
                    // Outras páginas - reload simples
                    window.location.reload();
                }
            },
            onLogout: async () => {
                try {
                    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
                    const response = await fetch('/logout/', {
                        method: 'POST',
                        headers: {
                            'X-CSRFToken': csrfToken || '',
                            'Content-Type': 'application/x-www-form-urlencoded'
                        }
                    });
                    
                    if (response.ok || response.redirected) {
                        window.location.href = '/login/';
                    } else {
                        throw new Error('Logout failed');
                    }
                } catch (error) {
                    console.error('Erro no logout:', error);
                    window.location.href = '/logout/';
                }
            }
        }), container);
    }
}

// Fechar menu quando clicar fora
document.addEventListener('click', (e) => {
    const userMenus = document.querySelectorAll('.user-avatar-btn, .user-avatar-btn *');
    const dropdowns = document.querySelectorAll('[class*="dropdown"]');
    
    let clickedInside = false;
    userMenus.forEach(menu => {
        if (menu.contains(e.target)) {
            clickedInside = true;
        }
    });
    
    if (!clickedInside) {
        // Fechar todos os menus abertos
        const event = new CustomEvent('closeUserMenus');
        document.dispatchEvent(event);
    }
});

// Exportar para uso global
window.HeaderActionButtons = {
    HeaderActionButtons,
    replaceUserMenu
};

// Auto-inicializar
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', replaceUserMenu);
} else {
    replaceUserMenu();
}