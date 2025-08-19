// Componentes React para a página de login - Versão atualizada

const LoginForm = () => {
    const [username, setUsername] = React.useState('');
    const [password, setPassword] = React.useState('');
    const [showPassword, setShowPassword] = React.useState(false);
    const [focusedField, setFocusedField] = React.useState(null);
    const [isSubmitting, setIsSubmitting] = React.useState(false);
    
    const handleSubmit = (e) => {
        e.preventDefault();
        setIsSubmitting(true);
        // Mantém o comportamento padrão do formulário Django
        document.querySelector('form').submit();
    };
    
    const togglePassword = () => {
        setShowPassword(!showPassword);
        // Atualiza o campo de senha nativo para manter compatibilidade
        const passwordField = document.getElementById('id_password');
        passwordField.type = showPassword ? 'password' : 'text';
        
        const toggleIcon = document.getElementById('toggleIconRegistration');
        toggleIcon.style.opacity = showPassword ? '0.75' : '0.5';
        toggleIcon.title = showPassword ? 'Mostrar senha' : 'Ocultar senha';
    };
    
    const inputContainerStyle = (fieldName) => ({
        position: 'relative',
        transition: 'all 0.3s ease',
        transform: focusedField === fieldName ? 'translateY(-2px)' : 'translateY(0)'
    });
    
    const inputStyle = (fieldName) => ({
        transition: 'all 0.3s ease',
        borderWidth: '2px',
        borderColor: focusedField === fieldName ? '#667eea' : '#e9ecef',
        borderRadius: '15px',
        padding: '0.75rem 1rem',
        boxShadow: focusedField === fieldName ? '0 0 0 0.25rem rgba(102, 126, 234, 0.15)' : 'none',
        backgroundColor: focusedField === fieldName ? 'white' : '#f8f9fa'
    });
    
    return (
        <form method="post" onSubmit={handleSubmit} className="login-form-enhanced">
            {/* Campo CSRF do Django */}
            <input type="hidden" name="csrfmiddlewaretoken" value={document.querySelector('[name=csrfmiddlewaretoken]').value} />
            
            <div className="mb-3" style={{
                ...inputContainerStyle('username'),
                backgroundColor: 'rgba(255, 255, 255, 0.9)',
                padding: '15px',
                borderRadius: '15px',
                boxShadow: '0 4px 8px rgba(0, 0, 0, 0.1)'
            }}>
                <label htmlFor="id_username" className="form-label d-flex align-items-center mb-2">
                    <div style={{
                        width: '28px', 
                        height: '28px', 
                        borderRadius: '50%', 
                        backgroundColor: '#f0f4ff', 
                        display: 'flex', 
                        alignItems: 'center', 
                        justifyContent: 'center',
                        marginRight: '8px'
                    }}>
                        <i className="fas fa-user" style={{color: '#667eea'}}></i>
                    </div>
                    <span>Usuário</span>
                </label>
                <input 
                    type="text" 
                    className="form-control"
                    id="id_username" 
                    name="username" 
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    onFocus={() => setFocusedField('username')}
                    onBlur={() => setFocusedField(null)}
                    placeholder="Digite seu usuário"
                    required 
                    style={inputStyle('username')}
                />
            </div>
            
            <div className="mb-4 position-relative" style={{
                ...inputContainerStyle('password'),
                backgroundColor: 'rgba(255, 255, 255, 0.9)',
                padding: '15px',
                borderRadius: '15px',
                boxShadow: '0 4px 8px rgba(0, 0, 0, 0.1)'
            }}>
                <label htmlFor="id_password" className="form-label d-flex align-items-center mb-2">
                    <div style={{
                        width: '28px', 
                        height: '28px', 
                        borderRadius: '50%', 
                        backgroundColor: '#f0f4ff', 
                        display: 'flex', 
                        alignItems: 'center', 
                        justifyContent: 'center',
                        marginRight: '8px'
                    }}>
                        <i className="fas fa-lock" style={{color: '#667eea'}}></i>
                    </div>
                    <span>Senha</span>
                </label>
                <input 
                    type={showPassword ? 'text' : 'password'} 
                    className="form-control"
                    id="id_password" 
                    name="password" 
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    onFocus={() => setFocusedField('password')}
                    onBlur={() => setFocusedField(null)}
                    placeholder="Digite sua senha"
                    required 
                    style={{
                        ...inputStyle('password'),
                        paddingRight: '50px'
                    }} 
                />
                <button 
                    type="button" 
                    onClick={togglePassword}
                    className="btn position-absolute end-0 translate-middle-y me-3 p-1 border-0 bg-transparent"
                    style={{zIndex: 10, top: '60%'}}
                >
                    <img 
                        src="/static/olhos senha.gif" 
                        alt="Mostrar/Ocultar senha" 
                        className="opacity-75 password-toggle" 
                        style={{width: '24px', height: '24px'}} 
                        id="toggleIconRegistration" 
                    />
                </button>
            </div>
            
            <button 
                type="submit" 
                className="btn btn-primary btn-login w-100"
                disabled={isSubmitting}
                style={{
                    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                    border: 'none',
                    borderRadius: '15px',
                    padding: '0.75rem',
                    fontWeight: '600',
                    fontSize: '1.1rem',
                    letterSpacing: '1px',
                    transition: 'all 0.3s ease',
                    transform: 'scale(1)',
                    boxShadow: '0 4px 6px rgba(50, 50, 93, 0.11), 0 1px 3px rgba(0, 0, 0, 0.08)',
                    marginTop: '10px'
                }}
                onMouseEnter={(e) => {
                    if (!isSubmitting) {
                        e.currentTarget.style.transform = 'translateY(-3px) scale(1.01)';
                        e.currentTarget.style.boxShadow = '0 7px 14px rgba(50, 50, 93, 0.1), 0 3px 6px rgba(0, 0, 0, 0.08)';
                    }
                }}
                onMouseLeave={(e) => {
                    if (!isSubmitting) {
                        e.currentTarget.style.transform = 'scale(1)';
                        e.currentTarget.style.boxShadow = '0 4px 6px rgba(50, 50, 93, 0.11), 0 1px 3px rgba(0, 0, 0, 0.08)';
                    }
                }}
            >
                {isSubmitting ? (
                    <span>
                        <i className="fas fa-spinner fa-spin me-2"></i> Entrando...
                    </span>
                ) : (
                    <span>
                        <i className="fas fa-sign-in-alt me-2"></i> Entrar no Sistema
                    </span>
                )}
            </button>
        </form>
    );
};

