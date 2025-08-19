#!/usr/bin/env python3
"""
Teste simples para verificar se a sintaxe do template está correta
"""

import re

def test_template_syntax():
    """Verificar se a sintaxe do template Django está correta"""
    print("🔧 Verificando sintaxe do template...")
    print("=" * 50)
    
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"✅ Arquivo lido: {len(content)} caracteres")
        
        # Verificar se há comparações sem espaços (sintaxe incorreta)
        incorrect_comparisons = re.findall(r'{%\s*if\s+\w+==\w+\s*%}', content)
        if incorrect_comparisons:
            print(f"❌ Encontradas {len(incorrect_comparisons)} comparações com sintaxe incorreta:")
            for comp in incorrect_comparisons:
                print(f"   {comp}")
            return False
        else:
            print("✅ Nenhuma comparação com sintaxe incorreta encontrada")
        
        # Verificar se há comparações corretas (com espaços)
        correct_comparisons = re.findall(r'{%\s*if\s+\w+\s+==\s+\w+\s*%}', content)
        if correct_comparisons:
            print(f"✅ Encontradas {len(correct_comparisons)} comparações com sintaxe correta:")
            for comp in correct_comparisons:
                print(f"   {comp}")
        
        # Verificar estrutura básica do template
        checks = [
            ('{% extends', 'Herança de template'),
            ('{% load static %}', 'Carregamento de static'),
            ('{% block content %}', 'Bloco de conteúdo'),
            ('{% endblock %}', 'Fechamento de bloco'),
            ('calendar-hero', 'Seção hero'),
            ('controls-panel', 'Painel de controles'),
            ('calendar-content', 'Conteúdo do calendário')
        ]
        
        print("\n🔍 Verificando estrutura do template:")
        all_present = True
        for check, description in checks:
            if check in content:
                print(f"✅ {description}")
            else:
                print(f"❌ {description} - não encontrado")
                all_present = False
        
        # Verificar tags Django balanceadas
        print("\n🏷️  Verificando tags Django:")
        
        # Contar tags de abertura e fechamento
        for_tags = len(re.findall(r'{%\s*for\s+', content))
        endfor_tags = len(re.findall(r'{%\s*endfor\s*%}', content))
        
        if_tags = len(re.findall(r'{%\s*if\s+', content))
        endif_tags = len(re.findall(r'{%\s*endif\s*%}', content))
        
        with_tags = len(re.findall(r'{%\s*with\s+', content))
        endwith_tags = len(re.findall(r'{%\s*endwith\s*%}', content))
        
        print(f"   For loops: {for_tags} aberturas, {endfor_tags} fechamentos")
        print(f"   If statements: {if_tags} aberturas, {endif_tags} fechamentos")
        print(f"   With statements: {with_tags} aberturas, {endwith_tags} fechamentos")
        
        tags_balanced = (for_tags == endfor_tags and 
                        if_tags == endif_tags and 
                        with_tags == endwith_tags)
        
        if tags_balanced:
            print("✅ Todas as tags Django estão balanceadas")
        else:
            print("❌ Tags Django desbalanceadas")
            all_present = False
        
        return all_present
        
    except FileNotFoundError:
        print(f"❌ Arquivo não encontrado: {template_file}")
        return False
    except Exception as e:
        print(f"❌ Erro ao verificar template: {str(e)}")
        return False

def main():
    """Executar teste"""
    print("🧪 Teste de Sintaxe do Template Django")
    print("=" * 60)
    
    success = test_template_syntax()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 SUCESSO! Template está com sintaxe correta!")
        print("✅ Todas as verificações passaram")
        print("🚀 A página deve carregar sem erros de sintaxe")
        
        print("\n📋 Próximos passos:")
        print("1. Acesse http://127.0.0.1:8000/ferias/calendario/")
        print("2. Verifique se a página carrega corretamente")
        print("3. Teste as funcionalidades do calendário")
        
        return True
    else:
        print("❌ Problemas encontrados no template")
        print("Corrija os problemas antes de testar a página")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)