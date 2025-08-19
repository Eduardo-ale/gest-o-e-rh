#!/usr/bin/env python3
"""
Teste para verificar problemas de JavaScript no template
"""

import re

def test_javascript_syntax():
    """Verificar sintaxe JavaScript no template"""
    print("🔍 Verificando JavaScript no template...")
    print("=" * 50)
    
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"✅ Arquivo lido: {len(content)} caracteres")
        
        # Verificar template literals
        template_literals = re.findall(r'innerHTML\s*=\s*`([^`]*)`', content, re.DOTALL)
        print(f"📊 Template literals encontrados: {len(template_literals)}")
        
        # Verificar se há template literals não fechados
        unclosed_literals = re.findall(r'innerHTML\s*=\s*`[^`]*$', content, re.MULTILINE)
        if unclosed_literals:
            print(f"❌ Template literals não fechados: {len(unclosed_literals)}")
            for literal in unclosed_literals:
                print(f"   {literal[:50]}...")
            return False
        else:
            print("✅ Todos os template literals estão fechados")
        
        # Verificar tags script
        script_opens = len(re.findall(r'<script[^>]*>', content))
        script_closes = len(re.findall(r'</script>', content))
        
        print(f"📊 Tags script: {script_opens} aberturas, {script_closes} fechamentos")
        
        if script_opens != script_closes:
            print("❌ Tags script desbalanceadas")
            return False
        else:
            print("✅ Tags script balanceadas")
        
        # Verificar blocos JavaScript
        js_blocks = re.findall(r'<script[^>]*>(.*?)</script>', content, re.DOTALL)
        print(f"📊 Blocos JavaScript encontrados: {len(js_blocks)}")
        
        # Verificar sintaxe básica de JavaScript
        for i, block in enumerate(js_blocks):
            print(f"\n🔍 Verificando bloco JavaScript {i+1}:")
            
            # Verificar parênteses balanceados
            open_parens = block.count('(')
            close_parens = block.count(')')
            print(f"   Parênteses: {open_parens} aberturas, {close_parens} fechamentos")
            
            # Verificar chaves balanceadas
            open_braces = block.count('{')
            close_braces = block.count('}')
            print(f"   Chaves: {open_braces} aberturas, {close_braces} fechamentos")
            
            # Verificar colchetes balanceados
            open_brackets = block.count('[')
            close_brackets = block.count(']')
            print(f"   Colchetes: {open_brackets} aberturas, {close_brackets} fechamentos")
            
            # Verificar template literals balanceados
            backticks = block.count('`')
            print(f"   Template literals: {backticks} backticks ({'par' if backticks % 2 == 0 else 'ímpar'})")
            
            if (open_parens != close_parens or 
                open_braces != close_braces or 
                open_brackets != close_brackets or 
                backticks % 2 != 0):
                print(f"   ❌ Bloco {i+1} tem problemas de sintaxe")
                return False
            else:
                print(f"   ✅ Bloco {i+1} parece correto")
        
        # Verificar se há código JavaScript fora das tags script
        # Remover blocos script do conteúdo
        content_without_scripts = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
        
        # Procurar por código JavaScript solto
        js_patterns = [
            r'function\s+\w+\s*\(',
            r'const\s+\w+\s*=',
            r'let\s+\w+\s*=',
            r'var\s+\w+\s*=',
            r'document\.',
            r'window\.',
            r'console\.',
            r'\.innerHTML\s*=',
            r'\.addEventListener\s*\(',
        ]
        
        loose_js = []
        for pattern in js_patterns:
            matches = re.findall(pattern, content_without_scripts)
            if matches:
                loose_js.extend(matches)
        
        if loose_js:
            print(f"\n⚠️  Código JavaScript fora de tags script: {len(loose_js)} ocorrências")
            for js in loose_js[:5]:  # Mostrar apenas os primeiros 5
                print(f"   {js}")
            if len(loose_js) > 5:
                print(f"   ... e mais {len(loose_js) - 5}")
            return False
        else:
            print("\n✅ Nenhum código JavaScript fora de tags script")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao verificar JavaScript: {str(e)}")
        return False

def main():
    """Executar teste"""
    print("🧪 Teste de JavaScript no Template")
    print("=" * 60)
    
    success = test_javascript_syntax()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 SUCESSO! JavaScript no template está correto!")
        print("✅ Todas as verificações passaram")
        print("🚀 O problema do código no rodapé deve estar resolvido")
        
        print("\n📋 Próximos passos:")
        print("1. Reinicie o servidor Django se necessário")
        print("2. Acesse http://127.0.0.1:8000/ferias/calendario/")
        print("3. Verifique se o rodapé não mostra mais código")
        print("4. Teste as funcionalidades JavaScript")
        
        return True
    else:
        print("❌ Problemas encontrados no JavaScript")
        print("Corrija os problemas antes de testar a página")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)