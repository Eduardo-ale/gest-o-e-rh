/**
 * Componentes JavaScript Reutilizáveis para Sistema de RH
 */

// Modal Component
class Modal {
    constructor(modalId) {
        this.modal = document.getElementById(modalId);
        this.overlay = this.modal?.querySelector('.modal-overlay');
        this.content = this.modal?.querySelector('.modal-content');
        this.closeButtons = this.modal?.querySelectorAll('[data-modal-close]');
        
        this.init();
    }

    init() {
        if (!this.modal) return;

        // Close button events
        this.closeButtons?.forEach(button => {
            button.addEventListener('click', () => this.close());
        });

        // Close on overlay click
        this.overlay?.addEventListener('click', (e) => {
            if (e.target === this.overlay) {
                this.close();
            }
        });

        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && !this.modal.classList.contains('hidden')) {
                this.close();
            }
        });
    }

    open() {
        this.modal.classList.remove('hidden');
        document.body.classList.add('overflow-hidden');
        
        // Focus first focusable element
        const firstFocusable = this.modal.querySelector('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
        firstFocusable?.focus();
    }

    close() {
        this.modal.classList.add('hidden');
        document.body.classList.remove('overflow-hidden');
    }
}

// DataTable Component
class DataTable {
    constructor(tableElement) {
        this.table = tableElement;
        this.tbody = this.table.querySelector('tbody');
        this.originalRows = Array.from(this.tbody.querySelectorAll('tr'));
        this.currentPage = 1;
        this.itemsPerPage = parseInt(this.table.dataset.itemsPerPage) || 10;
        this.sortColumn = null;
        this.sortDirection = 'asc';
        
        this.init();
    }

    init() {
        this.createControls();
        this.setupSorting();
        this.setupFiltering();
        this.render();
    }

    createControls() {
        const controlsDiv = document.createElement('div');
        controlsDiv.className = 'flex flex-col sm:flex-row justify-between items-center mb-4 space-y-2 sm:space-y-0';
        
        // Search input
        const searchDiv = document.createElement('div');
        searchDiv.className = 'relative';
        searchDiv.innerHTML = `
            <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <i class="fas fa-search text-gray-400"></i>
            </div>
            <input type="text" 
                   class="table-search block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm" 
                   placeholder="Buscar...">
        `;

        // Items per page selector
        const itemsDiv = document.createElement('div');
        itemsDiv.className = 'flex items-center space-x-2';
        itemsDiv.innerHTML = `
            <label class="text-sm text-gray-700">Mostrar:</label>
            <select class="items-per-page border border-gray-300 rounded-md text-sm focus:ring-primary-500 focus:border-primary-500">
                <option value="10">10</option>
                <option value="25">25</option>
                <option value="50">50</option>
                <option value="100">100</option>
            </select>
            <span class="text-sm text-gray-700">itens</span>
        `;

        controlsDiv.appendChild(searchDiv);
        controlsDiv.appendChild(itemsDiv);
        
        this.table.parentNode.insertBefore(controlsDiv, this.table);

        // Event listeners
        const searchInput = searchDiv.querySelector('.table-search');
        const itemsSelect = itemsDiv.querySelector('.items-per-page');
        
        searchInput.addEventListener('input', (e) => {
            this.filter(e.target.value);
        });

        itemsSelect.addEventListener('change', (e) => {
            this.itemsPerPage = parseInt(e.target.value);
            this.currentPage = 1;
            this.render();
        });
    }

    setupSorting() {
        const headers = this.table.querySelectorAll('th[data-sortable]');
        
        headers.forEach(header => {
            header.classList.add('cursor-pointer', 'hover:bg-gray-50');
            header.innerHTML += ' <i class="fas fa-sort text-gray-400 ml-1"></i>';
            
            header.addEventListener('click', () => {
                const column = header.dataset.sortable;
                this.sort(column);
            });
        });
    }

    setupFiltering() {
        // Filter functionality will be enhanced based on specific needs
    }

    filter(searchTerm) {
        const filteredRows = this.originalRows.filter(row => {
            const text = row.textContent.toLowerCase();
            return text.includes(searchTerm.toLowerCase());
        });
        
        this.filteredRows = filteredRows;
        this.currentPage = 1;
        this.render();
    }

