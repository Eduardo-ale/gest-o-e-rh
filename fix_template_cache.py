#!/usr/bin/env python3
"""
Script para corrigir problemas de cache de template Django
"""

import os
import sys
import shutil
import glob

def clear_python_cache():
    """Limpar cache Python (.pyc, __pycache__)"""
    print("🧹 Limpando cache Python...")
    
    # Encontrar e remover arquivos .pyc
    pyc_files = glob.glob('**/*.pyc', recursive=True)
    for file in pyc_files:
        try:
            os.remove(file)
            print(f"  Removido: {file}")
        except Exception as e:
            print(f"  Erro ao remover {file}: {e}")
    
    # Encontrar e remover diretórios __pycache__
    pycache_dirs = glob.glob('**/__pycache__', recursive=True)
    for dir_path in pycache_dirs:
        try:
            shutil.rmtree(dir_path)
            print(f"  Removido: {dir_path}")
        except Exception as e:
            print(f"  Erro ao remover {dir_path}: {e}")
    
    print("✅ Cache Python limpo")

def check_template_syntax():
    """Verificar sintaxe do template novamente"""
    print("🔍 Verificando sintaxe do template...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar sintaxe problemática
        if 'current_department==dept' in content:
            print("❌ ERRO: Sintaxe incorreta ainda presente!")
            print("   Encontrado: current_department==dept")
            print("   Deveria ser: current_department == dept")
            return False
        elif 'current_department == dept' in content:
            print("✅ Sintaxe correta encontrada")
            return True
        else:
            print("⚠️  Linha de comparação não encontrada")
            return True
            
    except Exception as e:
        print(f"❌ Erro ao ler template: {e}")
        return False

def create_simple_test_template():
    """Criar um template de teste simples"""
    print("🧪 Criando template de teste...")
    
    test_template = """{% extends 'base.html' %}
{% load static %}

{% block title %}Teste - Calendário de Férias{% endblock %}

{% block content %}
<div style="padding: 20px; text-align: center;">
    <h1>🎉 Template de Teste Funcionando!</h1>
    <p>Se você está vendo esta mensagem, o template está sendo carregado corretamente.</p>
    <p>Data/Hora: {{ now }}</p>
    
    <div style="margin: 20px 0; padding: 20px; background: #f0f8ff; border-radius: 10px;">
        <h2>Teste de Variáveis do Contexto:</h2>
        <p><strong>Ano:</strong> {{ year|default:"Não definido" }}</p>
        <p><strong>Mês:</strong> {{ month|default:"Não definido" }}</p>
        <p><strong>Tipo de Visualização:</strong> {{ view_type|default:"Não definido" }}</p>
        <p><strong>Departamentos:</strong> {{ departments|length|default:0 }} encontrados</p>
    </div>
    
    <div style="margin: 20px 0;">
        <h3>Próximos Passos:</h3>
        <ol style="text-align: left; display: inline-block;">
            <li>Se esta página carregou, o problema não é de sintaxe</li>
            <li>O problema pode ser no conteúdo do template principal</li>
            <li>Verifique se todas as variáveis estão sendo passadas corretamente</li>
            <li>Reinicie o servidor Django</li>
        </ol>
    </div>
    
    <a href="/ferias/" style="display: inline-block; margin: 10px; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px;">
        Voltar para Férias
    </a>
</div>
{% endblock %}"""
    
    backup_file = 'templates/gestao_ferias/calendar_backup.html'
    test_file = 'templates/gestao_ferias/calendar_test.html'
    
    try:
        # Fazer backup do template atual
        shutil.copy('templates/gestao_ferias/calendar.html', backup_file)
        print(f"✅ Backup criado: {backup_file}")
        
        # Criar template de teste
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(test_template)
        print(f"✅ Template de teste criado: {test_file}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar template de teste: {e}")
        return False

def show_instructions():
    """Mostrar instruções para o usuário"""
    print("\n" + "=" * 60)
    print("📋 INSTRUÇÕES PARA CORRIGIR O PROBLEMA")
    print("=" * 60)
    
    print("\n1. 🔄 REINICIAR O SERVIDOR DJANGO:")
    print("   - Pressione Ctrl+C no terminal onde o servidor está rodando")
    print("   - Execute novamente: python manage.py runserver")
    print("   - Aguarde o servidor inicializar completamente")
    
    print("\n2. 🧪 TESTAR COM TEMPLATE SIMPLES:")
    print("   - Um template de teste foi criado")
    print("   - Acesse: http://127.0.0.1:8000/ferias/calendario/")
    print("   - Se carregar, o problema não é de sintaxe")
    
    print("\n3. 🔍 VERIFICAR LOGS DO SERVIDOR:")
    print("   - Observe o terminal do servidor Django")
    print("   - Procure por erros ou warnings")
    print("   - Anote qualquer mensagem de erro")
    
    print("\n4. 🌐 TESTAR NO NAVEGADOR:")
    print("   - Limpe o cache do navegador (Ctrl+Shift+R)")
    print("   - Tente em modo incógnito/privado")
    print("   - Teste em outro navegador")
    
    print("\n5. 📁 VERIFICAR ARQUIVOS:")
    print("   - Template original: templates/gestao_ferias/calendar.html")
    print("   - Backup criado: templates/gestao_ferias/calendar_backup.html")
    print("   - Template teste: templates/gestao_ferias/calendar_test.html")
    
    print("\n6. 🔧 SE O PROBLEMA PERSISTIR:")
    print("   - Verifique se há outros servidores Django rodando")
    print("   - Confirme que está acessando a porta correta (8000)")
    print("   - Verifique permissões dos arquivos de template")

def main():
    """Função principal"""
    print("🔧 Correção de Cache de Template Django")
    print("=" * 60)
    
    # 1. Limpar cache Python
    clear_python_cache()
    
    print("\n" + "-" * 40)
    
    # 2. Verificar sintaxe do template
    syntax_ok = check_template_syntax()
    
    print("\n" + "-" * 40)
    
    # 3. Criar template de teste
    test_created = create_simple_test_template()
    
    # 4. Mostrar instruções
    show_instructions()
    
    print("\n" + "=" * 60)
    if syntax_ok and test_created:
        print("✅ PREPARAÇÃO CONCLUÍDA!")
        print("🚀 Agora siga as instruções acima para resolver o problema")
        return True
    else:
        print("❌ Problemas encontrados durante a preparação")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)