const TestUsers = () => {
    const testUsers = [
        { 
            username: 'admin', 
            password: 'admin123', 
            label: 'Administrador', 
            description: 'Acesso completo', 
            icon: 'fa-crown',
            color: '#ffc107',
            bgColor: '#fff8e1'
        },
        { 
            username: 'rh_user', 
            password: 'rh123', 
            label: 'Gestor RH', 
            description: 'Acesso RH', 
            icon: 'fa-user-tie',
            color: '#4caf50',
            bgColor: '#e8f5e9'
        },
        { 
            username: 'funcionario', 
            password: 'func123', 
            label: 'Funcionário', 
            description: 'Acesso básico', 
            icon: 'fa-user',
            color: '#2196f3',
            bgColor: '#e3f2fd'
        }
    ];
    
    return (
        <div className="text-center">
            <h6 style={{
                fontSize: '0.95rem',
                fontWeight: '600',
                color: '#6c757d',
                textTransform: 'uppercase',
                letterSpacing: '1px',
                marginBottom: '15px'
            }}>
                <i className="fas fa-bolt me-2" style={{color: '#667eea'}}></i>
                Usuários de Teste
            </h6>
            <div className="d-flex flex-column gap-2">
                {testUsers.map((user, index) => (
                    <button 
                        key={index}
                        type="button"
                        className="btn d-flex align-items-center"
                        onClick={() => {
                            document.getElementById('id_username').value = user.username;
                            document.getElementById('id_password').value = user.password;
                        }}
                        style={{
                            transition: 'all 0.3s ease',
                            transform: 'scale(1)',
                            border: '2px solid #e9ecef',
                            borderRadius: '15px',
                            padding: '0.75rem 1rem',
                            backgroundColor: 'white',
                            margin: '0 auto',
                            width: '100%',
                            textAlign: 'left'
                        }}
                        onMouseEnter={(e) => {
                            e.currentTarget.style.transform = 'translateY(-2px)';
                            e.currentTarget.style.backgroundColor = user.bgColor;
                            e.currentTarget.style.borderColor = user.color;
                            e.currentTarget.style.boxShadow = '0 4px 6px rgba(50, 50, 93, 0.11), 0 1px 3px rgba(0, 0, 0, 0.08)';
                        }}
                        onMouseLeave={(e) => {
                            e.currentTarget.style.transform = 'scale(1)';
                            e.currentTarget.style.backgroundColor = 'white';
                            e.currentTarget.style.borderColor = '#e9ecef';
                            e.currentTarget.style.boxShadow = 'none';
                        }}
                    >
                        <div style={{
                            width: '40px',
                            height: '40px',
                            borderRadius: '12px',
                            backgroundColor: user.bgColor,
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                            marginRight: '12px'
                        }}>
                            <i className={`fas ${user.icon}`} style={{color: user.color, fontSize: '1.2rem'}}></i>
                        </div>
                        <div className="d-flex flex-column align-items-start flex-grow-1">
                            <span className="fw-bold" style={{color: '#495057'}}>{user.label}</span>
                            <small style={{color: '#6c757d'}}>{user.username} / {user.password}</small>
                        </div>
                        <div className="ms-2">
                            <i className="fas fa-chevron-right" style={{color: '#adb5bd'}}></i>
                        </div>
                    </button>
                ))}
            </div>
            <div className="mt-3" style={{fontSize: '0.8rem', color: '#6c757d'}}>
                <i className="fas fa-info-circle me-1"></i>
                Clique em um usuário para preencher automaticamente
            </div>
        </div>
    );
};

