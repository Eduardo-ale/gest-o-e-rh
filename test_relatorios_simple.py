#!/usr/bin/env python
"""
Teste simples para verificar se a correção dos relatórios funcionou
"""
import os
import sys

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_rh.settings')

import django
django.setup()

def test_imports():
    """Testa se os imports funcionam sem erro de campo"""
    print("🔍 Testando imports dos modelos...")
    
    try:
        # Testar import das views
        from relatorios_gerenciais.views import dashboard_gerencial
        print("✅ Import das views OK")
        
        # Testar import dos services
        from relatorios_gerenciais.services import CalculadoraIndicadores
        print("✅ Import dos services OK")
        
        # Testar import dos models
        from relatorios_gerenciais.models import IndicadorGerencial
        print("✅ Import dos models OK")
        
        # Testar import do Employee
        from authentication.models import Employee
        print("✅ Import do Employee OK")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no import: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_field_access():
    """Testa se o acesso aos campos funciona"""
    print("\n🔍 Testando acesso aos campos...")
    
    try:
        from authentication.models import Employee
        
        # Testar se o campo 'department' existe
        field_names = [field.name for field in Employee._meta.get_fields()]
        
        if 'department' in field_names:
            print("✅ Campo 'department' encontrado no modelo Employee")
        else:
            print("❌ Campo 'department' NÃO encontrado no modelo Employee")
            print(f"   Campos disponíveis: {field_names}")
            return False
        
        # Testar query simples
        try:
            # Isso deve funcionar sem erro
            departments = Employee.objects.values_list('department', flat=True).distinct()
            print("✅ Query no campo 'department' funcionou")
            print(f"   Departamentos encontrados: {list(departments)}")
        except Exception as e:
            print(f"❌ Erro na query do campo 'department': {str(e)}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Erro no teste de campos: {str(e)}")
        return False

def test_calculadora():
    """Testa se a calculadora de indicadores funciona"""
    print("\n🔍 Testando calculadora de indicadores...")
    
    try:
        from relatorios_gerenciais.services import CalculadoraIndicadores
        from datetime import date
        
        calc = CalculadoraIndicadores()
        
        # Testar cálculo simples
        data_inicio = date(2024, 1, 1)
        data_fim = date(2024, 1, 31)
        
        resultado = calc.calcular_absenteismo(data_inicio, data_fim)
        print("✅ Cálculo de absenteísmo funcionou")
        print(f"   Resultado: {resultado}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro na calculadora: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("🚀 Iniciando testes simples de correção dos relatórios...\n")
    
    # Teste 1: Imports
    test1_ok = test_imports()
    
    # Teste 2: Campos
    test2_ok = test_field_access()
    
    # Teste 3: Calculadora
    test3_ok = test_calculadora()
    
    print("\n" + "="*50)
    print("📊 RESUMO DOS TESTES:")
    print(f"   Imports: {'✅ OK' if test1_ok else '❌ FALHOU'}")
    print(f"   Acesso aos campos: {'✅ OK' if test2_ok else '❌ FALHOU'}")
    print(f"   Calculadora: {'✅ OK' if test3_ok else '❌ FALHOU'}")
    
    if test1_ok and test2_ok and test3_ok:
        print("\n🎉 SUCESSO! Correção dos relatórios funcionou!")
        print("\n💡 Agora você pode testar acessando: http://127.0.0.1:8000/relatorios/")
        sys.exit(0)
    else:
        print("\n⚠️  Ainda há problemas que precisam ser corrigidos.")
        sys.exit(1)