    sort(column) {
        if (this.sortColumn === column) {
            this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
        } else {
            this.sortColumn = column;
            this.sortDirection = 'asc';
        }

        const rows = this.filteredRows || this.originalRows;
        const columnIndex = Array.from(this.table.querySelectorAll('th')).findIndex(th => th.dataset.sortable === column);

        rows.sort((a, b) => {
            const aValue = a.cells[columnIndex].textContent.trim();
            const bValue = b.cells[columnIndex].textContent.trim();
            
            let comparison = 0;
            if (aValue > bValue) comparison = 1;
            if (aValue < bValue) comparison = -1;
            
            return this.sortDirection === 'asc' ? comparison : -comparison;
        });

        this.updateSortIcons();
        this.render();
    }

    updateSortIcons() {
        const headers = this.table.querySelectorAll('th[data-sortable]');
        
        headers.forEach(header => {
            const icon = header.querySelector('i');
            if (header.dataset.sortable === this.sortColumn) {
                icon.className = `fas fa-sort-${this.sortDirection === 'asc' ? 'up' : 'down'} text-primary-500 ml-1`;
            } else {
                icon.className = 'fas fa-sort text-gray-400 ml-1';
            }
        });
    }

    render() {
        const rows = this.filteredRows || this.originalRows;
        const startIndex = (this.currentPage - 1) * this.itemsPerPage;
        const endIndex = startIndex + this.itemsPerPage;
        const pageRows = rows.slice(startIndex, endIndex);

        // Clear tbody
        this.tbody.innerHTML = '';

        // Add rows for current page
        pageRows.forEach(row => {
            this.tbody.appendChild(row.cloneNode(true));
        });

        // Update pagination
        this.updatePagination(rows.length);
    }

    updatePagination(totalItems) {
        const totalPages = Math.ceil(totalItems / this.itemsPerPage);
        
        // Remove existing pagination
        const existingPagination = this.table.parentNode.querySelector('.pagination');
        if (existingPagination) {
            existingPagination.remove();
        }

        if (totalPages <= 1) return;

        const paginationDiv = document.createElement('div');
        paginationDiv.className = 'pagination flex items-center justify-between mt-4';
        
        // Info text
        const infoDiv = document.createElement('div');
        infoDiv.className = 'text-sm text-gray-700';
        const startItem = (this.currentPage - 1) * this.itemsPerPage + 1;
        const endItem = Math.min(this.currentPage * this.itemsPerPage, totalItems);
        infoDiv.textContent = `Mostrando ${startItem} a ${endItem} de ${totalItems} resultados`;

        // Page buttons
        const buttonsDiv = document.createElement('div');
        buttonsDiv.className = 'flex space-x-1';

        // Previous button
        const prevButton = this.createPageButton('Anterior', this.currentPage - 1, this.currentPage === 1);
        buttonsDiv.appendChild(prevButton);

        // Page numbers
        const startPage = Math.max(1, this.currentPage - 2);
        const endPage = Math.min(totalPages, this.currentPage + 2);

        for (let i = startPage; i <= endPage; i++) {
            const pageButton = this.createPageButton(i.toString(), i, false, i === this.currentPage);
            buttonsDiv.appendChild(pageButton);
        }

        // Next button
        const nextButton = this.createPageButton('Próximo', this.currentPage + 1, this.currentPage === totalPages);
        buttonsDiv.appendChild(nextButton);

        paginationDiv.appendChild(infoDiv);
        paginationDiv.appendChild(buttonsDiv);
        
        this.table.parentNode.appendChild(paginationDiv);
    }

    createPageButton(text, page, disabled = false, active = false) {
        const button = document.createElement('button');
        button.textContent = text;
        button.className = `px-3 py-2 text-sm font-medium rounded-md ${
            disabled 
                ? 'text-gray-400 cursor-not-allowed' 
                : active 
                    ? 'bg-primary-600 text-white' 
                    : 'text-gray-700 bg-white border border-gray-300 hover:bg-gray-50'
        }`;
        
        if (!disabled) {
            button.addEventListener('click', () => {
                this.currentPage = page;
                this.render();
            });
        }

        return button;
    }
}

// Form Component
class FormValidator {
    constructor(form) {
        this.form = form;
        this.rules = {};
        this.init();
    }

    init() {
        this.form.addEventListener('submit', (e) => {
            if (!this.validate()) {
                e.preventDefault();
            }
        });

        // Real-time validation
        this.form.querySelectorAll('input, select, textarea').forEach(field => {
            field.addEventListener('blur', () => {
                this.validateField(field);
            });
        });
    }

    addRule(fieldName, rule) {
        if (!this.rules[fieldName]) {
            this.rules[fieldName] = [];
        }
        this.rules[fieldName].push(rule);
    }

