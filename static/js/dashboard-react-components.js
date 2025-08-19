/* ===== DASHBOARD REACT COMPONENTS ===== */

// Verificar se React está disponível
if (typeof React === 'undefined') {
    console.error('React não está carregado!');
}

// Main Dashboard App Component
const DashboardApp = ({ initialData }) => {
    const [data, setData] = React.useState(initialData);
    const [loading, setLoading] = React.useState(false);
    const [lastUpdate, setLastUpdate] = React.useState(new Date());

    // Auto-refresh data every 5 minutes
    React.useEffect(() => {
        const interval = setInterval(() => {
            if (navigator.onLine) {
                refreshData();
            }
        }, 300000); // 5 minutes

        return () => clearInterval(interval);
    }, []);

    const refreshData = async () => {
        setLoading(true);
        try {
            const response = await fetch('/api/dashboard/stats/', {
                headers: {
                    'X-CSRFToken': data.csrf_token,
                    'Content-Type': 'application/json',
                }
            });
            
            if (response.ok) {
                const newData = await response.json();
                setData(prevData => ({
                    ...prevData,
                    stats: newData.stats || prevData.stats
                }));
                setLastUpdate(new Date());
            }
        } catch (error) {
            console.error('Failed to refresh data:', error);
        } finally {
            setLoading(false);
        }
    };

    return React.createElement('div', { className: 'fade-in' }, [
        // Dashboard Actions
        React.createElement(DashboardActions, {
            key: 'actions',
            onRefresh: refreshData,
            loading: loading,
            lastUpdate: lastUpdate
        }),
        
        // Stats Grid
        React.createElement(StatsGrid, {
            key: 'stats',
            stats: data.stats,
            urls: data.urls,
            loading: loading
        }),
        
        // Main Content Grid
        React.createElement('div', {
            key: 'main-grid',
            className: 'dashboard-main-grid'
        }, [
            // Left Column - Activities
            React.createElement('div', { key: 'left-col' }, [
                React.createElement(ActivitiesFeed, {
                    key: 'activities',
                    userId: data.user.name
                })
            ]),
            
            // Right Column - Quick Actions, Chart, Notifications
            React.createElement('div', { key: 'right-col' }, [
                React.createElement(QuickActions, {
                    key: 'quick-actions',
                    urls: data.urls
                }),
                React.createElement(AttendanceChart, {
                    key: 'chart'
                }),
                React.createElement(NotificationsList, {
                    key: 'notifications'
                })
            ])
        ])
    ]);
};

