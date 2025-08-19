# Makefile para Sistema de RH - Testes

.PHONY: help install test test-unit test-integration test-e2e test-performance test-all
.PHONY: coverage lint format clean docker-test setup-test-env

# Configurações
PYTHON := python
PIP := pip
PYTEST := pytest
REPORTS_DIR := reports

help: ## Mostra esta ajuda
	@echo "Sistema de RH - Comandos de Teste Disponíveis:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Instala dependências de desenvolvimento
	$(PIP) install -r requirements.txt
	$(PIP) install -r requirements-test.txt

setup-test-env: ## Configura ambiente de teste
	@echo "🔧 Configurando ambiente de teste..."
	@mkdir -p $(REPORTS_DIR)
	@mkdir -p logs
	@mkdir -p media/test
	$(PYTHON) manage.py migrate --settings=sistema_rh.settings_test
	@echo "✅ Ambiente de teste configurado!"

test-unit: ## Executa apenas testes unitários
	@echo "🧪 Executando testes unitários..."
	$(PYTEST) tests/unit/ -v --tb=short --cov=. --cov-report=html:$(REPORTS_DIR)/coverage_unit

test-integration: ## Executa apenas testes de integração
	@echo "🔗 Executando testes de integração..."
	$(PYTEST) tests/integration/ -v --tb=short

test-e2e: ## Executa apenas testes end-to-end
	@echo "🌐 Executando testes end-to-end..."
	$(PYTEST) tests/e2e/ -v --tb=short -s

test-performance: ## Executa apenas testes de performance
	@echo "⚡ Executando testes de performance..."
	$(PYTEST) tests/performance/ -v --tb=short --benchmark-only --benchmark-html=$(REPORTS_DIR)/benchmark.html

test-all: setup-test-env ## Executa todos os testes
	@echo "🚀 Executando suite completa de testes..."
	$(PYTHON) run_tests.py --type all

test-fast: ## Executa testes rápidos (sem E2E e performance)
	@echo "⚡ Executando testes rápidos..."
	$(PYTEST) tests/unit/ tests/integration/ -v --tb=short

test-module: ## Executa testes de um módulo específico (uso: make test-module MODULE=authentication)
	@echo "📦 Executando testes do módulo: $(MODULE)"
	$(PYTEST) $(MODULE)/ -v --tb=short --cov=$(MODULE)

test-markers: ## Executa testes com markers específicos (uso: make test-markers MARKERS="unit integration")
	@echo "🏷️  Executando testes com markers: $(MARKERS)"
	$(PYTEST) -m "$(MARKERS)" -v --tb=short

coverage: ## Gera relatório de cobertura completo
	@echo "📊 Gerando relatório de cobertura..."
	$(PYTEST) --cov=. --cov-report=html:$(REPORTS_DIR)/coverage --cov-report=xml:$(REPORTS_DIR)/coverage.xml --cov-report=term-missing
	@echo "📈 Relatório disponível em: $(REPORTS_DIR)/coverage/index.html"

coverage-check: ## Verifica se cobertura atende ao mínimo (85%)
	@echo "🎯 Verificando cobertura mínima..."
	$(PYTEST) --cov=. --cov-fail-under=85 --cov-report=term-missing

lint: ## Executa verificações de qualidade de código
	@echo "🔍 Executando verificações de qualidade..."
	flake8 . --max-line-length=100 --exclude=migrations,venv
	black --check .
	isort --check-only .
	bandit -r . -x tests/,venv/,migrations/

format: ## Formata código automaticamente
	@echo "✨ Formatando código..."
	black .
	isort .

security: ## Executa verificações de segurança
	@echo "🔒 Executando verificações de segurança..."
	safety check -r requirements.txt
	bandit -r . -x tests/,venv/,migrations/
	$(PYTHON) manage.py check --deploy --settings=sistema_rh.settings_test

docker-test: ## Executa testes em ambiente Docker
	@echo "🐳 Executando testes em Docker..."
	docker-compose -f docker-compose.test.yml up --build --abort-on-container-exit
	docker-compose -f docker-compose.test.yml down

docker-test-clean: ## Limpa ambiente Docker de teste
	@echo "🧹 Limpando ambiente Docker..."
	docker-compose -f docker-compose.test.yml down -v
	docker system prune -f

test-watch: ## Executa testes em modo watch (reexecuta quando arquivos mudam)
	@echo "👀 Executando testes em modo watch..."
	$(PYTEST) tests/unit/ --tb=short -f

test-debug: ## Executa testes com debug habilitado
	@echo "🐛 Executando testes com debug..."
	$(PYTEST) tests/unit/ -v -s --tb=long --pdb

test-parallel: ## Executa testes em paralelo
	@echo "⚡ Executando testes em paralelo..."
	$(PYTEST) tests/unit/ tests/integration/ -n auto -v

benchmark: ## Executa benchmarks de performance
	@echo "📊 Executando benchmarks..."
	$(PYTEST) tests/performance/ --benchmark-only --benchmark-sort=mean --benchmark-html=$(REPORTS_DIR)/benchmark.html
	@echo "📈 Benchmark disponível em: $(REPORTS_DIR)/benchmark.html"

stress-test: ## Executa testes de stress
	@echo "💪 Executando testes de stress..."
	$(PYTEST) tests/performance/ -m slow -v --tb=short

