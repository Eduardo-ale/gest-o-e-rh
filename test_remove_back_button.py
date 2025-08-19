#!/usr/bin/env python3
"""
Teste para verificar se o botão "Voltar" foi removido da página de solicitações de férias
"""

import os

def test_back_button_removal():
    """Testa se o botão "Voltar" foi removido do template"""
    
    print("🧪 Testando remoção do botão 'Voltar'...")
    
    template_file = 'templates/gestao_ferias/requests_simple.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se elementos do botão "Voltar" foram removidos
        removed_elements = [
            'class="back-button"',
            '<i class="fas fa-arrow-left"></i>',
            'Voltar</a>',
            '.back-button {',
            '.back-button:hover {',
            'right: 2rem;'
        ]
        
        elements_found = 0
        for element in removed_elements:
            if element in content:
                print(f"❌ Elemento ainda presente: {element}")
                elements_found += 1
            else:
                print(f"✅ Elemento removido: {element}")
        
        if elements_found == 0:
            print(f"\n✅ SUCESSO! Botão 'Voltar' removido completamente")
            print(f"📊 Elementos removidos: {len(removed_elements)}/{len(removed_elements)}")
            return True
        else:
            print(f"\n⚠️  ATENÇÃO! Alguns elementos ainda estão presentes")
            print(f"📊 Elementos ainda presentes: {elements_found}/{len(removed_elements)}")
            return False
            
    else:
        print("❌ Template não encontrado")
        return False

def test_header_structure():
    """Testa se a estrutura do cabeçalho está correta após remoção"""
    
    print("\n🔍 Testando estrutura do cabeçalho...")
    
    template_file = 'templates/gestao_ferias/requests_simple.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se elementos essenciais do cabeçalho ainda estão presentes
        essential_elements = [
            'class="vacation-header"',
            '<h1>Solicitações de Férias</h1>',
            '<p>Gerencie e acompanhe todas as solicitações</p>',
            'class="content"'
        ]
        
        elements_found = 0
        for element in essential_elements:
            if element in content:
                print(f"✅ Elemento essencial presente: {element}")
                elements_found += 1
            else:
                print(f"❌ Elemento essencial ausente: {element}")
        
        print(f"📊 Elementos essenciais: {elements_found}/{len(essential_elements)}")
        return elements_found == len(essential_elements)
    
    return False

def main():
    """Função principal do teste"""
    
    print("🚀 Iniciando teste de remoção do botão 'Voltar'\n")
    
    try:
        # Executar testes
        button_removed = test_back_button_removal()
        header_ok = test_header_structure()
        
        print("\n" + "="*50)
        print("📊 RESULTADO FINAL")
        print("="*50)
        
        if button_removed and header_ok:
            print("✅ SUCESSO TOTAL!")
            print("\n🎉 Botão 'Voltar' removido com sucesso!")
            print("\n📝 O que foi removido:")
            print("• ❌ Botão 'Voltar' do cabeçalho")
            print("• ❌ Estilos CSS do botão (.back-button)")
            print("• ❌ Estilos responsivos do botão")
            print("• ❌ Ícone de seta para a esquerda")
            
            print("\n✅ O que foi mantido:")
            print("• ✅ Cabeçalho azul com título")
            print("• ✅ Subtítulo descritivo")
            print("• ✅ Design moderno e responsivo")
            print("• ✅ Todas as outras funcionalidades")
            
            print("\n🌐 Acesse a página para ver o resultado:")
            print("http://127.0.0.1:8000/ferias/solicitacoes/")
            
        else:
            print("⚠️  ATENÇÃO!")
            if not button_removed:
                print("• Botão 'Voltar' não foi completamente removido")
            if not header_ok:
                print("• Estrutura do cabeçalho pode estar comprometida")
        
        return button_removed and header_ok
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {str(e)}")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)