// Dashboard Actions Component
const DashboardActions = ({ onRefresh, loading, lastUpdate }) => {
    const formatTime = (date) => {
        return date.toLocaleTimeString('pt-BR', {
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    return React.createElement('div', {
        className: 'flex items-center gap-3 mb-6'
    }, [
        React.createElement('button', {
            key: 'export-btn',
            className: 'inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition-colors',
            onClick: () => {
                // Implement export functionality
                alert('Funcionalidade de exportação em desenvolvimento');
            }
        }, [
            React.createElement('i', {
                key: 'export-icon',
                className: 'fas fa-download mr-2'
            }),
            'Exportar'
        ]),
        
        React.createElement('button', {
            key: 'refresh-btn',
            className: `inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition-colors ${loading ? 'opacity-50 cursor-not-allowed' : ''}`,
            onClick: onRefresh,
            disabled: loading
        }, [
            React.createElement('i', {
                key: 'refresh-icon',
                className: `fas fa-sync-alt mr-2 ${loading ? 'animate-spin' : ''}`
            }),
            loading ? 'Atualizando...' : 'Atualizar'
        ]),
        
        React.createElement('span', {
            key: 'last-update',
            className: 'text-sm text-gray-500 ml-auto'
        }, `Última atualização: ${formatTime(lastUpdate)}`)
    ]);
};

// Stats Grid Component
const StatsGrid = ({ stats, urls, loading }) => {
    const statsConfig = [
        {
            key: 'employees',
            title: 'Total de Funcionários',
            value: stats.total_employees,
            icon: 'fas fa-users',
            color: 'employees',
            link: urls.admissao,
            linkText: 'Ver todos',
            trend: { value: '+5%', direction: 'up' }
        },
        {
            key: 'records',
            title: 'Registros Hoje',
            value: stats.today_records,
            icon: 'fas fa-clock',
            color: 'records',
            link: urls.ponto,
            linkText: 'Ver relatório',
            trend: { value: '+12%', direction: 'up' }
        },
        {
            key: 'vacations',
            title: 'Férias Pendentes',
            value: stats.pending_vacations,
            icon: 'fas fa-umbrella-beach',
            color: 'vacations',
            link: urls.ferias,
            linkText: 'Gerenciar',
            trend: { value: '-3%', direction: 'down' }
        },
        {
            key: 'payroll',
            title: 'Folha do Mês',
            value: stats.payroll_status,
            icon: 'fas fa-dollar-sign',
            color: 'payroll',
            link: urls.folha,
            linkText: 'Processar',
            trend: { value: 'Em dia', direction: 'up' }
        }
    ];

    return React.createElement('div', {
        className: 'dashboard-stats-grid'
    }, statsConfig.map(stat => 
        React.createElement(StatCard, {
            key: stat.key,
            ...stat,
            loading: loading
        })
    ));
};

// Individual Stat Card Component
const StatCard = ({ title, value, icon, color, link, linkText, trend, loading }) => {
    if (loading) {
        return React.createElement('div', {
            className: 'stat-card'
        }, [
            React.createElement('div', {
                key: 'skeleton-header',
                className: 'stat-card-header'
            }, [
                React.createElement('div', {
                    key: 'skeleton-icon',
                    className: 'skeleton',
                    style: { width: '48px', height: '48px', borderRadius: '12px' }
                }),
                React.createElement('div', {
                    key: 'skeleton-trend',
                    className: 'skeleton',
                    style: { width: '60px', height: '20px', borderRadius: '4px' }
                })
            ]),
            React.createElement('div', {
                key: 'skeleton-value',
                className: 'skeleton skeleton-title'
            }),
            React.createElement('div', {
                key: 'skeleton-label',
                className: 'skeleton skeleton-text',
                style: { width: '80%' }
            })
        ]);
    }

    return React.createElement('div', {
        className: 'stat-card scale-in'
    }, [
        React.createElement('div', {
            key: 'header',
            className: 'stat-card-header'
        }, [
            React.createElement('div', {
                key: 'icon',
                className: `stat-card-icon ${color}`
            }, React.createElement('i', {
                className: icon
            })),
            React.createElement('div', {
                key: 'trend',
                className: `stat-card-trend ${trend.direction}`
            }, [
                React.createElement('i', {
                    key: 'trend-icon',
                    className: `fas fa-arrow-${trend.direction === 'up' ? 'up' : 'down'}`
                }),
                trend.value
            ])
        ]),
        
        React.createElement('div', {
            key: 'value',
            className: 'stat-card-value'
        }, value),
        
        React.createElement('div', {
            key: 'label',
            className: 'stat-card-label'
        }, title),
        
        React.createElement('div', {
            key: 'footer',
            className: 'stat-card-footer'
        }, React.createElement('a', {
            href: link,
            className: 'stat-card-link'
        }, linkText))
    ]);
};

// Activities Feed Component
const ActivitiesFeed = ({ userId }) => {
    const [activities, setActivities] = React.useState([]);
    const [loading, setLoading] = React.useState(true);

    React.useEffect(() => {
        // Simulate loading activities
        setTimeout(() => {
            setActivities([
                {
                    id: 1,
                    type: 'info',
                    icon: 'fas fa-user-plus',
                    description: 'Novo funcionário admitido',
                    target: 'João Silva',
                    time: '2 horas atrás'
                },
                {
                    id: 2,
                    type: 'success',
                    icon: 'fas fa-check-circle',
                    description: 'Folha de pagamento processada',
                    target: 'Dezembro 2024',
                    time: '4 horas atrás'
                },
                {
                    id: 3,
                    type: 'warning',
                    icon: 'fas fa-exclamation-triangle',
                    description: 'Férias pendentes de aprovação',
                    target: '3 solicitações',
                    time: '1 dia atrás'
                },
                {
                    id: 4,
                    type: 'info',
                    icon: 'fas fa-clock',
                    description: 'Relatório de ponto gerado',
                    target: 'Semana 50',
                    time: '2 dias atrás'
                }
            ]);
            setLoading(false);
        }, 1000);
    }, []);

    return React.createElement('div', {
        className: 'activities-container slide-up'
    }, [
        React.createElement('div', {
            key: 'header',
            className: 'activities-header'
        }, React.createElement('h3', {
            className: 'activities-title'
        }, [
            React.createElement('i', {
                key: 'icon',
                className: 'fas fa-history'
            }),
            'Atividades Recentes'
        ])),
        
        React.createElement('div', {
            key: 'content',
            className: 'activities-content'
        }, loading ? 
            // Loading skeleton
            Array.from({ length: 4 }, (_, i) => 
                React.createElement('div', {
                    key: `skeleton-${i}`,
                    className: 'activity-item'
                }, [
                    React.createElement('div', {
                        key: 'skeleton-icon',
                        className: 'skeleton',
                        style: { width: '40px', height: '40px', borderRadius: '50%' }
                    }),
                    React.createElement('div', {
                        key: 'skeleton-content',
                        style: { flex: 1 }
                    }, [
                        React.createElement('div', {
                            key: 'skeleton-text1',
                            className: 'skeleton skeleton-text'
                        }),
                        React.createElement('div', {
                            key: 'skeleton-text2',
                            className: 'skeleton skeleton-text',
                            style: { width: '60%' }
                        })
                    ])
                ])
            ) :
            activities.length > 0 ? 
                activities.map(activity => 
                    React.createElement(ActivityItem, {
                        key: activity.id,
                        ...activity
                    })
                ) :
                React.createElement('div', {
                    className: 'empty-state'
                }, [
                    React.createElement('i', {
                        key: 'empty-icon',
                        className: 'fas fa-inbox empty-state-icon'
                    }),
                    React.createElement('p', {
                        key: 'empty-text',
                        className: 'empty-state-title'
                    }, 'Nenhuma atividade recente')
                ])
        )
    ]);
};

// Individual Activity Item Component
const ActivityItem = ({ type, icon, description, target, time }) => {
    return React.createElement('div', {
        className: 'activity-item'
    }, [
        React.createElement('div', {
            key: 'icon',
            className: `activity-icon ${type}`
        }, React.createElement('i', {
            className: icon
        })),
        
        React.createElement('div', {
            key: 'content',
            className: 'activity-content'
        }, [
            React.createElement('p', {
                key: 'description',
                className: 'activity-description'
            }, `${description}: ${target}`),
            React.createElement('p', {
                key: 'time',
                className: 'activity-time'
            }, time)
        ])
    ]);
};

// Quick Actions Component
const QuickActions = ({ urls }) => {
    const actions = [
        {
            title: 'Nova Admissão',
            icon: 'fas fa-user-plus',
            color: '#3b82f6',
            url: urls.admissao
        },
        {
            title: 'Registrar Ponto',
            icon: 'fas fa-clock',
            color: '#10b981',
            url: urls.ponto
        },
        {
            title: 'Solicitar Férias',
            icon: 'fas fa-umbrella-beach',
            color: '#f59e0b',
            url: urls.ferias
        },
        {
            title: 'Processar Folha',
            icon: 'fas fa-dollar-sign',
            color: '#8b5cf6',
            url: urls.folha
        },
        {
            title: 'Ver Relatórios',
            icon: 'fas fa-chart-bar',
            color: '#ef4444',
            url: urls.relatorios
        }
    ];

    return React.createElement('div', {
        className: 'quick-actions-container slide-up'
    }, [
        React.createElement('h3', {
            key: 'title',
            className: 'quick-actions-title'
        }, [
            React.createElement('i', {
                key: 'icon',
                className: 'fas fa-bolt'
            }),
            'Ações Rápidas'
        ]),
        
        React.createElement('div', {
            key: 'actions',
            className: 'quick-actions-list'
        }, actions.map((action, index) => 
            React.createElement('a', {
                key: index,
                href: action.url,
                className: 'quick-action-item'
            }, [
                React.createElement('div', {
                    key: 'icon',
                    className: 'quick-action-icon',
                    style: { backgroundColor: action.color }
                }, React.createElement('i', {
                    className: action.icon
                })),
                React.createElement('span', {
                    key: 'text',
                    className: 'quick-action-text'
                }, action.title)
            ])
        ))
    ]);
};

// Attendance Chart Component
const AttendanceChart = () => {
    const chartRef = React.useRef(null);
    const [chart, setChart] = React.useState(null);

    React.useEffect(() => {
        if (chartRef.current && window.Chart) {
            const ctx = chartRef.current.getContext('2d');
            
            const newChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'],
                    datasets: [{
                        label: 'Frequência (%)',
                        data: [85, 92, 88, 95, 90, 87, 93],
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 100,
                            ticks: {
                                callback: function(value) {
                                    return value + '%';
                                }
                            }
                        }
                    }
                }
            });
            
            setChart(newChart);
            
            return () => {
                newChart.destroy();
            };
        }
    }, []);

    return React.createElement('div', {
        className: 'chart-container slide-up'
    }, [
        React.createElement('h3', {
            key: 'title',
            className: 'chart-title'
        }, [
            React.createElement('i', {
                key: 'icon',
                className: 'fas fa-chart-line'
            }),
            'Frequência Semanal'
        ]),
        
        React.createElement('canvas', {
            key: 'canvas',
            ref: chartRef,
            className: 'chart-canvas'
        }),
        
        React.createElement('div', {
            key: 'footer',
            className: 'text-center mt-4'
        }, React.createElement('p', {
            className: 'text-sm text-gray-500'
        }, 'Média da semana: ', React.createElement('span', {
            className: 'font-medium text-gray-900'
        }, '90%')))
    ]);
};

