# Documento de Design - Sistema de Gestão de RH

## Overview

O Sistema de Gestão de RH será desenvolvido como uma aplicação web moderna utilizando arquitetura MVC com Django no backend e interface responsiva no frontend. O sistema seguirá princípios de design modular, permitindo escalabilidade e manutenibilidade. A arquitetura será baseada em microserviços internos (apps Django) que se comunicam através de APIs REST bem definidas.

## Arquitetura

### Arquitetura Geral

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[Interface Web Responsiva]
        Mobile[App Mobile/PWA]
    end
    
    subgraph "API Gateway"
        API[Django REST Framework]
        Auth[Sistema de Autenticação JWT]
    end
    
    subgraph "Business Logic Layer"
        Payroll[Módulo Folha]
        TimeTrack[Módulo Ponto]
        Vacation[Módulo Férias]
        Hiring[Módulo Admissão]
        Reports[Módulo Relatórios]
    end
    
    subgraph "Data Layer"
        DB[(PostgreSQL)]
        Files[Armazenamento Arquivos]
        Cache[Redis Cache]
    end
    
    subgraph "External Integrations"
        eSocial[eSocial API]
        Banking[APIs Bancárias]
        Devices[Dispositivos Ponto]
    end
    
    UI --> API
    Mobile --> API
    API --> Auth
    API --> Payroll
    API --> TimeTrack
    API --> Vacation
    API --> Hiring
    API --> Reports
    
    Payroll --> DB
    TimeTrack --> DB
    Vacation --> DB
    Hiring --> DB
    Reports --> DB
    
    API --> Cache
    Reports --> Files
    
    API --> eSocial
    API --> Banking
    TimeTrack --> Devices
```

### Stack Tecnológico

**Backend:**
- Python 3.11+ com Django 4.2+
- Django REST Framework para APIs
- PostgreSQL como banco principal
- Redis para cache e sessões
- Celery para tarefas assíncronas

**Frontend:**
- HTML5 semântico
- Tailwind CSS para estilização
- JavaScript vanilla com Chart.js para gráficos
- Progressive Web App (PWA) para mobile

**Infraestrutura:**
- Docker para containerização
- Nginx como proxy reverso
- Gunicorn como servidor WSGI
- Suporte para deploy em VPS/Cloud

## Componentes e Interfaces

### 1. Sistema de Autenticação e Autorização

**Componentes:**
- `UserProfile` - Extensão do User do Django
- `Role` - Definição de papéis (RH, Gestor, Colaborador)
- `Permission` - Permissões granulares
- `AuditLog` - Log de auditoria

**Interfaces:**
```python
class AuthenticationService:
    def authenticate_user(username: str, password: str) -> Token
    def authorize_action(user: User, action: str, resource: str) -> bool
    def log_user_action(user: User, action: str, details: dict) -> None

class PermissionManager:
    def check_permission(user: User, permission: str) -> bool
    def get_user_permissions(user: User) -> List[str]
    def assign_role(user: User, role: Role) -> None
```

### 2. Módulo de Folha de Pagamento

**Componentes:**
- `Employee` - Dados do colaborador
- `PayrollPeriod` - Período de folha
- `PayrollCalculation` - Cálculos da folha
- `Payslip` - Contracheque
- `SalaryComponent` - Componentes salariais

**Interfaces:**
```python
class PayrollService:
    def calculate_payroll(period: PayrollPeriod) -> List[PayrollCalculation]
    def generate_payslip(employee: Employee, period: PayrollPeriod) -> Payslip
    def export_to_esocial(period: PayrollPeriod) -> bytes
    def generate_accounting_report(period: PayrollPeriod) -> bytes

class SalaryCalculator:
    def calculate_base_salary(employee: Employee, hours: float) -> Decimal
    def calculate_overtime(employee: Employee, extra_hours: float) -> Decimal
    def calculate_deductions(employee: Employee, period: PayrollPeriod) -> Decimal
```

### 3. Módulo de Controle de Ponto

**Componentes:**
- `TimeRecord` - Registro de ponto
- `WorkSchedule` - Jornada de trabalho
- `TimeRule` - Regras de ponto
- `OvertimeCalculation` - Cálculo de horas extras

**Interfaces:**
```python
class TimeTrackingService:
    def record_time(employee: Employee, timestamp: datetime, type: str) -> TimeRecord
    def calculate_worked_hours(employee: Employee, date: date) -> WorkedHours
    def generate_time_report(filters: dict) -> TimeReport
    def sync_with_device(device_id: str) -> List[TimeRecord]

class TimeValidator:
    def validate_time_record(record: TimeRecord) -> ValidationResult
    def check_schedule_compliance(employee: Employee, date: date) -> bool
    def calculate_overtime(employee: Employee, period: DateRange) -> OvertimeHours
```

### 4. Módulo de Gestão de Férias

**Componentes:**
- `VacationPeriod` - Período aquisitivo
- `VacationRequest` - Solicitação de férias
- `VacationApproval` - Aprovação de férias
- `VacationDocument` - Documentos de férias

**Interfaces:**
```python
class VacationService:
    def calculate_vacation_days(employee: Employee) -> VacationEntitlement
    def request_vacation(employee: Employee, request: VacationRequest) -> VacationRequest
    def approve_vacation(request: VacationRequest, approver: User) -> VacationApproval
    def generate_vacation_documents(approval: VacationApproval) -> List[Document]

class VacationCalculator:
    def calculate_entitlement(employee: Employee, reference_date: date) -> int
    def calculate_vacation_pay(employee: Employee, days: int) -> Decimal
    def check_availability(employee: Employee, start_date: date, days: int) -> bool
