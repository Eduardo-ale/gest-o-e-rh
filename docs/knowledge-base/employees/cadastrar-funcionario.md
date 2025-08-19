# Como Cadastrar um Novo Funcionário

## Visão Geral

Este guia detalha o processo completo de cadastro de um novo funcionário no sistema, desde a coleta de informações até a finalização do cadastro e integração com outros módulos.

## Pré-requisitos

- Acesso ao sistema com perfil de RH ou Administrador
- Documentos do funcionário coletados
- Definição de cargo, departamento e salário
- Aprovação da contratação

## Passo a Passo

### 1. Acessando a Tela de Cadastro

1. **Faça login** no sistema
2. **Navegue** para o menu "Funcionários"
3. **Clique** em "Novo Funcionário" (botão azul no canto superior direito)
4. **Aguarde** o carregamento do formulário

### 2. Preenchendo Dados Pessoais

#### Informações Básicas
- **Nome Completo**: Digite o nome completo sem abreviações
- **CPF**: Insira apenas números (validação automática)
- **RG**: Número e órgão expedidor
- **Data de Nascimento**: Use o seletor de data
- **Estado Civil**: Selecione da lista suspensa
- **Sexo**: Masculino, Feminino ou Não informado

#### Contato
- **Email**: Email principal (será usado para login)
- **Telefone**: Número com DDD
- **Celular**: Número com DDD (obrigatório)
- **Email Alternativo**: Opcional

#### Endereço
- **CEP**: Digite o CEP para preenchimento automático
- **Logradouro**: Rua, avenida, etc.
- **Número**: Número da residência
- **Complemento**: Apartamento, bloco, etc. (opcional)
- **Bairro**: Nome do bairro
- **Cidade**: Nome da cidade
- **Estado**: Selecione da lista
- **País**: Brasil (padrão)

### 3. Dados Profissionais

#### Informações do Cargo
- **Código do Funcionário**: Gerado automaticamente ou manual
- **Data de Admissão**: Data de início do contrato
- **Cargo**: Selecione da lista ou cadastre novo
- **Departamento**: Selecione da lista
- **Centro de Custo**: Para controle contábil
- **Gestor Direto**: Selecione o responsável

#### Informações Salariais
- **Salário Base**: Valor mensal
- **Tipo de Contrato**: CLT, PJ, Estágio, etc.
- **Jornada de Trabalho**: Horas semanais
- **Horário de Trabalho**: Horário padrão
- **Vale Transporte**: Sim/Não
- **Vale Refeição**: Valor se aplicável
- **Plano de Saúde**: Sim/Não

### 4. Dados Bancários

#### Conta Salário
- **Banco**: Código ou nome do banco
- **Agência**: Número da agência
- **Conta**: Número da conta
- **Tipo de Conta**: Corrente ou Poupança
- **PIX**: Chave PIX (opcional)

#### Validação Automática
O sistema valida automaticamente:
- Existência do banco
- Formato da agência e conta
- Dígitos verificadores

### 5. Documentos Trabalhistas

#### Informações Obrigatórias
- **PIS/PASEP**: Número do PIS
- **CTPS**: Número e série
- **Título de Eleitor**: Número e zona
- **Certificado Militar**: Para homens
- **CNH**: Se aplicável

#### Upload de Documentos
1. **Clique** em "Anexar Documento"
2. **Selecione** o tipo de documento
3. **Faça upload** do arquivo (PDF, JPG, PNG)
4. **Adicione** uma descrição se necessário

### 6. Informações Adicionais

#### Dados Familiares
- **Nome da Mãe**: Nome completo
- **Nome do Pai**: Nome completo (opcional)
- **Estado Civil**: Detalhes do cônjuge se casado

#### Contatos de Emergência
- **Nome**: Pessoa para contato
- **Parentesco**: Relação com o funcionário
- **Telefone**: Número para emergências
- **Email**: Email de contato

#### Informações Médicas
- **Tipo Sanguíneo**: Se conhecido
- **Alergias**: Informações relevantes
- **Medicamentos**: Uso contínuo
- **Observações**: Outras informações médicas

### 7. Configurações de Sistema

#### Acesso ao Sistema
- **Nome de Usuário**: Gerado automaticamente ou personalizado
- **Email de Login**: Geralmente o email principal
- **Perfil de Acesso**: Colaborador, Gestor, RH
- **Permissões Especiais**: Se aplicável

#### Configurações de Ponto
- **Dispositivo de Ponto**: Se usa biometria ou cartão
- **Horário Flexível**: Sim/Não
- **Banco de Horas**: Participação
- **Horas Extras**: Autorização

### 8. Revisão e Validação

#### Verificação Automática
O sistema verifica:
- **CPF válido** e não duplicado
- **PIS válido** e não duplicado
- **Email único** no sistema
- **Dados bancários** válidos
- **Campos obrigatórios** preenchidos

