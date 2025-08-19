#!/bin/bash
# Testes de fumaça para verificar se o deploy foi bem-sucedido

set -e

BASE_URL="http://localhost:8000"
TIMEOUT=30

echo "=== Testes de Fumaça - Sistema RH ==="

# Função para testar endpoint
test_endpoint() {
    local endpoint=$1
    local expected_status=${2:-200}
    local description=$3
    
    echo -n "Testando $description... "
    
    status=$(curl -s -o /dev/null -w "%{http_code}" --max-time $TIMEOUT "$BASE_URL$endpoint" || echo "000")
    
    if [[ "$status" == "$expected_status" ]]; then
        echo "✓ OK ($status)"
        return 0
    else
        echo "✗ FALHOU ($status)"
        return 1
    fi
}

# Testes básicos
test_endpoint "/health/" 200 "Health Check"
test_endpoint "/api/auth/login/" 405 "API de Login"
test_endpoint "/admin/" 302 "Admin Django"
test_endpoint "/metrics" 200 "Métricas Prometheus"

# Testar se banco está respondendo
echo -n "Testando conexão com banco... "
if docker-compose exec -T db pg_isready -U sistema_rh_user > /dev/null 2>&1; then
    echo "✓ OK"
else
    echo "✗ FALHOU"
    exit 1
fi

# Testar Redis
echo -n "Testando conexão com Redis... "
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✓ OK"
else
    echo "✗ FALHOU"
    exit 1
fi

# Testar Nginx
echo -n "Testando Nginx... "
if curl -s -o /dev/null --max-time $TIMEOUT http://localhost:80; then
    echo "✓ OK"
else
    echo "✗ FALHOU"
    exit 1
fi

# Testar Prometheus
echo -n "Testando Prometheus... "
if curl -s -o /dev/null --max-time $TIMEOUT http://localhost:9090; then
    echo "✓ OK"
else
    echo "✗ FALHOU"
    exit 1
fi

# Testar Grafana
echo -n "Testando Grafana... "
if curl -s -o /dev/null --max-time $TIMEOUT http://localhost:3000; then
    echo "✓ OK"
else
    echo "✗ FALHOU"
    exit 1
fi

echo ""
echo "=== Todos os testes passaram! ==="