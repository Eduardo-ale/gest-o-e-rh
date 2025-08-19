/**
 * Utilitários para Teste de Responsividade
 * Sistema de RH
 */

class ResponsiveTest {
    constructor() {
        this.breakpoints = {
            mobile: 375,
            mobileLarge: 425,
            tablet: 768,
            laptop: 1024,
            laptopLarge: 1440,
            desktop: 2560
        };
        
        this.currentBreakpoint = this.getCurrentBreakpoint();
        this.init();
    }

    init() {
        this.createTestControls();
        this.setupResizeListener();
        this.runInitialTests();
    }

    getCurrentBreakpoint() {
        const width = window.innerWidth;
        
        if (width <= this.breakpoints.mobile) return 'mobile';
        if (width <= this.breakpoints.mobileLarge) return 'mobileLarge';
        if (width <= this.breakpoints.tablet) return 'tablet';
        if (width <= this.breakpoints.laptop) return 'laptop';
        if (width <= this.breakpoints.laptopLarge) return 'laptopLarge';
        return 'desktop';
    }

    createTestControls() {
        // Criar painel de controle de teste
        const controlPanel = document.createElement('div');
        controlPanel.id = 'responsive-test-panel';
        controlPanel.className = 'fixed top-4 right-4 bg-white shadow-lg rounded-lg p-4 z-50 max-w-sm';
        controlPanel.style.display = 'none';
        
        controlPanel.innerHTML = `
            <div class="flex items-center justify-between mb-4">
                <h3 class="font-semibold text-gray-900">Teste Responsivo</h3>
                <button id="close-test-panel" class="text-gray-400 hover:text-gray-600">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            
            <div class="space-y-3">
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Breakpoint Atual</label>
                    <div id="current-breakpoint" class="text-sm text-primary-600 font-medium">${this.currentBreakpoint}</div>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Dimensões</label>
                    <div id="current-dimensions" class="text-sm text-gray-600">${window.innerWidth} x ${window.innerHeight}</div>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700 mb-1">Simular Dispositivo</label>
                    <select id="device-simulator" class="w-full text-sm border border-gray-300 rounded px-2 py-1">
                        <option value="">Tamanho atual</option>
                        <option value="375,667">iPhone X/11/12</option>
                        <option value="414,896">iPhone 11 Pro Max</option>
                        <option value="360,640">Samsung Galaxy S10</option>
                        <option value="768,1024">iPad</option>
                        <option value="1024,768">iPad Landscape</option>
                        <option value="1366,768">Laptop</option>
                        <option value="1920,1080">Desktop</option>
                    </select>
                </div>
                
                <div>
                    <button id="run-tests" class="w-full bg-primary-600 text-white px-3 py-2 rounded text-sm hover:bg-primary-700">
                        Executar Testes
                    </button>
                </div>
                
                <div id="test-results" class="text-xs text-gray-600 max-h-32 overflow-y-auto"></div>
            </div>
        `;
        
        document.body.appendChild(controlPanel);
        
        // Criar botão para abrir painel
        const toggleButton = document.createElement('button');
        toggleButton.id = 'toggle-test-panel';
        toggleButton.className = 'fixed bottom-4 right-4 bg-primary-600 text-white p-3 rounded-full shadow-lg hover:bg-primary-700 z-40';
        toggleButton.innerHTML = '<i class="fas fa-mobile-alt"></i>';
        toggleButton.title = 'Teste de Responsividade';
        
        document.body.appendChild(toggleButton);
        
        this.setupControlEvents();
    }

    setupControlEvents() {
        const panel = document.getElementById('responsive-test-panel');
        const toggleButton = document.getElementById('toggle-test-panel');
        const closeButton = document.getElementById('close-test-panel');
        const deviceSimulator = document.getElementById('device-simulator');
        const runTestsButton = document.getElementById('run-tests');
        
        toggleButton.addEventListener('click', () => {
            panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
        });
        
        closeButton.addEventListener('click', () => {
            panel.style.display = 'none';
        });
        
        deviceSimulator.addEventListener('change', (e) => {
            if (e.target.value) {
                const [width, height] = e.target.value.split(',').map(Number);
                this.simulateDevice(width, height);
            } else {
                this.resetSimulation();
            }
        });
        
        runTestsButton.addEventListener('click', () => {
            this.runAllTests();
        });
    }

    simulateDevice(width, height) {
        // Simular dimensões do dispositivo
        const viewport = document.querySelector('meta[name="viewport"]');
        if (viewport) {
            viewport.setAttribute('content', `width=${width}, initial-scale=1.0`);
        }
        
        // Aplicar estilos de simulação
        document.body.style.maxWidth = `${width}px`;
        document.body.style.margin = '0 auto';
        document.body.style.border = '2px solid #333';
        document.body.style.borderRadius = '10px';
        document.body.style.overflow = 'hidden';
        
        this.updateCurrentInfo();
        this.showMessage(`Simulando dispositivo: ${width}x${height}px`);
    }