const LoginCard = () => {
    return (
        <div className="login-container">
            {/* Elementos de fundo */}
            <div className="background-shapes">
                <div className="shape shape-1"></div>
                <div className="shape shape-2"></div>
                <div className="shape shape-3"></div>
                <div className="shape shape-4"></div>
            </div>
            
            <div className="login-card" style={{
                borderRadius: '20px',
                border: 'none',
                overflow: 'hidden',
                maxWidth: '450px',
                width: '100%',
                position: 'relative',
                zIndex: 10
            }}>
                {/* Cabeçalho do Card */}
                <div className="login-header" style={{
                    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                    borderBottom: 'none'
                }}>
                    <div className="d-flex justify-content-center align-items-center mb-3">
                        <img 
                            src="/static/RH-19008749.gif" 
                            alt="Logo RH" 
                            style={{
                                width: '60px',
                                height: '60px',
                                borderRadius: '50%',
                                padding: '5px',
                                backgroundColor: 'white',
                                boxShadow: '0 4px 8px rgba(0,0,0,0.1)'
                            }}
                        />
                    </div>
                    <h3 style={{fontSize: '1.8rem', fontWeight: '700'}}>Sistema de Gestão de RH</h3>
                    <p className="mb-2" style={{opacity: '0.9'}}>Faça login para acessar o sistema</p>
                    <div style={{
                        marginTop: '10px', 
                        padding: '8px', 
                        backgroundColor: 'rgba(255,255,255,0.2)', 
                        borderRadius: '8px',
                        boxShadow: '0 4px 8px rgba(0, 0, 0, 0.05)',
                        animation: 'pulse 2s infinite'
                    }}>
                        <span style={{color: '#61dafb', fontWeight: 'bold'}}>
                            <i className="fab fa-react" style={{marginRight: '5px'}}></i>
                            Powered by React
                        </span>
                    </div>
                </div>
                <div className="login-body">
                    {/* Mensagens do Django */}
                    <MessagesComponent />
                    
                    <LoginForm />
                    
                    <hr className="my-4" />
                    
                    <TestUsers />
                    
                    {/* Footer */}
                    <div className="mt-4 text-center">
                        <p style={{fontSize: '0.8rem', color: '#6c757d'}}>
                            <i className="fas fa-shield-alt me-1"></i>
                            Acesso seguro e protegido
                        </p>
                        <p style={{fontSize: '0.75rem', color: '#adb5bd', marginTop: '5px'}}>
                            Sistema de Gestão de RH v2.0.0
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

const MessagesComponent = () => {
    // Obtém as mensagens do Django que já estão no DOM
    const messages = [];
    document.querySelectorAll('.alert').forEach(alert => {
        messages.push({
            text: alert.textContent.trim(),
            tags: alert.classList.contains('alert-error') ? 'error' : 
                  alert.classList.contains('alert-success') ? 'success' : 
                  alert.classList.contains('alert-warning') ? 'warning' : 'info'
        });
    });
    
    if (messages.length === 0) return null;
    
    return (
        <React.Fragment>
            {messages.map((message, index) => (
                <div key={index} className={`alert alert-${message.tags}`}>
                    <i className="fas fa-exclamation-triangle"></i>
                    {message.text}
                </div>
            ))}
        </React.Fragment>
    );
};

// Estilos CSS para a página de login
const LoginStyles = () => {
    return (
        <style jsx="true">{`
            .login-container {
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                position: relative;
                overflow: hidden;
                padding: 20px;
                background: linear-gradient(rgba(0, 0, 0, 0.5), rgba(0, 0, 0, 0.5)), url('http://localhost:8000/static/natureza-morta-de-livros-versus-tecnologia.jpg') no-repeat center center;
                background-size: cover;
                background-attachment: fixed;
            }
            
            .login-container::before {
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0, 0, 0, 0.5);
                z-index: 1;
            }
            
            .login-card {
                background-color: white;
                border-radius: 20px;
                box-shadow: 0 15px 35px rgba(0, 0, 0, 0.3);
                width: 100%;
                max-width: 450px;
                overflow: hidden;
                position: relative;
                z-index: 10;
                backdrop-filter: blur(5px);
                animation: cardFadeIn 0.8s ease-out;
            }
            
            @keyframes cardFadeIn {
                from {
                    opacity: 0;
                    transform: translateY(20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
            
            .login-header {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px 20px;
                text-align: center;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .login-body {
                padding: 30px;
                background-color: rgba(255, 255, 255, 0.95);
            }
            
            .login-form-enhanced {
                position: relative;
                z-index: 20;
            }
            
            .login-form-enhanced .input-container {
                margin-bottom: 20px;
                transition: all 0.3s ease;
            }
            
            .login-form-enhanced .input-container:focus-within {
                transform: translateY(-5px);
                box-shadow: 0 8px 16px rgba(0, 0, 0, 0.2);
            }
            
            .login-form-enhanced .login-button {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                border-radius: 30px;
                padding: 12px 20px;
                font-weight: bold;
                width: 100%;
                margin-top: 15px;
                transition: all 0.3s ease;
                box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
            }
            
            .login-form-enhanced .login-button:hover {
                transform: translateY(-3px);
                box-shadow: 0 7px 20px rgba(0, 0, 0, 0.3);
            }
            
            /* Elementos de fundo */
            .background-shapes {
                position: absolute;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                z-index: 2;
                overflow: hidden;
                pointer-events: none;
            }
            
            .shape {
                position: absolute;
                border-radius: 50%;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                opacity: 0.15;
                mix-blend-mode: overlay;
            }
            
            .shape-1 {
                width: 300px;
                height: 300px;
                top: -150px;
                left: -150px;
                animation: float 8s ease-in-out infinite;
            }
            
            .shape-2 {
                width: 200px;
                height: 200px;
                top: 50%;
                right: -100px;
                animation: float 9s ease-in-out infinite;
            }
            
            .shape-3 {
                width: 150px;
                height: 150px;
                bottom: -75px;
                left: 10%;
                animation: float 7s ease-in-out infinite;
            }
            
            .shape-4 {
                width: 80px;
                height: 80px;
                top: 10%;
                right: 10%;
                animation: float 6s ease-in-out infinite;
            }
            
            @keyframes float {
                0% {
                    transform: translateY(0) rotate(0deg);
                }
                50% {
                    transform: translateY(-20px) rotate(5deg);
                }
                100% {
                    transform: translateY(0) rotate(0deg);
                }
            }
            
            @keyframes pulse {
                0% {
                    opacity: 0.8;
                    transform: scale(1);
                }
                50% {
                    opacity: 1;
                    transform: scale(1.05);
                }
                100% {
                    opacity: 0.8;
                    transform: scale(1);
                }
            }
        `}</style>
    );
};

// Inicialização dos componentes React quando o DOM estiver pronto
document.addEventListener('DOMContentLoaded', function() {
    // Verifica se o React e ReactDOM estão disponíveis
    if (typeof React === 'undefined' || typeof ReactDOM === 'undefined') {
        console.error('React ou ReactDOM não estão carregados. Verifique se os scripts foram incluídos.');
        return;
    }
    
    // Renderiza o componente principal no lugar do formulário original
    const loginCardContainer = document.querySelector('.login-card');
    if (loginCardContainer) {
        // Salva o conteúdo original para caso algo dê errado
        const originalContent = loginCardContainer.innerHTML;
        
        try {
            // Cria um novo elemento para renderizar o React
            const reactContainer = document.createElement('div');
            reactContainer.id = 'react-login-container';
            loginCardContainer.parentNode.replaceChild(reactContainer, loginCardContainer);
            
            // Renderiza o componente React com os estilos
             ReactDOM.render(
                 <div className="login-wrapper">
                     <LoginStyles />
                     <div className="login-container" style={{
                         background: 'linear-gradient(135deg, #6a11cb 0%, #2575fc 100%)',
                         position: 'relative',
                         overflow: 'hidden'
                     }}>
                         <LoginCard />
                     </div>
                 </div>,
                 reactContainer
             );
        } catch (error) {
            console.error('Erro ao renderizar componentes React:', error);
            
            // Restaura o conteúdo original em caso de erro
            const originalContainer = document.createElement('div');
            originalContainer.className = 'login-card';
            originalContainer.innerHTML = originalContent;
            document.getElementById('react-login-container').parentNode.replaceChild(
                originalContainer, 
                document.getElementById('react-login-container')
            );
        }
    }
});