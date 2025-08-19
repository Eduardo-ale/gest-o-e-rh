// JavaScript moderno para o formulário de admissão

document.addEventListener('DOMContentLoaded', function() {
    // Configurações
    const config = {
        animationDuration: 300,
        validationDelay: 500,
        progressUpdateInterval: 100
    };
    
    // Elementos do DOM
    const form = document.querySelector('form');
    const progressBar = document.querySelector('.form-progress-bar');
    const sections = document.querySelectorAll('.form-section');
    const inputs = document.querySelectorAll('.form-input, .form-select, .form-textarea');
    const submitBtn = document.querySelector('.form-btn-submit');
    
    // Inicialização
    init();
    
    function init() {
        setupProgressBar();
        setupFieldValidation();
        setupMasks();
        setupFormSubmission();
        setupAnimations();
        setupTooltips();
        setupAutoSave();
    }
    
    // Barra de progresso
    function setupProgressBar() {
        if (!progressBar) return;
        
        function updateProgress() {
            const totalFields = inputs.length;
            const filledFields = Array.from(inputs).filter(input => {
                return input.value.trim() !== '';
            }).length;
            
            const progress = (filledFields / totalFields) * 100;
            progressBar.style.width = `${progress}%`;
        }
        
        inputs.forEach(input => {
            input.addEventListener('input', updateProgress);
            input.addEventListener('change', updateProgress);
        });
        
        // Atualização inicial
        updateProgress();
    }
    
    // Validação de campos
    function setupFieldValidation() {
        inputs.forEach(input => {
            const field = input.closest('.form-field');
            let validationTimeout;
            
            input.addEventListener('input', function() {
                clearTimeout(validationTimeout);
                validationTimeout = setTimeout(() => {
                    validateField(input, field);
                }, config.validationDelay);
            });
            
            input.addEventListener('blur', function() {
                validateField(input, field);
            });
        });
    }
    
    function validateField(input, field) {
        const value = input.value.trim();
        const isRequired = input.hasAttribute('required');
        const type = input.type;
        const name = input.name;
        
        // Remover classes anteriores
        field.classList.remove('valid', 'error');
        input.classList.remove('error');
        
        // Validações específicas
        let isValid = true;
        let errorMessage = '';
        
        if (isRequired && !value) {
            isValid = false;
            errorMessage = 'Este campo é obrigatório';
        } else if (value) {
            switch (type) {
                case 'email':
                    isValid = validateEmail(value);
                    errorMessage = 'E-mail inválido';
                    break;
                case 'tel':
                    isValid = validatePhone(value);
                    errorMessage = 'Telefone inválido';
                    break;
                case 'number':
                    isValid = parseFloat(value) > 0;
                    errorMessage = 'Valor deve ser maior que zero';
                    break;
            }
            
            // Validações por nome do campo
            switch (name) {
                case 'cpf':
                    isValid = validateCPF(value);
                    errorMessage = 'CPF inválido';
                    break;
                case 'pis':
                    isValid = validatePIS(value);
                    errorMessage = 'PIS inválido';
                    break;
                case 'address_zip_code':
                    isValid = validateCEP(value);
                    errorMessage = 'CEP inválido';
                    break;
            }
        }
        
        // Aplicar resultado da validação
        if (isValid && value) {
            field.classList.add('valid');
            removeErrorMessage(field);
        } else if (!isValid) {
            field.classList.add('error');
            input.classList.add('error');
            showErrorMessage(field, errorMessage);
        }
        
        return isValid;
    }
    
    // Funções de validação
    function validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
    
    function validatePhone(phone) {
        const cleaned = phone.replace(/\D/g, '');
        return cleaned.length >= 10 && cleaned.length <= 11;
    }
    
    function validateCPF(cpf) {
        const cleaned = cpf.replace(/\D/g, '');
        if (cleaned.length !== 11) return false;
        
        // Verificar se todos os dígitos são iguais
        if (/^(\d)\1{10}$/.test(cleaned)) return false;
        
        // Validar dígitos verificadores
        let sum = 0;
        for (let i = 0; i < 9; i++) {
            sum += parseInt(cleaned.charAt(i)) * (10 - i);
        }
        let remainder = (sum * 10) % 11;
        if (remainder === 10 || remainder === 11) remainder = 0;
        if (remainder !== parseInt(cleaned.charAt(9))) return false;
        
        sum = 0;
        for (let i = 0; i < 10; i++) {
            sum += parseInt(cleaned.charAt(i)) * (11 - i);
        }
        remainder = (sum * 10) % 11;
        if (remainder === 10 || remainder === 11) remainder = 0;
        return remainder === parseInt(cleaned.charAt(10));
    }
    
    function validatePIS(pis) {
        const cleaned = pis.replace(/\D/g, '');
        return cleaned.length === 11;
    }
    
    function validateCEP(cep) {
        const cleaned = cep.replace(/\D/g, '');
        return cleaned.length === 8;
    }
    
    // Mensagens de erro
    function showErrorMessage(field, message) {
        removeErrorMessage(field);
        
        const errorDiv = document.createElement('div');
        errorDiv.className = 'form-error-message';
        errorDiv.style.cssText = `
            color: #ef4444;
            font-size: 0.75rem;
            margin-top: 0.25rem;
            animation: fadeInUp 0.3s ease;
        `;
        errorDiv.textContent = message;
        
        field.appendChild(errorDiv);
    }
    
    function removeErrorMessage(field) {
        const existingError = field.querySelector('.form-error-message');
        if (existingError) {
            existingError.remove();
        }
    }
    
    // Máscaras de entrada
    function setupMasks() {
        const masks = {
            cpf: '000.000.000-00',
            pis: '000.00000.00-0',
            phone: ['(00) 0000-0000', '(00) 00000-0000'],
            address_zip_code: '00000-000'
        };
        
        Object.keys(masks).forEach(fieldName => {
            const field = document.querySelector(`[name="${fieldName}"]`);
            if (field) {
                field.addEventListener('input', function(e) {
                    applyMask(e.target, masks[fieldName]);
                });
            }
        });
    }
    
    function applyMask(input, mask) {
        const value = input.value.replace(/\D/g, '');
        let maskedValue = '';
        
        if (Array.isArray(mask)) {
            // Máscara dinâmica (telefone)
            const selectedMask = value.length <= 10 ? mask[0] : mask[1];
            maskedValue = applyStaticMask(value, selectedMask);
        } else {
            // Máscara estática
            maskedValue = applyStaticMask(value, mask);
        }
        
        input.value = maskedValue;
    }
    
    function applyStaticMask(value, mask) {
        let maskedValue = '';
        let valueIndex = 0;
        
        for (let i = 0; i < mask.length && valueIndex < value.length; i++) {
            if (mask[i] === '0') {
                maskedValue += value[valueIndex];
                valueIndex++;
            } else {
                maskedValue += mask[i];
            }
        }
        
        return maskedValue;
    }
    
    // Submissão do formulário
    function setupFormSubmission() {
        if (!form) return;
        
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Validar todos os campos
            let isFormValid = true;
            inputs.forEach(input => {
                const field = input.closest('.form-field');
                if (!validateField(input, field)) {
                    isFormValid = false;
                }
            });
            
            if (!isFormValid) {
                showFormError('Por favor, corrija os erros antes de continuar.');
                scrollToFirstError();
                return;
            }
            
            // Mostrar loading
            showFormLoading();
            
            // Simular envio (substituir pela lógica real)
            setTimeout(() => {
                // Enviar formulário real
                form.submit();
            }, 1000);
        });
    }
    
    function showFormLoading() {
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Criando Processo...';
            submitBtn.classList.add('form-loading');
        }
    }
    
    function showFormError(message) {
        // Remover erro anterior
        const existingError = document.querySelector('.form-global-error');
        if (existingError) {
            existingError.remove();
        }
        
        // Criar novo erro
        const errorDiv = document.createElement('div');
        errorDiv.className = 'form-global-error';
        errorDiv.style.cssText = `
            background: #fef2f2;
            border: 1px solid #fecaca;
            color: #dc2626;
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
            animation: fadeInUp 0.3s ease;
        `;
        errorDiv.innerHTML = `<i class="fas fa-exclamation-triangle mr-2"></i>${message}`;
        
        form.insertBefore(errorDiv, form.firstChild);
        
        // Remover após 5 segundos
        setTimeout(() => {
            if (errorDiv.parentNode) {
                errorDiv.remove();
            }
        }, 5000);
    }
    
    function scrollToFirstError() {
        const firstError = document.querySelector('.form-field.error');
        if (firstError) {
            firstError.scrollIntoView({
                behavior: 'smooth',
                block: 'center'
            });
        }
    }
    
    // Animações
    function setupAnimations() {
        // Intersection Observer para animações
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        }, {
            threshold: 0.1,
            rootMargin: '0px 0px -50px 0px'
        });
        
        sections.forEach(section => {
            section.style.opacity = '0';
            section.style.transform = 'translateY(30px)';
            section.style.transition = 'all 0.6s cubic-bezier(0.4, 0, 0.2, 1)';
            observer.observe(section);
        });
    }
    
    // Tooltips
    function setupTooltips() {
        const tooltips = document.querySelectorAll('.form-tooltip');
        
        tooltips.forEach(tooltip => {
            tooltip.addEventListener('mouseenter', function() {
                this.style.transform = 'scale(1.1)';
            });
            
            tooltip.addEventListener('mouseleave', function() {
                this.style.transform = 'scale(1)';
            });
        });
    }
    
    // Auto-save (salvar no localStorage)
    function setupAutoSave() {
        const formId = 'admissao-form-data';
        
        // Carregar dados salvos
        const savedData = localStorage.getItem(formId);
        if (savedData) {
            try {
                const data = JSON.parse(savedData);
                Object.keys(data).forEach(key => {
                    const field = document.querySelector(`[name="${key}"]`);
                    if (field && data[key]) {
                        field.value = data[key];
                    }
                });
            } catch (e) {
                console.warn('Erro ao carregar dados salvos:', e);
            }
        }
        
        // Salvar dados automaticamente
        let saveTimeout;
        inputs.forEach(input => {
            input.addEventListener('input', function() {
                clearTimeout(saveTimeout);
                saveTimeout = setTimeout(() => {
                    saveFormData(formId);
                }, 1000);
            });
        });
        
        // Limpar dados ao enviar
        form.addEventListener('submit', function() {
            localStorage.removeItem(formId);
        });
    }
    
    function saveFormData(formId) {
        const data = {};
        inputs.forEach(input => {
            if (input.value.trim()) {
                data[input.name] = input.value;
            }
        });
        
        try {
            localStorage.setItem(formId, JSON.stringify(data));
        } catch (e) {
            console.warn('Erro ao salvar dados:', e);
        }
    }
    
    // Busca de CEP
    function setupCEPLookup() {
        const cepField = document.querySelector('[name="address_zip_code"]');
        if (!cepField) return;
        
        cepField.addEventListener('blur', function() {
            const cep = this.value.replace(/\D/g, '');
            if (cep.length === 8) {
                lookupCEP(cep);
            }
        });
    }
    
    function lookupCEP(cep) {
        const fields = {
            street: document.querySelector('[name="address_street"]'),
            neighborhood: document.querySelector('[name="address_neighborhood"]'),
            city: document.querySelector('[name="address_city"]'),
            state: document.querySelector('[name="address_state"]')
        };
        
        // Mostrar loading
        Object.values(fields).forEach(field => {
            if (field) field.classList.add('form-loading');
        });
        
        fetch(`https://viacep.com.br/ws/${cep}/json/`)
            .then(response => response.json())
            .then(data => {
                if (!data.erro) {
                    if (fields.street) fields.street.value = data.logradouro || '';
                    if (fields.neighborhood) fields.neighborhood.value = data.bairro || '';
                    if (fields.city) fields.city.value = data.localidade || '';
                    if (fields.state) fields.state.value = data.uf || '';
                }
            })
            .catch(error => {
                console.warn('Erro ao buscar CEP:', error);
            })
            .finally(() => {
                // Remover loading
                Object.values(fields).forEach(field => {
                    if (field) field.classList.remove('form-loading');
                });
            });
    }
    
    // Inicializar busca de CEP
    setupCEPLookup();
    
    // Configurar botão voltar moderno
    setupModernBackButton();
    
    // Função para configurar o botão voltar moderno
    function setupModernBackButton() {
        const backButton = document.querySelector('.modern-back-button');
        if (!backButton) return;
        
        // Adicionar efeito de ripple
        backButton.addEventListener('click', function(e) {
            // Criar efeito ripple
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.cssText = `
                position: absolute;
                width: ${size}px;
                height: ${size}px;
                left: ${x}px;
                top: ${y}px;
                border-radius: 50%;
                background: rgba(16, 185, 129, 0.3);
                transform: scale(0);
                animation: ripple-animation 0.6s linear;
                pointer-events: none;
                z-index: 1;
            `;
            
            this.style.position = 'relative';
            this.style.overflow = 'hidden';
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
        
        // Adicionar efeito de loading ao clicar
        backButton.addEventListener('click', function(e) {
            const greenDiv = this.querySelector('.bg-green-400');
            const text = this.querySelector('p');
            
            if (greenDiv && text) {
                // Mostrar loading temporariamente
                text.textContent = 'VOLTANDO...';
                greenDiv.style.width = 'calc(100% - 0.5rem)';
                
                // Simular delay de navegação
                setTimeout(() => {
                    // A navegação real acontecerá
                }, 300);
            }
        });
        
        // Adicionar efeito de hover melhorado
        backButton.addEventListener('mouseenter', function() {
            const svg = this.querySelector('svg');
            if (svg) {
                svg.style.transform = 'scale(1.1) translateX(-2px)';
            }
        });
        
        backButton.addEventListener('mouseleave', function() {
            const svg = this.querySelector('svg');
            if (svg) {
                svg.style.transform = 'scale(1) translateX(0)';
            }
        });
    }
    
    // Atalhos de teclado
    document.addEventListener('keydown', function(e) {
        // Ctrl + S para salvar
        if (e.ctrlKey && e.key === 's') {
            e.preventDefault();
            if (form) {
                form.dispatchEvent(new Event('submit'));
            }
        }
        
        // Esc para cancelar
        if (e.key === 'Escape') {
            const cancelBtn = document.querySelector('.form-btn-cancel') || document.querySelector('.modern-back-button');
            if (cancelBtn) {
                cancelBtn.click();
            }
        }
    });
});

// CSS adicional para animações
const formStyles = `
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .form-loading {
        position: relative;
        pointer-events: none;
    }
    
    .form-loading::after {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(255, 255, 255, 0.8);
        border-radius: inherit;
        z-index: 1;
    }
    
    .form-error-message {
        animation: fadeInUp 0.3s ease;
    }
    
    .form-global-error {
        animation: fadeInUp 0.3s ease;
    }
`;

// Adicionar estilos ao documento
const styleSheet = document.createElement('style');
styleSheet.textContent = formStyles;
document.head.appendChild(styleSheet);