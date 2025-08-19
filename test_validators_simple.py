#!/usr/bin/env python
"""
Teste simples dos validadores implementados
"""
import os
import sys
import django

# Configuração do Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')
django.setup()

from admissao.validators import DocumentValidator, CacheManager
from datetime import date, timedelta

def test_validators():
    """Testa os validadores implementados"""
    validator = DocumentValidator()
    
    print("=== Teste dos Validadores de CPF, PIS e Dados Bancários ===\n")
    
    # Teste CPF
    print("1. Testando validação de CPF:")
    cpfs_teste = [
        ('11144477735', True),
        ('111.444.777-35', True),
        ('11111111111', False),
        ('12345678901', False),
        ('', False),
    ]
    
    for cpf, esperado in cpfs_teste:
        resultado = validator.validate_cpf(cpf)
        status = "✓" if resultado == esperado else "✗"
        print(f"  {status} CPF: {cpf or 'vazio'} -> {resultado} (esperado: {esperado})")
    
    # Teste PIS
    print("\n2. Testando validação de PIS:")
    pis_teste = [
        ('17033259504', True),
        ('170.33259.50-4', True),
        ('11111111111', False),
        ('12345678901', False),
        ('', False),
    ]
    
    for pis, esperado in pis_teste:
        resultado = validator.validate_pis(pis)
        status = "✓" if resultado == esperado else "✗"
        print(f"  {status} PIS: {pis or 'vazio'} -> {resultado} (esperado: {esperado})")
    
    # Teste dados bancários
    print("\n3. Testando validação de dados bancários:")
    
    # Dados válidos
    dados_validos = {
        'bank_code': '001',
        'agency': '1234',
        'account': '567890',
        'account_type': 'corrente'
    }
    
    resultado, erro = validator.validate_bank_account(dados_validos)
    status = "✓" if resultado else "✗"
    print(f"  {status} Dados bancários válidos -> {resultado}")
    if erro:
        print(f"      Erro: {erro}")
    
    # Dados inválidos
    dados_invalidos = {
        'bank_code': '999',
        'agency': '1234',
        'account': '567890',
        'account_type': 'investimento'
    }
    
    resultado, erro = validator.validate_bank_account(dados_invalidos)
    status = "✓" if not resultado else "✗"
    print(f"  {status} Dados bancários inválidos -> {resultado}")
    if erro:
        print(f"      Erro: {erro}")
    
    # Teste validação completa
    print("\n4. Testando validação completa de dados:")
    
    dados_completos = {
        'cpf': '11144477735',
        'pis': '17033259504',
        'email': 'teste@exemplo.com',
        'phone': '11987654321',
        'birth_date': date.today() - timedelta(days=365 * 25),
        'base_salary': 2000.00,
        'bank_details': {
            'bank_code': '001',
            'agency': '1234',
            'account': '567890',
            'account_type': 'corrente'
        }
    }
    
    resultado, erros = validator.validate_complete_data(dados_completos)
    status = "✓" if resultado else "✗"
    print(f"  {status} Validação completa -> {resultado}")
    if erros:
        print("      Erros encontrados:")
        for erro in erros:
            print(f"        - {erro}")
    
    # Teste cache
    print("\n5. Testando sistema de cache:")
    
    # Testa CPF duas vezes para verificar cache
    cpf_teste = '11144477735'
    print(f"  Primeira validação CPF {cpf_teste}...")
    resultado1 = validator.validate_cpf(cpf_teste)
    
    print(f"  Segunda validação CPF {cpf_teste} (deve usar cache)...")
    resultado2 = validator.validate_cpf(cpf_teste)
    
    status = "✓" if resultado1 == resultado2 else "✗"
    print(f"  {status} Cache funcionando -> resultados iguais: {resultado1 == resultado2}")
    
    # Estatísticas do cache
    print("\n6. Estatísticas do cache:")
    stats = CacheManager.get_cache_stats()
    if 'error' in stats:
        print(f"  ⚠ Erro ao obter estatísticas: {stats['error']}")
    else:
        print(f"  Total de validações em cache: {stats.get('total_cached_validations', 0)}")
        print(f"  Validações CPF: {stats.get('cpf_validations', 0)}")
        print(f"  Validações PIS: {stats.get('pis_validations', 0)}")
        print(f"  Validações bancárias: {stats.get('bank_validations', 0)}")
    
    print("\n=== Teste concluído ===")

if __name__ == '__main__':
    test_validators()