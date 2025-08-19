#!/usr/bin/env python3
"""
Script para debugar problemas de cache de template
"""

import requests
import time

def check_template_content():
    """Verificar o conteúdo atual do template"""
    print("🔍 Verificando conteúdo do template...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar se a correção está presente
        if 'current_department == dept' in content:
            print("✅ Correção encontrada no template")
            return True
        elif 'current_department==dept' in content:
            print("❌ Erro ainda presente no template")
            return False
        else:
            print("⚠️  Linha de comparação não encontrada")
            return False
            
    except Exception as e:
        print(f"❌ Erro ao ler template: {e}")
        return False

def get_page_content():
    """Obter conteúdo da página"""
    print("🌐 Obtendo conteúdo da página...")
    
    url = "http://127.0.0.1:8000/ferias/calendario/"
    
    try:
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            print("✅ Página carregou com sucesso")
            return response.text
        else:
            print(f"❌ Erro {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Erro na requisição: {e}")
        return None

def analyze_page_content(content):
    """Analisar conteúdo da página"""
    if not content:
        return False
    
    print("🔍 Analisando conteúdo da página...")
    
    # Verificar se é uma página de erro
    error_indicators = [
        'TemplateSyntaxError',
        'Could not parse',
        'Exception',
        'Traceback',
        'Django Debug'
    ]
    
    for error in error_indicators:
        if error in content:
            print(f"❌ Erro encontrado: {error}")
            
            # Extrair linha do erro se possível
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if error in line:
                    print(f"   Linha {i}: {line.strip()}")
                    # Mostrar contexto
                    for j in range(max(0, i-2), min(len(lines), i+3)):
                        if j == i:
                            print(f">> {j}: {lines[j].strip()}")
                        else:
                            print(f"   {j}: {lines[j].strip()}")
                    break
            return False
    
    # Verificar se tem conteúdo esperado
    expected_content = [
        'Calendário de Férias',
        'calendar-hero',
        'controls-panel'
    ]
    
    found_content = []
    for expected in expected_content:
        if expected in content:
            found_content.append(expected)
            print(f"✅ Encontrado: {expected}")
        else:
            print(f"❌ Não encontrado: {expected}")
    
    return len(found_content) == len(expected_content)

def main():
    """Função principal"""
    print("🐛 Debug de Cache de Template Django")
    print("=" * 60)
    
    # 1. Verificar template no disco
    template_ok = check_template_content()
    
    print("\n" + "-" * 40)
    
    # 2. Obter conteúdo da página
    page_content = get_page_content()
    
    print("\n" + "-" * 40)
    
    # 3. Analisar conteúdo
    page_ok = analyze_page_content(page_content)
    
    print("\n" + "=" * 60)
    
    if template_ok and page_ok:
        print("🎉 SUCESSO! Template e página estão funcionando!")
        return True
    elif template_ok and not page_ok:
        print("⚠️  Template está correto, mas página tem problemas")
        print("\n🔧 Possíveis soluções:")
        print("  1. Reiniciar o servidor Django:")
        print("     Ctrl+C no terminal do servidor")
        print("     python manage.py runserver")
        print("  2. Limpar cache do Django (se configurado)")
        print("  3. Verificar se há outros templates com o mesmo nome")
        print("  4. Verificar configuração TEMPLATES no settings.py")
        return False
    elif not template_ok:
        print("❌ Template ainda tem problemas de sintaxe")
        print("\n🔧 Corrija o template primeiro")
        return False
    else:
        print("❌ Problemas múltiplos encontrados")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)