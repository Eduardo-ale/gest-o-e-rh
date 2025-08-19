#!/usr/bin/env python3
"""
Teste para verificar se a correção definitiva da tabela está funcionando
"""

import os

def check_static_files():
    """Verifica se os arquivos estáticos foram criados corretamente"""
    
    print("\n📁 Verificando arquivos estáticos...")
    
    files_to_check = [
        'static/css/table-alignment-definitive.css',
        'static/js/table-alignment-definitive.js'
    ]
    
    for file_path in files_to_check:
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            print(f"✅ {file_path} - {file_size} bytes")
            
            # Verifica conteúdo básico
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            if file_path.endswith('.css'):
                if 'table-layout: fixed' in content and 'width: 25%' in content:
                    print(f"   ✅ CSS contém regras de alinhamento")
                else:
                    print(f"   ⚠️ CSS pode estar incompleto")
                    
            elif file_path.endswith('.js'):
                if 'applyDefinitiveTableFix' in content and 'COLUMN_CONFIG' in content:
                    print(f"   ✅ JS contém funções de correção")
                else:
                    print(f"   ⚠️ JS pode estar incompleto")
        else:
            print(f"❌ {file_path} - Arquivo não encontrado")

if __name__ == '__main__':
    print("🚀 Iniciando teste da correção definitiva da tabela...\n")
    
    # Verifica arquivos estáticos primeiro
    check_static_files()
    
    print("\n" + "="*60)
    print("📋 RESUMO:")
    print("1. Verifique se todos os arquivos estáticos foram criados")
    print("2. Acesse http://127.0.0.1:8000/ferias/solicitacoes/")
    print("3. Abra o DevTools (F12) e verifique o console")
    print("4. Procure por mensagens como '🔧 Iniciando correção definitiva...'")
    print("5. Use o botão 'Corrigir Tabela' se necessário")
    print("6. A tabela deve ter colunas alinhadas corretamente")
    print("="*60)