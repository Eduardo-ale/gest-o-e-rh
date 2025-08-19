#!/usr/bin/env python3
"""
Script para proteger o template do calendário contra alterações automáticas
"""

import os
import shutil
import time

def create_backup():
    """Criar backup do template corrigido"""
    source = 'templates/gestao_ferias/calendar.html'
    backup = 'templates/gestao_ferias/calendar_protected.html'
    
    try:
        shutil.copy2(source, backup)
        print(f"✅ Backup criado: {backup}")
        return True
    except Exception as e:
        print(f"❌ Erro ao criar backup: {e}")
        return False

def verify_template():
    """Verificar se o template está correto"""
    template_file = 'templates/gestao_ferias/calendar.html'
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Verificar se há erros de sintaxe
        if 'current_department==' in content:
            print("❌ ERRO: Sintaxe incorreta detectada!")
            return False
        elif 'current_department == dept' in content:
            print("✅ Sintaxe correta confirmada")
            return True
        else:
            print("⚠️  Linha de comparação não encontrada")
            return True
            
    except Exception as e:
        print(f"❌ Erro ao verificar template: {e}")
        return False

def restore_if_needed():
    """Restaurar template se necessário"""
    if not verify_template():
        print("🔧 Restaurando template correto...")
        
        source = 'templates/gestao_ferias/calendar_protected.html'
        target = 'templates/gestao_ferias/calendar.html'
        
        try:
            shutil.copy2(source, target)
            print("✅ Template restaurado com sucesso!")
            return True
        except Exception as e:
            print(f"❌ Erro ao restaurar template: {e}")
            return False
    
    return True

def monitor_template():
    """Monitorar o template por mudanças"""
    print("👁️  Monitorando template por alterações...")
    print("Pressione Ctrl+C para parar")
    
    try:
        while True:
            if not verify_template():
                print("🚨 ALTERAÇÃO DETECTADA! Restaurando...")
                restore_if_needed()
            
            time.sleep(5)  # Verificar a cada 5 segundos
            
    except KeyboardInterrupt:
        print("\n⏹️  Monitoramento interrompido")

def main():
    """Função principal"""
    print("🛡️  Proteção do Template do Calendário")
    print("=" * 50)
    
    # Criar backup
    backup_ok = create_backup()
    
    # Verificar estado atual
    template_ok = verify_template()
    
    if not template_ok:
        print("🔧 Template precisa ser corrigido...")
        restore_if_needed()
    
    print("\n📋 Opções:")
    print("1. Verificar template uma vez")
    print("2. Monitorar continuamente")
    print("3. Restaurar backup")
    print("4. Sair")
    
    try:
        choice = input("\nEscolha uma opção (1-4): ").strip()
        
        if choice == '1':
            verify_template()
        elif choice == '2':
            monitor_template()
        elif choice == '3':
            restore_if_needed()
        elif choice == '4':
            print("👋 Saindo...")
        else:
            print("❌ Opção inválida")
            
    except KeyboardInterrupt:
        print("\n👋 Saindo...")

if __name__ == '__main__':
    main()