#### Revisão Manual
1. **Confira** todos os dados inseridos
2. **Verifique** documentos anexados
3. **Valide** informações salariais
4. **Confirme** configurações de acesso

### 9. Finalização do Cadastro

#### Salvando o Cadastro
1. **Clique** em "Salvar Funcionário"
2. **Aguarde** a validação dos dados
3. **Confirme** se aparecer algum alerta
4. **Anote** o código do funcionário gerado

#### Integrações Automáticas
Após salvar, o sistema:
- **Cria** usuário de acesso
- **Configura** perfil de ponto
- **Integra** com folha de pagamento
- **Envia** email de boas-vindas
- **Gera** crachá (se configurado)

## Validações e Regras

### Campos Obrigatórios
- Nome completo
- CPF
- Data de nascimento
- Email
- Telefone
- Endereço completo
- Data de admissão
- Cargo
- Departamento
- Salário base
- Dados bancários

### Validações Automáticas
- **CPF**: Dígitos verificadores e unicidade
- **PIS**: Formato e dígitos verificadores
- **Email**: Formato válido e unicidade
- **CEP**: Formato e existência
- **Banco**: Código válido
- **Conta**: Formato correto

### Regras de Negócio
- Data de admissão não pode ser futura
- Salário deve ser maior que zero
- Funcionário menor de idade precisa de responsável
- Estrangeiros precisam de documentos específicos

## Erros Comuns e Soluções

### "CPF já cadastrado"
**Causa**: CPF já existe no sistema
**Solução**: 
1. Verifique se não é recontratação
2. Consulte cadastro existente
3. Se necessário, desative cadastro anterior

### "Dados bancários inválidos"
**Causa**: Banco, agência ou conta incorretos
**Solução**:
1. Confirme dados com o funcionário
2. Consulte site do banco
3. Use validador online se necessário

### "Email já em uso"
**Causa**: Email já cadastrado para outro usuário
**Solução**:
1. Use email alternativo
2. Adicione número ao email
3. Consulte com funcionário

### "Erro ao enviar email de boas-vindas"
**Causa**: Problema no servidor de email
**Solução**:
1. Verifique configurações de email
2. Reenvie manualmente
3. Contate suporte técnico

## Após o Cadastro

### Verificações Necessárias
1. **Teste** login do funcionário
2. **Confirme** recebimento do email
3. **Verifique** integração com ponto
4. **Valide** dados na folha

### Próximos Passos
1. **Agende** exame médico admissional
2. **Prepare** documentos contratuais
3. **Configure** benefícios
4. **Planeje** integração/treinamento

### Documentação
1. **Imprima** ficha cadastral
2. **Arquive** documentos físicos
3. **Atualize** organograma
4. **Comunique** admissão aos gestores

## Dicas e Boas Práticas

### Preparação
- **Colete** todos os documentos antes de iniciar
- **Valide** informações com o funcionário
- **Defina** código do funcionário seguindo padrão
- **Prepare** email corporativo se necessário

### Durante o Cadastro
- **Salve** periodicamente para não perder dados
- **Use** validações automáticas
- **Anexe** documentos em boa qualidade
- **Preencha** campos opcionais quando relevante

### Após o Cadastro
- **Faça** backup dos dados
- **Teste** todas as integrações
- **Comunique** cadastro aos envolvidos
- **Agende** follow-up com funcionário

## Integrações

### Sistemas Conectados
- **Controle de Ponto**: Configuração automática
- **Folha de Pagamento**: Inclusão na próxima folha
- **Benefícios**: Ativação conforme política
- **eSocial**: Preparação para envio

### APIs Externas
- **Receita Federal**: Validação de CPF
- **Bancos**: Validação de contas
- **Correios**: Validação de CEP
- **RAIS**: Consulta de PIS

## Relatórios Relacionados

### Relatórios Disponíveis
- **Funcionários Cadastrados**: Lista completa
- **Admissões do Período**: Por data
- **Dados Incompletos**: Pendências
- **Validações Pendentes**: Erros a corrigir

### Exportações
- **Excel**: Para análise externa
- **PDF**: Para arquivo físico
- **CSV**: Para importação em outros sistemas

## Suporte

### Quando Solicitar Ajuda
- Erro persistente no cadastro
- Problema com validações
- Integração não funcionando
- Dúvida sobre campos específicos

### Como Solicitar
- **Email**: core.ms.suporteti@gmail.com
- **Telefone**: (67) 3378-3556
- **Chat**: Disponível no sistema
- **Ticket**: Sistema interno de chamados

### Informações para Fornecer
- Código do funcionário (se gerado)
- Mensagem de erro completa
- Dados que estavam sendo inseridos
- Prints da tela se necessário

---

**📝 Última atualização**: Janeiro 2025
**👤 Autor**: Equipe de Documentação
**⏱️ Tempo de leitura**: 15 minutos