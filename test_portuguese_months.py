#!/usr/bin/env python3
"""
Teste para verificar se os nomes dos meses estão em português no calendário de férias
"""

import os

def test_portuguese_months_in_view():
    """Testa se os nomes dos meses em português foram implementados na view"""
    
    print("🧪 Testando nomes dos meses em português na view...")
    
    views_file = 'gestao_ferias/web_views.py'
    if os.path.exists(views_file):
        with open(views_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se os nomes dos meses em português estão na view
        portuguese_months = [
            'Janeiro', 'Fevereiro', 'Março', 'Abril',
            'Maio', 'Junho', 'Julho', 'Agosto',
            'Setembro', 'Outubro', 'Novembro', 'Dezembro'
        ]
        
        found_months = 0
        for month in portuguese_months:
            if month in content:
                print(f"✅ Mês em português encontrado: {month}")
                found_months += 1
            else:
                print(f"❌ Mês não encontrado: {month}")
        
        # Verificar se a função get_month_name_pt foi criada
        if 'def get_month_name_pt(month_num):' in content:
            print("✅ Função get_month_name_pt criada")
        else:
            print("❌ Função get_month_name_pt não encontrada")
        
        # Verificar se não está mais usando calendar.month_name
        if 'calendar.month_name[month]' not in content:
            print("✅ Removido uso de calendar.month_name (inglês)")
        else:
            print("❌ Ainda usando calendar.month_name (inglês)")
        
        print(f"📊 Meses em português na view: {found_months}/{len(portuguese_months)}")
        return found_months == len(portuguese_months)
    
    return False

def test_portuguese_months_in_template():
    """Testa se os nomes dos meses em português foram implementados no template"""
    
    print("\n🎨 Testando nomes dos meses em português no template...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar se os nomes dos meses em português estão no template
        portuguese_months = [
            'Janeiro', 'Fevereiro', 'Março', 'Abril',
            'Maio', 'Junho', 'Julho', 'Agosto',
            'Setembro', 'Outubro', 'Novembro', 'Dezembro'
        ]
        
        found_months = 0
        for month in portuguese_months:
            if month in content:
                print(f"✅ Mês em português no template: {month}")
                found_months += 1
            else:
                print(f"❌ Mês não encontrado no template: {month}")
        
        # Verificar se não está mais usando o filtro date:"F" que retorna em inglês
        if 'month_group.grouper|date:"F"' not in content:
            print("✅ Removido filtro date:'F' (inglês)")
        else:
            print("❌ Ainda usando filtro date:'F' (inglês)")
        
        # Verificar se está usando condicionais para os meses
        if '{% if month_group.grouper == 1 %}Janeiro' in content:
            print("✅ Usando condicionais para meses em português")
        else:
            print("❌ Condicionais para meses não encontradas")
        
        print(f"📊 Meses em português no template: {found_months}/{len(portuguese_months)}")
        return found_months == len(portuguese_months)
    
    return False

def test_no_english_months():
    """Testa se não há mais referências a meses em inglês"""
    
    print("\n🔍 Verificando se não há mais meses em inglês...")
    
    files_to_check = [
        'gestao_ferias/web_views.py',
        'templates/gestao_ferias/calendar.html'
    ]
    
    english_months = [
        'January', 'February', 'March', 'April',
        'May', 'June', 'July', 'August',
        'September', 'October', 'November', 'December'
    ]
    
    all_clean = True
    
    for file_path in files_to_check:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            found_english = 0
            for month in english_months:
                if month in content:
                    print(f"⚠️  Mês em inglês ainda presente em {file_path}: {month}")
                    found_english += 1
                    all_clean = False
            
            if found_english == 0:
                print(f"✅ Arquivo limpo de meses em inglês: {file_path}")
    
    return all_clean

def main():
    """Função principal do teste"""
    
    print("🚀 Iniciando testes de localização dos meses para português\n")
    
    try:
        # Executar testes
        view_ok = test_portuguese_months_in_view()
        template_ok = test_portuguese_months_in_template()
        no_english = test_no_english_months()
        
        print("\n" + "="*60)
        print("📊 RESULTADO FINAL")
        print("="*60)
        
        if view_ok and template_ok and no_english:
            print("✅ LOCALIZAÇÃO CONCLUÍDA COM SUCESSO!")
            print("\n🎉 Meses convertidos para português brasileiro!")
            
            print("\n📝 Alterações realizadas:")
            print("• ✅ View atualizada com nomes em português")
            print("• ✅ Template atualizado com condicionais")
            print("• ✅ Removido uso de calendar.month_name (inglês)")
            print("• ✅ Removido filtro date:'F' (inglês)")
            print("• ✅ Função get_month_name_pt criada")
            
            print("\n🗓️ Meses agora em português:")
            months = [
                'Janeiro', 'Fevereiro', 'Março', 'Abril',
                'Maio', 'Junho', 'Julho', 'Agosto',
                'Setembro', 'Outubro', 'Novembro', 'Dezembro'
            ]
            for i, month in enumerate(months, 1):
                print(f"• {i:2d}. {month}")
            
            print("\n🌐 Teste no navegador:")
            print("http://127.0.0.1:8000/ferias/calendario/")
            print("Os meses agora devem aparecer em português!")
            
        else:
            print("⚠️  LOCALIZAÇÃO PARCIAL")
            if not view_ok:
                print("• View precisa de ajustes")
            if not template_ok:
                print("• Template precisa de ajustes")
            if not no_english:
                print("• Ainda há referências em inglês")
        
        return view_ok and template_ok and no_english
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {str(e)}")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)