clean: ## Limpa arquivos temporários e relatórios
	@echo "🧹 Limpando arquivos temporários..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf $(REPORTS_DIR)/*
	rm -rf dist
	rm -rf build

clean-db: ## Limpa banco de dados de teste
	@echo "🗄️  Limpando banco de teste..."
	$(PYTHON) manage.py flush --noinput --settings=sistema_rh.settings_test

reset-test: clean clean-db setup-test-env ## Reseta ambiente de teste completamente
	@echo "🔄 Ambiente de teste resetado!"

ci-test: ## Executa testes como no CI/CD
	@echo "🤖 Executando testes como no CI..."
	$(MAKE) lint
	$(MAKE) security
	$(MAKE) test-unit
	$(MAKE) test-integration
	$(MAKE) coverage-check

install-dev: ## Instala ferramentas de desenvolvimento
	$(PIP) install black isort flake8 bandit safety pre-commit
	pre-commit install

pre-commit: ## Executa verificações antes do commit
	@echo "✅ Executando verificações pre-commit..."
	$(MAKE) format
	$(MAKE) lint
	$(MAKE) test-fast

# Comandos específicos por módulo
test-auth: ## Testa módulo de autenticação
	$(PYTEST) authentication/ tests/unit/test_authentication_service.py -v

test-payroll: ## Testa módulo de folha de pagamento
	$(PYTEST) folha_pagamento/ tests/unit/test_payroll_service.py -v

test-timetracking: ## Testa módulo de controle de ponto
	$(PYTEST) controle_ponto/ tests/unit/test_time_tracking_service.py -v

test-vacation: ## Testa módulo de férias
	$(PYTEST) gestao_ferias/ tests/unit/test_vacation_service.py -v

test-hiring: ## Testa módulo de admissão
	$(PYTEST) admissao/ tests/unit/test_hiring_service.py -v

# Relatórios
report: ## Gera relatório completo de testes
	@echo "📋 Gerando relatório completo..."
	$(PYTHON) run_tests.py --summary
	@echo "📊 Relatório disponível em: $(REPORTS_DIR)/test_summary.md"

# Comandos de desenvolvimento
dev-setup: install setup-test-env install-dev ## Configuração completa para desenvolvimento
	@echo "🎉 Ambiente de desenvolvimento configurado!"

dev-test: ## Executa testes de desenvolvimento (rápidos)
	$(MAKE) test-fast coverage

# Default target
all: dev-setup test-all ## Configuração completa e execução de todos os testes
# =
=======================================
# Comandos de Produção e Deploy
# ========================================

.PHONY: prod-build prod-deploy prod-logs prod-status
.PHONY: docker-build docker-up docker-down docker-logs
.PHONY: backup restore ssl-setup monitoring-up monitoring-down

# Docker commands
docker-build: ## Construir imagens Docker
	docker-compose build

docker-up: ## Iniciar containers
	docker-compose up -d

docker-down: ## Parar containers
	docker-compose down

docker-logs: ## Ver logs dos containers
	docker-compose logs -f

# Production commands
prod-build: ## Construir para produção
	chmod +x scripts/*.sh
	docker-compose -f docker-compose.yml build --no-cache

prod-deploy: ## Deploy completo em produção
	chmod +x scripts/*.sh
	./scripts/deploy.sh production

prod-logs: ## Ver logs de produção
	docker-compose logs -f web

prod-status: ## Status dos serviços
	docker-compose ps

backup: ## Criar backup
	chmod +x scripts/backup.sh
	./scripts/backup.sh

restore: ## Restaurar backup
	@echo "Para restaurar um backup, execute:"
	@echo "docker-compose exec db psql -U sistema_rh_user -d sistema_rh < backups/database_TIMESTAMP.sql"

ssl-setup: ## Configurar SSL
	chmod +x scripts/setup-ssl.sh
	./scripts/setup-ssl.sh

# Monitoring
monitoring-up: ## Iniciar monitoramento
	docker-compose up -d prometheus grafana

monitoring-down: ## Parar monitoramento
	docker-compose stop prometheus grafana

# Health checks
health-check: ## Verificar saúde do sistema
	chmod +x scripts/smoke-tests.sh
	./scripts/smoke-tests.sh

# Database operations
db-shell: ## Acessar shell do banco
	docker-compose exec db psql -U sistema_rh_user sistema_rh

redis-shell: ## Acessar shell do Redis
	docker-compose exec redis redis-cli

# Logs específicos
logs-web: ## Logs da aplicação web
	docker-compose logs -f web

logs-db: ## Logs do banco de dados
	docker-compose logs -f db

logs-nginx: ## Logs do Nginx
	docker-compose logs -f nginx

# Cleanup
docker-clean: ## Limpar Docker
	docker system prune -f
	docker volume prune -f

# Comandos de manutenção
migrate-prod: ## Executar migrações em produção
	docker-compose exec web python manage.py migrate

collectstatic-prod: ## Coletar arquivos estáticos em produção
	docker-compose exec web python manage.py collectstatic --noinput

shell-prod: ## Acessar shell Django em produção
	docker-compose exec web python manage.py shell

# Comandos de desenvolvimento local
run-dev: ## Executar servidor de desenvolvimento
	python manage.py runserver

migrate-dev: ## Executar migrações em desenvolvimento
	python manage.py migrate

collectstatic-dev: ## Coletar arquivos estáticos em desenvolvimento
	python manage.py collectstatic --noinput