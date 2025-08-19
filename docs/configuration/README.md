# Guia de Configuração - Sistema de Gestão de RH

## Visão Geral

Este guia fornece instruções detalhadas para configurar todos os aspectos do Sistema de Gestão de RH, desde configurações básicas até integrações avançadas.

## Índice

1. [Configuração Inicial](#configuração-inicial)
2. [Configurações da Empresa](#configurações-da-empresa)
3. [Parâmetros de RH](#parâmetros-de-rh)
4. [Controle de Ponto](#controle-de-ponto)
5. [Folha de Pagamento](#folha-de-pagamento)
6. [Gestão de Férias](#gestão-de-férias)
7. [Usuários e Permissões](#usuários-e-permissões)
8. [Integrações](#integrações)
9. [Backup e Segurança](#backup-e-segurança)
10. [Personalização](#personalização)

## Configuração Inicial

### Primeiro Acesso

1. **Acesse o sistema** com as credenciais de administrador
2. **Complete o wizard** de configuração inicial
3. **Configure dados básicos** da empresa
4. **Crie usuários** principais
5. **Teste funcionalidades** básicas

### Wizard de Configuração

O wizard guiará você através de:
- **Dados da empresa** (CNPJ, razão social, endereço)
- **Configurações regionais** (fuso horário, moeda, idioma)
- **Primeiro usuário administrador**
- **Configurações de email**
- **Parâmetros básicos de RH**

### Verificação Pós-Instalação

Após a configuração inicial, verifique:
- [ ] Sistema carrega corretamente
- [ ] Login funciona
- [ ] Email de teste enviado
- [ ] Banco de dados conectado
- [ ] Logs sem erros críticos

## Configurações da Empresa

### Dados Básicos

**Localização**: Configurações > Empresa > Dados Básicos

```
Razão Social: [Nome completo da empresa]
Nome Fantasia: [Nome comercial]
CNPJ: [14 dígitos sem formatação]
Inscrição Estadual: [Número da IE]
Inscrição Municipal: [Número da IM]
```

### Endereço

```
CEP: [Código postal]
Logradouro: [Rua, avenida, etc.]
Número: [Número do endereço]
Complemento: [Sala, andar, etc.]
Bairro: [Nome do bairro]
Cidade: [Nome da cidade]
Estado: [Sigla do estado]
País: Brasil
```

### Contatos

```
Telefone Principal: [(XX) XXXX-XXXX]
Telefone Secundário: [(XX) XXXX-XXXX]
Email Principal: [email@empresa.com]
Email RH: [rh@empresa.com]
Website: [https://www.empresa.com]
```

### Configurações Fiscais

```
Regime Tributário: [Simples, Lucro Presumido, Lucro Real]
CNAE Principal: [Código da atividade]
Código FPAS: [Código do FPAS]
Código GPS: [Código para GPS]
Alíquota RAT: [Percentual do RAT]
```

## Parâmetros de RH

### Configurações Gerais

**Localização**: Configurações > RH > Parâmetros Gerais

#### Funcionários
```
Código Automático: [Sim/Não]
Formato do Código: [EMP{0000}]
Período de Experiência: [90 dias]
Idade Mínima: [16 anos]
Recontratação: [Permitir/Não permitir]
```

#### Documentos
```
Validação CPF: [Ativa]
Validação PIS: [Ativa]
Validação Bancária: [Ativa]
Upload Máximo: [10MB]
Formatos Aceitos: [PDF, JPG, PNG, DOC]
```

### Configurações Salariais

#### Salários
```
Salário Mínimo: [R$ 1.320,00]
Piso Salarial: [Conforme categoria]
13º Salário: [Ativo]
Férias: [30 dias]
Abono Férias: [Até 10 dias]
```

#### Descontos
```
Vale Transporte: [6% do salário]
INSS: [Tabela oficial]
IRRF: [Tabela oficial]
Plano Saúde: [Conforme contrato]
```

## Controle de Ponto

### Configurações Básicas

**Localização**: Configurações > Ponto > Configurações

#### Jornada Padrão
```
Horas Semanais: [44 horas]
Dias Úteis: [Segunda a Sexta]
Horário Padrão: [08:00 às 17:00]
Intervalo: [12:00 às 13:00]
Tolerância: [10 minutos]
```

#### Regras de Ponto
```
Registros Obrigatórios: [Entrada, Saída, Intervalo]
Ponto Mínimo: [4 registros/dia]
Ponto Máximo: [6 registros/dia]
Intervalo Mínimo: [1 hora]
Intervalo Máximo: [2 horas]
```

### Banco de Horas

```
Limite Mensal: [10 horas]
Limite Anual: [120 horas]
Compensação: [Automática]
Vencimento: [12 meses]
Aprovação: [Gestor direto]
```

### Horas Extras

```
Percentual 50%: [Segunda a Sábado]
Percentual 100%: [Domingos e feriados]
Limite Diário: [2 horas]
Limite Mensal: [40 horas]
Aprovação: [Obrigatória]
```

### Dispositivos de Ponto

#### Configuração de Dispositivos
```
Tipo: [Biométrico/Cartão/Web]
IP: [192.168.1.100]
Porta: [4370]
Modelo: [ZKTeco/Henry/Outros]
Sincronização: [Automática]
```

#### Parâmetros de Sincronização
```
Intervalo: [15 minutos]
Horário: [A cada hora]
Retry: [3 tentativas]
Timeout: [30 segundos]
Log: [Ativo]
```

## Folha de Pagamento

### Configurações Básicas

**Localização**: Configurações > Folha > Parâmetros

#### Períodos
```
Fechamento: [Dia 25]
Pagamento: [Dia 30]
13º Salário: [Novembro/Dezembro]
Férias: [Conforme vencimento]
```

#### Rubricas Salariais
```
Salário Base: [001 - Crédito]
Horas Extras 50%: [002 - Crédito]
Horas Extras 100%: [003 - Crédito]
INSS: [101 - Débito]
IRRF: [102 - Débito]
FGTS: [201 - Informativo]
```

### Cálculos Automáticos

#### Proventos
```
Salário Base: [Automático]
Horas Extras: [Por registro de ponto]
Adicional Noturno: [22h às 5h - 20%]
DSR: [Sobre horas extras]
Comissões: [Manual/Automático]
```

#### Descontos
```
INSS: [Tabela oficial]
IRRF: [Tabela oficial]
Vale Transporte: [6% limitado]
Faltas: [Por registro de ponto]
Atrasos: [Por registro de ponto]
```

### Integrações Contábeis

#### eSocial
```
Certificado: [Caminho do arquivo .p12]
Senha: [Senha do certificado]
Ambiente: [Produção/Homologação]
Transmissão: [Automática]
```

#### SEFIP/GFIP
```
Conectividade Social: [Configurado]
Código FPAS: [Conforme empresa]
Código GPS: [Conforme empresa]
```

## Gestão de Férias

### Configurações Básicas

**Localização**: Configurações > Férias > Parâmetros

#### Períodos Aquisitivos
```
Início: [Data de admissão]
Duração: [12 meses]
Direito: [30 dias]
Vencimento: [23 meses após aquisição]
```

#### Regras de Solicitação
```
Antecedência Mínima: [30 dias]
Período Mínimo: [10 dias]
Parcelamento: [Até 3 períodos]
Abono: [Até 10 dias]
```

### Aprovação de Férias

```
Aprovador: [Gestor direto]
Prazo: [7 dias úteis]
Notificação: [Email automático]
Escalação: [RH se não aprovado]
```

### Férias Coletivas

```
Comunicação: [30 dias de antecedência]
Órgãos: [Sindicato, MTE]
Proporcionais: [Funcionários com menos de 12 meses]
```

## Usuários e Permissões

### Perfis de Usuário

**Localização**: Configurações > Usuários > Perfis

#### Colaborador
```
Permissões:
- Visualizar próprios dados
- Registrar ponto
- Solicitar férias
- Visualizar contracheques
- Atualizar dados pessoais
```

#### Gestor
```
Permissões:
- Todas do Colaborador
- Visualizar equipe
- Aprovar férias da equipe
- Relatórios da equipe
- Aprovar horas extras
```

#### RH
```
Permissões:
- Gerenciar funcionários
- Processar folha
- Configurar parâmetros
- Relatórios gerenciais
- Aprovar solicitações
```

#### Administrador
```
Permissões:
- Acesso total
- Configurações do sistema
- Gerenciar usuários
- Backup e restauração
- Logs de auditoria
```

### Configuração de Usuários

#### Criação de Usuário
```
Nome de Usuário: [usuario.nome]
Email: [usuario@empresa.com]
Senha Temporária: [Gerada automaticamente]
Perfil: [Selecionar da lista]
Status: [Ativo/Inativo]
```

#### Políticas de Senha
```
Tamanho Mínimo: [8 caracteres]
Complexidade: [Letras, números, símbolos]
Expiração: [90 dias]
Histórico: [Últimas 5 senhas]
Tentativas: [3 tentativas]
```

## Integrações

### APIs Externas

**Localização**: Configurações > Integrações > APIs

#### Bancos
```
Banco do Brasil:
- URL: [https://api.bb.com.br]
- Client ID: [Seu client ID]
- Client Secret: [Seu client secret]
- Certificado: [Caminho do certificado]
```

#### Receita Federal
```
CPF:
- URL: [https://servicos.receita.fazenda.gov.br]
- Chave: [Sua chave de acesso]
- Timeout: [30 segundos]
```

### Webhooks

#### Configuração
```
URL de Destino: [https://seu-sistema.com/webhook]
Eventos: [employee.created, payroll.calculated]
Método: [POST]
Autenticação: [Bearer Token]
Retry: [3 tentativas]
```

#### Eventos Disponíveis
- `employee.created` - Funcionário criado
- `employee.updated` - Funcionário atualizado
- `timerecord.created` - Ponto registrado
- `payroll.calculated` - Folha calculada
- `vacation.approved` - Férias aprovadas

### Importação de Dados

#### Formatos Suportados
```
Excel (.xlsx): [Funcionários, ponto, folha]
CSV (.csv): [Dados tabulares]
XML (.xml): [eSocial, SEFIP]
JSON (.json): [APIs e integrações]
```

#### Mapeamento de Campos
```
Nome Completo -> full_name
CPF -> cpf
Data Admissão -> hire_date
Salário -> base_salary
```

## Backup e Segurança

### Configuração de Backup

**Localização**: Configurações > Sistema > Backup

#### Backup Automático
```
Frequência: [Diário]
Horário: [02:00]
Retenção: [30 dias]
Destino: [Local/Cloud]
Compressão: [Ativa]
```

#### Backup Manual
```
Tipo: [Completo/Incremental]
Incluir: [Banco, arquivos, configurações]
Formato: [ZIP comprimido]
Notificação: [Email após conclusão]
```

### Configurações de Segurança

#### Auditoria
```
Log de Acesso: [Ativo]
Log de Alterações: [Ativo]
Retenção: [1 ano]
Alertas: [Tentativas de invasão]
```

#### Criptografia
```
Dados Sensíveis: [AES-256]
Comunicação: [TLS 1.3]
Senhas: [Hash bcrypt]
Certificados: [Renovação automática]
```

### Monitoramento

#### Métricas
```
Performance: [Tempo de resposta]
Disponibilidade: [Uptime]
Uso de Recursos: [CPU, memória, disco]
Erros: [Logs de erro]
```

#### Alertas
```
Sistema Indisponível: [Email imediato]
Performance Degradada: [Email em 5 min]
Backup Falhou: [Email imediato]
Disco Cheio: [Email em 80%]
```

## Personalização

### Aparência

**Localização**: Configurações > Sistema > Aparência

#### Tema
```
Logo da Empresa: [Upload da imagem]
Cores Primárias: [#3B82F6]
Cores Secundárias: [#6B7280]
Fonte: [Inter, Arial, sans-serif]
```

#### Layout
```
Menu Lateral: [Fixo/Retrátil]
Densidade: [Compacto/Normal/Espaçoso]
Animações: [Ativas/Desativas]
```

### Notificações

#### Email
```
Servidor SMTP: [smtp.gmail.com]
Porta: [587]
Usuário: [sistema@empresa.com]
Senha: [Senha do email]
TLS: [Ativo]
```

#### Templates
```
Boas-vindas: [Personalizável]
Contracheque: [Personalizável]
Férias Aprovadas: [Personalizável]
Lembretes: [Personalizável]
```

### Relatórios

#### Cabeçalhos
```
Logo: [Logo da empresa]
Endereço: [Endereço completo]
Contatos: [Telefone e email]
```

#### Rodapés
```
Assinatura: [Nome do responsável]
Data/Hora: [Automática]
Página: [X de Y]
```

## Configurações Avançadas

### Performance

```
Cache: [Redis configurado]
Sessões: [Redis/Database]
Arquivos Estáticos: [CDN/Local]
Compressão: [Gzip ativa]
```

### Desenvolvimento

```
Debug Mode: [False em produção]
Logs Level: [INFO]
Profiling: [Desativo em produção]
```

### Manutenção

```
Modo Manutenção: [Configurável]
Limpeza Automática: [Logs antigos]
Otimização DB: [Semanal]
```

## Troubleshooting

### Problemas Comuns

#### "Erro de conexão com banco"
1. Verifique credenciais
2. Teste conectividade
3. Verifique firewall
4. Reinicie serviços

#### "Email não enviado"
1. Teste configurações SMTP
2. Verifique credenciais
3. Confirme porta e TLS
4. Teste com email externo

#### "Backup falhou"
1. Verifique espaço em disco
2. Confirme permissões
3. Teste destino do backup
4. Verifique logs de erro

### Logs Importantes

```
Sistema: /var/log/sistema-rh/sistema.log
Erro: /var/log/sistema-rh/error.log
Acesso: /var/log/sistema-rh/access.log
Backup: /var/log/sistema-rh/backup.log
```

## Suporte

### Contatos
- **Email**: config-support@sistema-rh.com
- **Telefone**: (11) 1234-5678 ramal 3
- **Chat**: Disponível no sistema
- **Documentação**: https://docs.sistema-rh.com

### Horários
- **Segunda a Sexta**: 8h às 18h
- **Sábado**: 8h às 12h (urgências)
- **Domingo**: Apenas emergências

---

*Guia atualizado em Janeiro 2025*