# Sistema de Gestão de RH

Sistema completo para gestão de recursos humanos com folha de pagamento, controle de ponto, gestão de férias e admissões.

## Configuração Inicial Concluída ✅

### Estrutura do Projeto
- **Django 4.2.7** com estrutura modular
- **PostgreSQL** configurado (produção)
- **Redis** para cache e Celery
- **JWT Authentication** implementado
- **Django REST Framework** configurado

### Apps Criados
- `authentication` - Sistema de autenticação JWT
- `folha_pagamento` - Gestão de folha de pagamento
- `controle_ponto` - Controle de ponto eletrônico
- `gestao_ferias` - Gestão de férias e licenças

### Como Executar

#### Para Desenvolvimento (SQLite)
```bash
python manage.py runserver --settings=sistema_rh.settings_dev
```

#### Para Produção (PostgreSQL + Redis)
1. Configure PostgreSQL e Redis
2. Execute:
```bash
python manage.py migrate
python manage.py runserver
```

### Credenciais de Acesso
- **Usuário:** admin
- **Senha:** Joca@271122
- **Email:** admin@sistema.com

### Endpoints de Autenticação
- `POST /api/auth/login/` - Login (obter tokens)
- `POST /api/auth/refresh/` - Renovar token
- `POST /api/auth/logout/` - Logout
- `GET /api/auth/profile/` - Perfil do usuário

### Próximos Passos
Execute as próximas tarefas do plano de implementação para adicionar funcionalidades específicas de cada módulo.