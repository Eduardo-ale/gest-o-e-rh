# Documentação da API - Sistema de Gestão de RH

## Visão Geral

A API do Sistema de Gestão de RH é uma API REST que fornece acesso programático a todas as funcionalidades do sistema. Esta documentação descreve todos os endpoints disponíveis, métodos de autenticação e exemplos de uso.

## Autenticação

A API utiliza autenticação JWT (JSON Web Token). Para acessar os endpoints protegidos, você deve incluir o token no cabeçalho da requisição:

```
Authorization: Bearer <seu_token_jwt>
```

### Obter Token de Acesso

**Endpoint:** `POST /api/auth/login/`

**Payload:**
```json
{
    "username": "seu_usuario",
    "password": "sua_senha"
}
```

**Resposta:**
```json
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "user": {
        "id": 1,
        "username": "usuario",
        "email": "usuario@empresa.com",
        "profile": {
            "role": "RH",
            "permissions": ["view_employees", "manage_payroll"]
        }
    }
}
```

## Endpoints da API

### 1. Autenticação e Usuários

#### Login
- **POST** `/api/auth/login/` - Autenticar usuário
- **POST** `/api/auth/refresh/` - Renovar token
- **POST** `/api/auth/logout/` - Logout do usuário

#### Usuários
- **GET** `/api/users/` - Listar usuários
- **POST** `/api/users/` - Criar usuário
- **GET** `/api/users/{id}/` - Detalhes do usuário
- **PUT** `/api/users/{id}/` - Atualizar usuário
- **DELETE** `/api/users/{id}/` - Excluir usuário

### 2. Funcionários

#### Gerenciamento de Funcionários
- **GET** `/api/employees/` - Listar funcionários
- **POST** `/api/employees/` - Criar funcionário
- **GET** `/api/employees/{id}/` - Detalhes do funcionário
- **PUT** `/api/employees/{id}/` - Atualizar funcionário
- **DELETE** `/api/employees/{id}/` - Excluir funcionário

**Exemplo de Resposta - GET /api/employees/{id}/:**
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "employee_code": "EMP001",
    "full_name": "João Silva",
    "cpf": "123.456.789-00",
    "pis": "12345678901",
    "email": "joao.silva@empresa.com",
    "phone": "(11) 99999-9999",
    "birth_date": "1990-01-15",
    "hire_date": "2023-01-01",
    "status": "active",
    "department": "TI",
    "position": "Desenvolvedor",
    "base_salary": "5000.00",
    "address": {
        "street": "Rua das Flores, 123",
        "city": "São Paulo",
        "state": "SP",
        "zip_code": "01234-567"
    },
    "bank_details": {
        "bank": "001",
        "agency": "1234",
        "account": "56789-0"
    }
}
```

### 3. Controle de Ponto

#### Registros de Ponto
- **GET** `/api/timetracking/records/` - Listar registros de ponto
- **POST** `/api/timetracking/records/` - Registrar ponto
- **GET** `/api/timetracking/records/{id}/` - Detalhes do registro
- **PUT** `/api/timetracking/records/{id}/` - Atualizar registro

**Exemplo - POST /api/timetracking/records/:**
```json
{
    "employee_id": "550e8400-e29b-41d4-a716-446655440000",
    "record_type": "entry",
    "timestamp": "2025-01-08T08:00:00Z",
    "location": "Escritório Principal",
    "device_id": "DEVICE001"
}
```

#### Relatórios de Ponto
- **GET** `/api/timetracking/reports/` - Gerar relatórios de ponto
- **GET** `/api/timetracking/summary/{employee_id}/` - Resumo por funcionário

### 4. Folha de Pagamento

#### Períodos de Folha
- **GET** `/api/payroll/periods/` - Listar períodos
- **POST** `/api/payroll/periods/` - Criar período
- **GET** `/api/payroll/periods/{id}/` - Detalhes do período
- **POST** `/api/payroll/periods/{id}/calculate/` - Calcular folha

#### Cálculos e Contracheques
- **GET** `/api/payroll/calculations/` - Listar cálculos
- **GET** `/api/payroll/calculations/{id}/` - Detalhes do cálculo
- **GET** `/api/payroll/payslips/{id}/pdf/` - Gerar contracheque PDF

**Exemplo - Cálculo de Folha:**
```json
{
    "id": "550e8400-e29b-41d4-a716-446655440001",
    "employee": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "João Silva",
        "employee_code": "EMP001"
    },
    "period": {
        "id": "550e8400-e29b-41d4-a716-446655440002",
        "reference": "2025-01",
        "start_date": "2025-01-01",
        "end_date": "2025-01-31"
    },
    "base_amount": "5000.00",
    "overtime_amount": "500.00",
    "bonus_amount": "200.00",
    "deductions": "1200.00",
    "net_amount": "4500.00",
    "calculation_details": {
        "worked_hours": 176,
        "overtime_hours": 10,
        "inss": "550.00",
        "irrf": "450.00",
        "fgts": "200.00"
    }
}
```

### 5. Gestão de Férias

#### Solicitações de Férias
- **GET** `/api/vacation/requests/` - Listar solicitações
- **POST** `/api/vacation/requests/` - Criar solicitação
- **GET** `/api/vacation/requests/{id}/` - Detalhes da solicitação
- **POST** `/api/vacation/requests/{id}/approve/` - Aprovar férias
- **POST** `/api/vacation/requests/{id}/reject/` - Rejeitar férias

#### Cálculos de Férias
- **GET** `/api/vacation/entitlements/{employee_id}/` - Direitos de férias
- **POST** `/api/vacation/calculate/` - Calcular férias

### 6. Admissão

#### Processos de Contratação
- **GET** `/api/hiring/processes/` - Listar processos
- **POST** `/api/hiring/processes/` - Criar processo
- **GET** `/api/hiring/processes/{id}/` - Detalhes do processo
- **POST** `/api/hiring/processes/{id}/complete/` - Finalizar admissão

#### Validações
- **POST** `/api/hiring/validate/cpf/` - Validar CPF
- **POST** `/api/hiring/validate/pis/` - Validar PIS
- **POST** `/api/hiring/validate/bank/` - Validar dados bancários

### 7. Relatórios Gerenciais

#### Indicadores
- **GET** `/api/reports/dashboard/` - Dashboard principal
- **GET** `/api/reports/absenteeism/` - Relatório de absenteísmo
- **GET** `/api/reports/turnover/` - Relatório de turnover
- **GET** `/api/reports/productivity/` - Relatório de produtividade

#### Exportações
- **GET** `/api/reports/export/excel/` - Exportar para Excel
- **GET** `/api/reports/export/pdf/` - Exportar para PDF

## Códigos de Status HTTP

- **200 OK** - Requisição bem-sucedida
- **201 Created** - Recurso criado com sucesso
- **400 Bad Request** - Dados inválidos na requisição
- **401 Unauthorized** - Token de autenticação inválido ou ausente
- **403 Forbidden** - Usuário não tem permissão para acessar o recurso
- **404 Not Found** - Recurso não encontrado
- **500 Internal Server Error** - Erro interno do servidor

## Filtros e Paginação

### Filtros
A maioria dos endpoints de listagem suporta filtros via query parameters:

```
GET /api/employees/?department=TI&status=active&search=João
```

### Paginação
As respostas paginadas seguem o padrão:

```json
{
    "count": 150,
    "next": "http://api.exemplo.com/api/employees/?page=2",
    "previous": null,
    "results": [...]
}
```

## Rate Limiting

A API implementa rate limiting para prevenir abuso:
- **Usuários autenticados**: 1000 requisições por hora
- **Usuários não autenticados**: 100 requisições por hora

## Webhooks

O sistema suporta webhooks para notificações em tempo real:

### Eventos Disponíveis
- `employee.created` - Funcionário criado
- `payroll.calculated` - Folha calculada
- `vacation.approved` - Férias aprovadas
- `timerecord.created` - Ponto registrado

### Configuração
Configure webhooks via painel administrativo ou API:

```json
{
    "url": "https://seu-sistema.com/webhook",
    "events": ["employee.created", "payroll.calculated"],
    "secret": "sua_chave_secreta"
}
```

## SDKs e Bibliotecas

### Python
```python
from sistema_rh_client import SistemaRHClient