// Notifications List Component
const NotificationsList = () => {
    const [notifications, setNotifications] = React.useState([]);
    const [loading, setLoading] = React.useState(true);

    React.useEffect(() => {
        // Simulate loading notifications
        setTimeout(() => {
            setNotifications([
                {
                    id: 1,
                    type: 'warning',
                    title: 'Férias Vencendo',
                    message: '3 funcionários com férias vencendo em 30 dias',
                    time: '1 hora atrás'
                },
                {
                    id: 2,
                    type: 'info',
                    title: 'Backup Realizado',
                    message: 'Backup automático dos dados concluído com sucesso',
                    time: '3 horas atrás'
                },
                {
                    id: 3,
                    type: 'success',
                    title: 'Sistema Atualizado',
                    message: 'Nova versão do sistema instalada',
                    time: '1 dia atrás'
                }
            ]);
            setLoading(false);
        }, 1200);
    }, []);

    return React.createElement('div', {
        className: 'notifications-container slide-up'
    }, [
        React.createElement('div', {
            key: 'header',
            className: 'flex items-center justify-between mb-4'
        }, [
            React.createElement('h3', {
                key: 'title',
                className: 'notifications-title'
            }, [
                React.createElement('i', {
                    key: 'icon',
                    className: 'fas fa-bell'
                }),
                'Notificações'
            ]),
            notifications.length > 0 && React.createElement('span', {
                key: 'badge',
                className: 'notification-badge'
            }, notifications.length)
        ]),
        
        React.createElement('div', {
            key: 'content',
            className: 'notifications-content'
        }, loading ?
            // Loading skeleton
            Array.from({ length: 3 }, (_, i) => 
                React.createElement('div', {
                    key: `skeleton-${i}`,
                    className: 'skeleton',
                    style: { 
                        height: '80px', 
                        borderRadius: '8px', 
                        marginBottom: '0.5rem' 
                    }
                })
            ) :
            notifications.length > 0 ?
                notifications.map(notification => 
                    React.createElement(NotificationItem, {
                        key: notification.id,
                        ...notification
                    })
                ) :
                React.createElement('div', {
                    className: 'empty-state'
                }, [
                    React.createElement('i', {
                        key: 'empty-icon',
                        className: 'fas fa-check-circle empty-state-icon'
                    }),
                    React.createElement('p', {
                        key: 'empty-text',
                        className: 'empty-state-title'
                    }, 'Nenhuma notificação')
                ])
        )
    ]);
};

// Individual Notification Item Component
const NotificationItem = ({ type, title, message, time }) => {
    return React.createElement('div', {
        className: `notification-item ${type}`
    }, [
        React.createElement('div', {
            key: 'title',
            className: 'notification-title'
        }, title),
        React.createElement('div', {
            key: 'message',
            className: 'notification-message'
        }, message),
        React.createElement('div', {
            key: 'time',
            className: 'notification-time'
        }, time)
    ]);
};