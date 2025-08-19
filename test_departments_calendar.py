#!/usr/bin/env python3
"""
Teste para verificar se os departamentos específicos estão sendo exibidos no calendário
"""

import os

def test_departments_in_view():
    """Testa se os departamentos específicos foram implementados na view"""
    
    print("🧪 Testando departamentos específicos na view...")
    
    views_file = 'gestao_ferias/web_views.py'
    if os.path.exists(views_file):
        with open(views_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se os departamentos específicos estão na view
        expected_departments = [
            'Médicos',
            'Enfermeiros', 
            'TARMS',
            'TARMS Urgência',
            'T.I',
            'Gestores',
            'Administrativo'
        ]
        
        found_departments = 0
        for dept in expected_departments:
            if f"'{dept}'" in content:
                print(f"✅ Departamento encontrado: {dept}")
                found_departments += 1
            else:
                print(f"❌ Departamento não encontrado: {dept}")
        
        # Verificar se não está mais usando query dinâmica
        if 'VacationRequest.objects.filter(' not in content or 'values_list(\'employee__department\'' not in content:
            print("✅ Removida query dinâmica de departamentos")
        else:
            print("❌ Ainda usando query dinâmica de departamentos")
        
        # Verificar se a lista está definida corretamente
        if 'departments = [' in content:
            print("✅ Lista de departamentos definida corretamente")
        else:
            print("❌ Lista de departamentos não encontrada")
        
        print(f"📊 Departamentos encontrados: {found_departments}/{len(expected_departments)}")
        return found_departments == len(expected_departments)
    
    return False

def test_departments_in_template():
    """Testa se o template está preparado para exibir os departamentos"""
    
    print("\n🎨 Testando template para departamentos...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar elementos do template relacionados a departamentos
        template_elements = [
            'Todos os Departamentos',
            '{% for dept in departments %}',
            'option value="{{ dept }}"',
            'filterByDepartment',
            'current_department',
            'class="filter-select"'
        ]
        
        found_elements = 0
        for element in template_elements:
            if element in content:
                print(f"✅ Elemento do template: {element}")
                found_elements += 1
            else:
                print(f"❌ Elemento não encontrado: {element}")
        
        print(f"📊 Elementos do template: {found_elements}/{len(template_elements)}")
        return found_elements >= len(template_elements) * 0.8
    
    return False

def test_no_generic_departments():
    """Testa se não há mais departamentos genéricos como 'Geral'"""
    
    print("\n🔍 Verificando se não há departamentos genéricos...")
    
    views_file = 'gestao_ferias/web_views.py'
    if os.path.exists(views_file):
        with open(views_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se não há departamentos genéricos
        generic_terms = ['Geral', 'Generic', 'Default', 'Padrão']
        
        found_generic = 0
        for term in generic_terms:
            if term in content:
                print(f"⚠️  Termo genérico encontrado: {term}")
                found_generic += 1
        
        if found_generic == 0:
            print("✅ Nenhum departamento genérico encontrado")
            return True
        else:
            print(f"❌ Encontrados {found_generic} termos genéricos")
            return False
    
    return False

def main():
    """Função principal do teste"""
    
    print("🚀 Iniciando testes dos departamentos específicos no calendário\n")
    
    try:
        # Executar testes
        view_ok = test_departments_in_view()
        template_ok = test_departments_in_template()
        no_generic = test_no_generic_departments()
        
        print("\n" + "="*60)
        print("📊 RESULTADO FINAL")
        print("="*60)
        
        if view_ok and template_ok and no_generic:
            print("✅ DEPARTAMENTOS ESPECÍFICOS IMPLEMENTADOS COM SUCESSO!")
            print("\n🎉 Dropdown agora mostra os departamentos corretos!")
            
            print("\n🏢 Departamentos disponíveis:")
            departments = [
                'Médicos',
                'Enfermeiros', 
                'TARMS',
                'TARMS Urgência',
                'T.I',
                'Gestores',
                'Administrativo'
            ]
            
            for i, dept in enumerate(departments, 1):
                print(f"• {i}. {dept}")
            
            print("\n📝 Alterações realizadas:")
            print("• ✅ Lista fixa de departamentos implementada")
            print("• ✅ Removida query dinâmica do banco")
            print("• ✅ Departamentos específicos da empresa")
            print("• ✅ Nomes corretos e organizados")
            
            print("\n🌐 Teste no navegador:")
            print("http://127.0.0.1:8000/ferias/calendario/")
            print("Clique no dropdown 'Todos os Departamentos' para ver a lista!")
            
        else:
            print("⚠️  IMPLEMENTAÇÃO PARCIAL")
            if not view_ok:
                print("• View precisa de ajustes nos departamentos")
            if not template_ok:
                print("• Template precisa de verificação")
            if not no_generic:
                print("• Ainda há termos genéricos")
        
        return view_ok and template_ok and no_generic
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {str(e)}")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)