client = SistemaRHClient(
    base_url="https://api.seu-sistema.com",
    token="seu_token_jwt"
)

# Listar funcionários
employees = client.employees.list()

# Criar funcionário
new_employee = client.employees.create({
    "full_name": "Maria Santos",
    "cpf": "987.654.321-00",
    "email": "maria@empresa.com"
})
```

### JavaScript
```javascript
import { SistemaRHAPI } from 'sistema-rh-js-sdk';

const api = new SistemaRHAPI({
    baseURL: 'https://api.seu-sistema.com',
    token: 'seu_token_jwt'
});

// Listar funcionários
const employees = await api.employees.list();

// Registrar ponto
await api.timetracking.recordTime({
    employee_id: 'employee-uuid',
    record_type: 'entry'
});
```

## Exemplos de Integração

### Integração com Sistema de Ponto Externo
```python
import requests
from datetime import datetime

def sync_time_records(external_records):
    """Sincronizar registros de ponto de sistema externo"""
    api_url = "https://api.seu-sistema.com/api/timetracking/records/"
    headers = {"Authorization": "Bearer seu_token"}
    
    for record in external_records:
        payload = {
            "employee_id": record["employee_uuid"],
            "record_type": record["type"],
            "timestamp": record["datetime"].isoformat(),
            "device_id": record["device_id"]
        }
        
        response = requests.post(api_url, json=payload, headers=headers)
        if response.status_code == 201:
            print(f"Registro sincronizado: {record['id']}")
        else:
            print(f"Erro ao sincronizar: {response.text}")
```

### Integração com Sistema Contábil
```python
def export_payroll_to_accounting(period_id):
    """Exportar folha de pagamento para sistema contábil"""
    api_url = f"https://api.seu-sistema.com/api/payroll/periods/{period_id}/"
    headers = {"Authorization": "Bearer seu_token"}
    
    response = requests.get(api_url, headers=headers)
    payroll_data = response.json()
    
    # Transformar dados para formato do sistema contábil
    accounting_entries = []
    for calculation in payroll_data["calculations"]:
        accounting_entries.append({
            "account": "SALARIOS_A_PAGAR",
            "debit": 0,
            "credit": float(calculation["net_amount"]),
            "description": f"Salário {calculation['employee']['name']}"
        })
    
    # Enviar para sistema contábil
    send_to_accounting_system(accounting_entries)
```

## Suporte e Contato

Para suporte técnico da API:
- **Email**: api-support@empresa.com
- **Documentação**: https://docs.sistema-rh.com
- **Status da API**: https://status.sistema-rh.com

## Changelog

### v1.0.0 (Janeiro 2025)
- Lançamento inicial da API
- Endpoints para todos os módulos principais
- Autenticação JWT
- Documentação completa