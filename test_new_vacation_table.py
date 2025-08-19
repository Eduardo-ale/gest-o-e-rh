#!/usr/bin/env python3
"""
Teste para verificar se a nova tabela de férias está funcionando
"""

import os

def check_files():
    """Verifica se os arquivos da nova tabela foram criados"""
    
    print("🔍 Verificando arquivos da nova tabela...")
    
    files_to_check = [
        ('CSS da Nova Tabela', 'static/css/new-vacation-table.css'),
        ('Template Atualizado', 'templates/gestao_ferias/requests.html')
    ]
    
    all_good = True
    
    for name, file_path in files_to_check:
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            print(f"✅ {name}: {file_path} ({file_size} bytes)")
            
            # Verifica conteúdo específico
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            if file_path.endswith('.css'):
                if 'new-vacation-table' in content and 'vacation-table' in content:
                    print(f"   ✅ CSS contém classes da nova tabela")
                else:
                    print(f"   ⚠️ CSS pode estar incompleto")
                    all_good = False
                    
            elif file_path.endswith('.html'):
                if 'new-vacation-table' in content and 'vacation-table' in content:
                    print(f"   ✅ Template usa a nova estrutura")
                else:
                    print(f"   ⚠️ Template pode não estar atualizado")
                    all_good = False
        else:
            print(f"❌ {name}: {file_path} - Arquivo não encontrado")
            all_good = False
    
    return all_good

def check_template_structure():
    """Verifica a estrutura do template"""
    
    print("\n🏗️ Verificando estrutura do template...")
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = [
        ('Nova Tabela Container', 'class="new-vacation-table"' in content),
        ('Tabela Principal', 'class="vacation-table"' in content),
        ('Colunas Definidas', 'col-employee' in content and 'col-period' in content),
        ('Componente Funcionário', 'employee-cell' in content),
        ('Componente Status', 'status-badge' in content),
        ('Botões de Ação', 'action-buttons' in content),
        ('CSS Carregado', 'new-vacation-table.css' in content),
        ('Sem JS Antigo', 'table-alignment-definitive.js' not in content)
    ]
    
    all_passed = True
    
    for check_name, check_result in checks:
        status = "✅ PASS" if check_result else "❌ FAIL"
        print(f"   {status} {check_name}")
        if not check_result:
            all_passed = False
    
    return all_passed

def generate_instructions():
    """Gera instruções para testar"""
    
    print("\n" + "="*60)
    print("📋 INSTRUÇÕES PARA TESTAR A NOVA TABELA")
    print("="*60)
    
    print("""
🚀 COMO TESTAR:

1. Acesse a página:
   http://127.0.0.1:8000/ferias/solicitacoes/

2. Verifique se a tabela tem:
   ✅ Colunas alinhadas corretamente
   ✅ Larguras fixas (não muda ao redimensionar)
   ✅ Avatar do funcionário (círculo azul com inicial)
   ✅ Status com cores (verde, amarelo, vermelho)
   ✅ Botões de ação pequenos e alinhados
   ✅ Design limpo e moderno

3. Teste responsividade:
   - Redimensione a janela
   - A tabela deve manter o alinhamento
   - Em telas pequenas, deve aparecer scroll horizontal

4. Verifique no DevTools (F12):
   - Aba Network: new-vacation-table.css deve carregar
   - Aba Elements: deve ter class="new-vacation-table"
   - Console: não deve ter erros

🎯 RESULTADO ESPERADO:

┌─────────────────────────────┬──────────────────┬────────┬──────────┬───────────┬─────────────────┬──────────┐
│ 👤 Funcionário 5            │ 12/12/2025...    │   21   │ Férias   │ APROVADA  │ 14/08/2024     │ 👁️ ✅ ❌  │
│    EMP005                   │                  │  dias  │          │           │ 16:07          │          │
├─────────────────────────────┼──────────────────┼────────┼──────────┼───────────┼─────────────────┼──────────┤
│ 👤 Funcionário 5            │ 02/12/2025...    │   16   │ Férias   │ PENDENTE  │ 14/08/2024     │ 👁️ ✅ ❌  │
│    EMP005                   │                  │  dias  │          │           │ 16:07          │          │
└─────────────────────────────┴──────────────────┴────────┴──────────┴───────────┴─────────────────┴──────────┘

🔧 CARACTERÍSTICAS DA NOVA TABELA:

✅ Estrutura completamente nova (criada do zero)
✅ CSS isolado sem interferências externas
✅ Larguras fixas em pixels para cada coluna
✅ Design moderno e limpo
✅ Responsiva com scroll horizontal
✅ Sem dependência de JavaScript
✅ Compatível com todos os navegadores
✅ Fácil manutenção e customização

🚨 SE AINDA HOUVER PROBLEMAS:

1. Limpe o cache: Ctrl+Shift+R
2. Teste em modo incógnito: Ctrl+Shift+N
3. Verifique se o arquivo CSS foi criado
4. Verifique se não há erros no console

A nova tabela foi criada completamente do zero, sem usar
nenhum código da tabela anterior, garantindo alinhamento
perfeito e sem conflitos.
""")

if __name__ == '__main__':
    print("🧪 TESTE DA NOVA TABELA DE FÉRIAS")
    print("="*50)
    
    # Verifica arquivos
    files_ok = check_files()
    
    # Verifica estrutura
    structure_ok = check_template_structure()
    
    # Resultado final
    print(f"\n🏁 RESULTADO FINAL:")
    
    if files_ok and structure_ok:
        print("✅ Todos os testes passaram!")
        print("🎉 A nova tabela está pronta para uso!")
    else:
        print("⚠️ Alguns problemas foram encontrados.")
        print("🔧 Verifique os itens marcados como FAIL acima.")
    
    # Gera instruções
    generate_instructions()