```

### 5. Módulo de Admissão

**Componentes:**
- `HiringProcess` - Processo de contratação
- `DocumentChecklist` - Lista de documentos
- `Contract` - Contrato de trabalho
- `OnboardingTask` - Tarefas de integração

**Interfaces:**
```python
class HiringService:
    def create_hiring_process(employee_data: dict) -> HiringProcess
    def validate_documents(process: HiringProcess) -> ValidationResult
    def generate_contract(process: HiringProcess) -> Contract
    def complete_onboarding(process: HiringProcess) -> Employee

class DocumentValidator:
    def validate_cpf(cpf: str) -> bool
    def validate_pis(pis: str) -> bool
    def validate_bank_account(account_data: dict) -> bool
    def check_document_completeness(process: HiringProcess) -> ChecklistStatus
```

## Data Models

### Modelo de Dados Principal

```mermaid
erDiagram
    User ||--|| UserProfile : has
    UserProfile ||--o{ Employee : manages
    Employee ||--o{ TimeRecord : records
    Employee ||--o{ PayrollCalculation : receives
    Employee ||--o{ VacationRequest : requests
    Employee ||--|| HiringProcess : created_from
    
    Employee {
        uuid id PK
        string employee_code UK
        string full_name
        string cpf UK
        string pis UK
        date birth_date
        string email
        string phone
        json address
        date hire_date
        string status
        decimal base_salary
        string department
        string position
        json bank_details
        datetime created_at
        datetime updated_at
    }
    
    TimeRecord {
        uuid id PK
        uuid employee_id FK
        datetime timestamp
        string record_type
        string location
        string device_id
        json metadata
        datetime created_at
    }
    
    PayrollCalculation {
        uuid id PK
        uuid employee_id FK
        uuid period_id FK
        decimal base_amount
        decimal overtime_amount
        decimal bonus_amount
        decimal deductions
        decimal net_amount
        json calculation_details
        datetime created_at
    }
    
    VacationRequest {
        uuid id PK
        uuid employee_id FK
        date start_date
        date end_date
        int days_requested
        string status
        string reason
        uuid approved_by FK
        datetime approved_at
        datetime created_at
    }
```

### Relacionamentos e Constraints

**Principais Relacionamentos:**
- Um Employee pode ter múltiplos TimeRecord
- Um Employee pode ter múltiplos PayrollCalculation
- Um Employee pode ter múltiplos VacationRequest
- Um User pode gerenciar múltiplos Employee (para gestores)

**Constraints de Negócio:**
- CPF e PIS devem ser únicos no sistema
- Não pode haver sobreposição de períodos de férias
- Registros de ponto devem seguir sequência lógica (entrada antes saída)
- Cálculos de folha devem ser auditáveis e imutáveis

## Error Handling

### Estratégia de Tratamento de Erros

**Categorias de Erro:**
1. **Erros de Validação** - Dados inválidos ou incompletos
2. **Erros de Negócio** - Violação de regras de negócio
3. **Erros de Sistema** - Falhas técnicas ou de infraestrutura
4. **Erros de Integração** - Falhas em APIs externas

**Implementação:**
```python
class HRSystemException(Exception):
    """Exceção base do sistema"""
    pass

class ValidationError(HRSystemException):
    """Erro de validação de dados"""
    pass

class BusinessRuleError(HRSystemException):
    """Erro de regra de negócio"""
    pass

class IntegrationError(HRSystemException):
    """Erro de integração externa"""
    pass

# Middleware para tratamento global
class ErrorHandlingMiddleware:
    def process_exception(self, request, exception):
        if isinstance(exception, HRSystemException):
            return self.handle_business_error(exception)
        return self.handle_system_error(exception)
```

**Logging e Monitoramento:**
- Logs estruturados em JSON para facilitar análise
- Diferentes níveis de log (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- Integração com ferramentas de monitoramento (Sentry)
- Alertas automáticos para erros críticos

## Testing Strategy

### Estratégia de Testes

**Pirâmide de Testes:**
1. **Testes Unitários (70%)** - Testam funções e métodos isoladamente
2. **Testes de Integração (20%)** - Testam interação entre componentes
3. **Testes End-to-End (10%)** - Testam fluxos completos do usuário

**Ferramentas:**
- pytest para testes unitários e de integração
- Django TestCase para testes de modelo e view
- Selenium para testes E2E
- Factory Boy para criação de dados de teste
- Coverage.py para cobertura de código

**Estrutura de Testes:**
```
tests/
├── unit/
│   ├── test_payroll_service.py
│   ├── test_time_tracking.py
│   ├── test_vacation_calculator.py
│   └── test_hiring_process.py
├── integration/
│   ├── test_payroll_integration.py
│   ├── test_esocial_export.py
│   └── test_time_device_sync.py
└── e2e/
    ├── test_employee_journey.py
    ├── test_payroll_process.py
    └── test_vacation_workflow.py
```

**Dados de Teste:**
- Fixtures com dados realistas mas anonimizados
- Factories para geração dinâmica de dados
- Mocks para APIs externas (eSocial, bancos)
- Ambiente de teste isolado com banco separado

**Critérios de Qualidade:**
- Cobertura mínima de 85% para código crítico
- Todos os endpoints da API devem ter testes
- Regras de negócio devem ter casos de teste abrangentes
- Testes devem ser executados automaticamente no CI/CD

### Testes de Performance

**Cenários de Teste:**
- Cálculo de folha para 1000+ funcionários
- Processamento de 10000+ registros de ponto
- Geração simultânea de relatórios
- Exportação de dados para eSocial

**Métricas:**
- Tempo de resposta < 2s para operações comuns
- Throughput mínimo de 100 req/s
- Uso de memória controlado durante processamentos
- Tempo de backup/restore aceitável