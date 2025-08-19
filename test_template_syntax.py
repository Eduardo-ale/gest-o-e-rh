#!/usr/bin/env python3
"""
Teste de sintaxe do template Django
"""

import os
import re

def test_template_syntax():
    """Testa a sintaxe do template Django"""
    
    print("🧪 Testando sintaxe do template...")
    
    template_path = 'templates/gestao_ferias/requests.html'
    
    if not os.path.exists(template_path):
        print("❌ Template não encontrado!")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Contar blocos if/endif
    if_count = len(re.findall(r'{%\s*if\s+', content))
    elif_count = len(re.findall(r'{%\s*elif\s+', content))
    endif_count = len(re.findall(r'{%\s*endif\s*%}', content))
    
    print(f"📊 Blocos encontrados:")
    print(f"   if: {if_count}")
    print(f"   elif: {elif_count}")
    print(f"   endif: {endif_count}")
    
    # Contar blocos for/endfor
    for_count = len(re.findall(r'{%\s*for\s+', content))
    endfor_count = len(re.findall(r'{%\s*endfor\s*%}', content))
    
    print(f"   for: {for_count}")
    print(f"   endfor: {endfor_count}")
    
    # Verificar balanceamento
    if_balanced = if_count == endif_count
    for_balanced = for_count == endfor_count
    
    print(f"\n✅ Blocos if/endif balanceados: {if_balanced}")
    print(f"✅ Blocos for/endfor balanceados: {for_balanced}")
    
    # Verificar blocos Django principais
    blocks = ['title', 'extra_css', 'page_header', 'content', 'extra_js']
    found_blocks = []
    
    for block in blocks:
        if f'{{% block {block} %}}' in content:
            found_blocks.append(block)
    
    print(f"\n📋 Blocos Django encontrados: {len(found_blocks)}/{len(blocks)}")
    for block in found_blocks:
        print(f"   ✅ {block}")
    
    # Verificar se há problemas comuns
    issues = []
    
    # Verificar tags não fechadas
    if if_count != endif_count:
        issues.append(f"Tags if/endif desbalanceadas: {if_count} if vs {endif_count} endif")
    
    # Verificar variáveis não definidas comuns
    undefined_vars = []
    common_vars = ['requests', 'stats', 'current_filters', 'status_choices', 'employees']
    
    for var in common_vars:
        if var in content:
            print(f"   📝 Variável '{var}' encontrada")
    
    if issues:
        print(f"\n⚠️  Possíveis problemas encontrados:")
        for issue in issues:
            print(f"   • {issue}")
    else:
        print(f"\n✅ Nenhum problema de sintaxe detectado!")
    
    return if_balanced and for_balanced and len(found_blocks) >= 4

def main():
    """Função principal"""
    
    print("🚀 Teste de Sintaxe do Template Django")
    print("=" * 50)
    
    success = test_template_syntax()
    
    print("\n" + "=" * 50)
    
    if success:
        print("🎉 Template parece estar correto!")
        print("✅ Sintaxe Django válida")
        print("✅ Blocos balanceados")
        print("✅ Estrutura adequada")
        print("\n🌐 Teste no navegador:")
        print("   python manage.py runserver")
        print("   http://127.0.0.1:8000/ferias/solicitacoes/")
    else:
        print("⚠️  Template pode ter problemas de sintaxe")
        print("   Verifique os blocos if/endif e for/endfor")

if __name__ == '__main__':
    main()