    validate() {
        let isValid = true;
        
        Object.keys(this.rules).forEach(fieldName => {
            const field = this.form.querySelector(`[name="${fieldName}"]`);
            if (field && !this.validateField(field)) {
                isValid = false;
            }
        });

        return isValid;
    }

    validateField(field) {
        const fieldName = field.name;
        const rules = this.rules[fieldName] || [];
        
        this.clearFieldError(field);

        for (const rule of rules) {
            if (!rule.test(field.value)) {
                this.showFieldError(field, rule.message);
                return false;
            }
        }

        return true;
    }

    showFieldError(field, message) {
        field.classList.add('border-red-300', 'focus:border-red-500', 'focus:ring-red-500');
        
        const errorElement = document.createElement('p');
        errorElement.className = 'mt-1 text-sm text-red-600 field-error';
        errorElement.textContent = message;
        
        field.parentNode.appendChild(errorElement);
    }

    clearFieldError(field) {
        field.classList.remove('border-red-300', 'focus:border-red-500', 'focus:ring-red-500');
        
        const errorElement = field.parentNode.querySelector('.field-error');
        if (errorElement) {
            errorElement.remove();
        }
    }
}

// Chart Component
class Chart {
    constructor(canvas, config) {
        this.canvas = canvas;
        this.config = config;
        this.init();
    }

    init() {
        // This would integrate with Chart.js or similar library
        // For now, we'll create a simple implementation
        this.render();
    }

    render() {
        const ctx = this.canvas.getContext('2d');
        
        // Simple bar chart implementation
        if (this.config.type === 'bar') {
            this.renderBarChart(ctx);
        } else if (this.config.type === 'line') {
            this.renderLineChart(ctx);
        } else if (this.config.type === 'pie') {
            this.renderPieChart(ctx);
        }
    }

    renderBarChart(ctx) {
        const { data, labels } = this.config;
        const canvasWidth = this.canvas.width;
        const canvasHeight = this.canvas.height;
        const barWidth = canvasWidth / data.length * 0.8;
        const maxValue = Math.max(...data);

        ctx.clearRect(0, 0, canvasWidth, canvasHeight);

        data.forEach((value, index) => {
            const barHeight = (value / maxValue) * (canvasHeight * 0.8);
            const x = index * (canvasWidth / data.length) + (canvasWidth / data.length - barWidth) / 2;
            const y = canvasHeight - barHeight - 20;

            // Draw bar
            ctx.fillStyle = '#3B82F6';
            ctx.fillRect(x, y, barWidth, barHeight);

            // Draw label
            ctx.fillStyle = '#374151';
            ctx.font = '12px sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText(labels[index], x + barWidth / 2, canvasHeight - 5);

            // Draw value
            ctx.fillText(value.toString(), x + barWidth / 2, y - 5);
        });
    }

    renderLineChart(ctx) {
        // Line chart implementation
        const { data, labels } = this.config;
        const canvasWidth = this.canvas.width;
        const canvasHeight = this.canvas.height;
        const maxValue = Math.max(...data);
        const stepX = canvasWidth / (data.length - 1);

        ctx.clearRect(0, 0, canvasWidth, canvasHeight);
        ctx.strokeStyle = '#3B82F6';
        ctx.lineWidth = 2;
        ctx.beginPath();

        data.forEach((value, index) => {
            const x = index * stepX;
            const y = canvasHeight - (value / maxValue) * (canvasHeight * 0.8) - 20;

            if (index === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }

            // Draw point
            ctx.fillStyle = '#3B82F6';
            ctx.beginPath();
            ctx.arc(x, y, 4, 0, 2 * Math.PI);
            ctx.fill();
        });

        ctx.stroke();
    }

    renderPieChart(ctx) {
        // Pie chart implementation
        const { data, labels } = this.config;
        const centerX = this.canvas.width / 2;
        const centerY = this.canvas.height / 2;
        const radius = Math.min(centerX, centerY) * 0.8;
        const total = data.reduce((sum, value) => sum + value, 0);

        ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        let currentAngle = -Math.PI / 2;
        const colors = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];

        data.forEach((value, index) => {
            const sliceAngle = (value / total) * 2 * Math.PI;

            ctx.beginPath();
            ctx.moveTo(centerX, centerY);
            ctx.arc(centerX, centerY, radius, currentAngle, currentAngle + sliceAngle);
            ctx.closePath();
            ctx.fillStyle = colors[index % colors.length];
            ctx.fill();

            currentAngle += sliceAngle;
        });
    }
}

// Export components
window.Modal = Modal;
window.DataTable = DataTable;
window.FormValidator = FormValidator;
window.Chart = Chart;