    resetSimulation() {
        document.body.style.maxWidth = '';
        document.body.style.margin = '';
        document.body.style.border = '';
        document.body.style.borderRadius = '';
        document.body.style.overflow = '';
        
        const viewport = document.querySelector('meta[name="viewport"]');
        if (viewport) {
            viewport.setAttribute('content', 'width=device-width, initial-scale=1.0');
        }
        
        this.updateCurrentInfo();
        this.showMessage('Simulação resetada');
    }

    setupResizeListener() {
        let resizeTimeout;
        
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(() => {
                const newBreakpoint = this.getCurrentBreakpoint();
                
                if (newBreakpoint !== this.currentBreakpoint) {
                    this.currentBreakpoint = newBreakpoint;
                    this.onBreakpointChange(newBreakpoint);
                }
                
                this.updateCurrentInfo();
            }, 250);
        });
    }

    onBreakpointChange(newBreakpoint) {
        console.log(`Breakpoint changed to: ${newBreakpoint}`);
        this.showMessage(`Breakpoint alterado para: ${newBreakpoint}`);
        
        // Executar testes específicos do breakpoint
        this.runBreakpointTests(newBreakpoint);
    }

    updateCurrentInfo() {
        const breakpointElement = document.getElementById('current-breakpoint');
        const dimensionsElement = document.getElementById('current-dimensions');
        
        if (breakpointElement) {
            breakpointElement.textContent = this.getCurrentBreakpoint();
        }
        
        if (dimensionsElement) {
            dimensionsElement.textContent = `${window.innerWidth} x ${window.innerHeight}`;
        }
    }

    runInitialTests() {
        this.runBreakpointTests(this.currentBreakpoint);
    }

    runBreakpointTests(breakpoint) {
        const tests = [];
        
        // Testes gerais
        tests.push(this.testViewportMeta());
        tests.push(this.testTouchTargets());
        tests.push(this.testTextReadability());
        tests.push(this.testImageResponsiveness());
        tests.push(this.testNavigationUsability());
        
        // Testes específicos por breakpoint
        switch (breakpoint) {
            case 'mobile':
            case 'mobileLarge':
                tests.push(this.testMobileNavigation());
                tests.push(this.testMobileFormUsability());
                tests.push(this.testMobileTableHandling());
                break;
                
            case 'tablet':
                tests.push(this.testTabletLayout());
                tests.push(this.testTabletNavigation());
                break;
                
            case 'laptop':
            case 'laptopLarge':
            case 'desktop':
                tests.push(this.testDesktopLayout());
                tests.push(this.testDesktopNavigation());
                break;
        }
        
        return tests;
    }

    runAllTests() {
        const results = this.runBreakpointTests(this.currentBreakpoint);
        this.displayTestResults(results);
    }

    displayTestResults(results) {
        const resultsContainer = document.getElementById('test-results');
        if (!resultsContainer) return;
        
        const passed = results.filter(r => r.passed).length;
        const total = results.length;
        
        let html = `<div class="mb-2 font-medium ${passed === total ? 'text-green-600' : 'text-yellow-600'}">`;
        html += `Testes: ${passed}/${total} aprovados</div>`;
        
        results.forEach(result => {
            const icon = result.passed ? '✓' : '✗';
            const color = result.passed ? 'text-green-600' : 'text-red-600';
            html += `<div class="${color}">${icon} ${result.name}</div>`;
            
            if (!result.passed && result.message) {
                html += `<div class="text-gray-500 ml-4 text-xs">${result.message}</div>`;
            }
        });
        
        resultsContainer.innerHTML = html;
    }

    // Testes específicos
    testViewportMeta() {
        const viewport = document.querySelector('meta[name="viewport"]');
        return {
            name: 'Meta viewport configurada',
            passed: !!viewport && viewport.getAttribute('content').includes('width=device-width'),
            message: viewport ? null : 'Meta tag viewport não encontrada'
        };
    }

    testTouchTargets() {
        const buttons = document.querySelectorAll('button, a, input[type="button"], input[type="submit"]');
        let minSize = Infinity;
        
        buttons.forEach(button => {
            const rect = button.getBoundingClientRect();
            const size = Math.min(rect.width, rect.height);
            if (size < minSize) minSize = size;
        });
        
        const passed = minSize >= 44; // Recomendação WCAG
        
        return {
            name: 'Alvos de toque adequados (≥44px)',
            passed,
            message: passed ? null : `Menor alvo encontrado: ${Math.round(minSize)}px`
        };
    }

    testTextReadability() {
        const textElements = document.querySelectorAll('p, span, div, li, td, th');
        let minFontSize = Infinity;
        
        textElements.forEach(element => {
            const style = window.getComputedStyle(element);
            const fontSize = parseFloat(style.fontSize);
            if (fontSize < minFontSize) minFontSize = fontSize;
        });
        
        const passed = minFontSize >= 16; // Recomendação para mobile
        
        return {
            name: 'Tamanho de fonte legível (≥16px)',
            passed,
            message: passed ? null : `Menor fonte encontrada: ${Math.round(minFontSize)}px`
        };
    }

    testImageResponsiveness() {
        const images = document.querySelectorAll('img');
        let allResponsive = true;
        
        images.forEach(img => {
            const style = window.getComputedStyle(img);
            if (style.maxWidth !== '100%' && !img.classList.contains('fixed-size')) {
                allResponsive = false;
            }
        });
        
        return {
            name: 'Imagens responsivas',
            passed: allResponsive,
            message: allResponsive ? null : 'Algumas imagens podem não ser responsivas'
        };
    }

    testNavigationUsability() {
        const nav = document.querySelector('nav');
        if (!nav) {
            return {
                name: 'Navegação presente',
                passed: false,
                message: 'Elemento de navegação não encontrado'
            };
        }
        
        const isMobile = this.currentBreakpoint === 'mobile' || this.currentBreakpoint === 'mobileLarge';
        const hasMobileMenu = document.querySelector('.mobile-menu, .mobile-nav');
        
        return {
            name: 'Navegação adequada ao dispositivo',
            passed: !isMobile || !!hasMobileMenu,
            message: isMobile && !hasMobileMenu ? 'Menu mobile não encontrado' : null
        };
    }

    testMobileNavigation() {
        const mobileNav = document.querySelector('.mobile-menu, .mobile-nav, [class*="mobile"]');
        return {
            name: 'Navegação mobile presente',
            passed: !!mobileNav,
            message: mobileNav ? null : 'Navegação específica para mobile não encontrada'
        };
    }

    testMobileFormUsability() {
        const inputs = document.querySelectorAll('input, select, textarea');
        let allFullWidth = true;
        
        inputs.forEach(input => {
            const style = window.getComputedStyle(input);
            if (style.width !== '100%' && !input.classList.contains('inline-input')) {
                allFullWidth = false;
            }
        });
        
        return {
            name: 'Campos de formulário full-width',
            passed: allFullWidth,
            message: allFullWidth ? null : 'Alguns campos podem ser muito estreitos'
        };
    }

    testMobileTableHandling() {
        const tables = document.querySelectorAll('table');
        let allHandled = true;
        
        tables.forEach(table => {
            const container = table.closest('.table-responsive, .overflow-x-auto');
            if (!container) {
                allHandled = false;
            }
        });
        
        return {
            name: 'Tabelas com scroll horizontal',
            passed: allHandled,
            message: allHandled ? null : 'Algumas tabelas podem transbordar'
        };
    }

    testTabletLayout() {
        const gridElements = document.querySelectorAll('[class*="grid"], [class*="flex"]');
        return {
            name: 'Layout adaptativo para tablet',
            passed: gridElements.length > 0,
            message: gridElements.length === 0 ? 'Layout pode não ser otimizado para tablet' : null
        };
    }

    testTabletNavigation() {
        // Para tablet, tanto navegação desktop quanto mobile podem ser adequadas
        const desktopNav = document.querySelector('.nav-link');
        const mobileNav = document.querySelector('.mobile-nav');
        
        return {
            name: 'Navegação adequada para tablet',
            passed: !!(desktopNav || mobileNav),
            message: !(desktopNav || mobileNav) ? 'Navegação não encontrada' : null
        };
    }

    testDesktopLayout() {
        const sidebar = document.querySelector('[class*="sidebar"], aside');
        const multiColumn = document.querySelectorAll('[class*="grid-cols-"], [class*="flex"]');
        
        return {
            name: 'Layout otimizado para desktop',
            passed: multiColumn.length > 0,
            message: multiColumn.length === 0 ? 'Layout pode não aproveitar espaço do desktop' : null
        };
    }

    testDesktopNavigation() {
        const horizontalNav = document.querySelector('.nav-link, [class*="nav-"]');
        return {
            name: 'Navegação horizontal para desktop',
            passed: !!horizontalNav,
            message: horizontalNav ? null : 'Navegação desktop não encontrada'
        };
    }

    showMessage(message) {
        const toast = document.createElement('div');
        toast.className = 'fixed top-4 left-1/2 transform -translate-x-1/2 bg-gray-800 text-white px-4 py-2 rounded-lg z-50';
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.remove();
        }, 3000);
    }
}

// Inicializar teste de responsividade quando DOM estiver pronto
document.addEventListener('DOMContentLoaded', () => {
    if (window.location.search.includes('responsive-test=true')) {
        window.responsiveTest = new ResponsiveTest();
    }
});

// Exportar para uso global
window.ResponsiveTest = ResponsiveTest;