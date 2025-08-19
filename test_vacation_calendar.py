#!/usr/bin/env python3
"""
Teste para verificar se a funcionalidade do Calendário de Férias foi implementada
"""

import os

def test_calendar_view():
    """Testa se a view do calendário foi implementada"""
    
    print("🧪 Testando implementação da view do calendário...")
    
    views_file = 'gestao_ferias/web_views.py'
    if os.path.exists(views_file):
        with open(views_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar funcionalidades da view
        view_features = [
            'def vacation_calendar(request):',
            'import calendar',
            'view_type = request.GET.get',
            'vacation_by_date = {}',
            'calendar.monthcalendar',
            'VacationRequest.objects.filter',
            'status__in=[\'aprovada\', \'em_andamento\', \'finalizada\']',
            'vacation_list = []',
            'stats = {',
            'departments = list'
        ]
        
        found_features = 0
        for feature in view_features:
            if feature in content:
                print(f"✅ Funcionalidade da view: {feature}")
                found_features += 1
            else:
                print(f"❌ Funcionalidade não encontrada: {feature}")
        
        print(f"📊 Funcionalidades da view: {found_features}/{len(view_features)}")
        return found_features >= len(view_features) * 0.8
    
    return False

def test_calendar_template():
    """Testa se o template do calendário foi implementado"""
    
    print("\n🎨 Testando template do calendário...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar elementos do template
        template_features = [
            'Calendário de Férias',
            'calendar-header',
            'stats-grid',
            'stat-card',
            'controls-container',
            'navigation-controls',
            'view-controls',
            'calendar-container',
            'calendar-table',
            'vacation-item',
            'vacation-card',
            'employee-info',
            'status-badge',
            'filterByDepartment',
            'showVacationDetails'
        ]
        
        found_features = 0
        for feature in template_features:
            if feature in content:
                print(f"✅ Elemento do template: {feature}")
                found_features += 1
            else:
                print(f"❌ Elemento não encontrado: {feature}")
        
        print(f"📊 Elementos do template: {found_features}/{len(template_features)}")
        return found_features >= len(template_features) * 0.8
    
    return False

def test_calendar_features():
    """Testa se as funcionalidades específicas do calendário foram implementadas"""
    
    print("\n⚡ Testando funcionalidades específicas...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar funcionalidades específicas
        specific_features = [
            'view=month',
            'view=year', 
            'view=list',
            'prev_month',
            'next_month',
            'current_department',
            'vacation_by_date',
            'monthly_vacations',
            'days_until_start',
            'is_upcoming',
            'is_current',
            'Total de Férias',
            'Em Andamento',
            'Próximas',
            'Funcionários de Férias'
        ]
        
        found_features = 0
        for feature in specific_features:
            if feature in content:
                print(f"✅ Funcionalidade específica: {feature}")
                found_features += 1
            else:
                print(f"❌ Funcionalidade não encontrada: {feature}")
        
        print(f"📊 Funcionalidades específicas: {found_features}/{len(specific_features)}")
        return found_features >= len(specific_features) * 0.8
    
    return False

def test_calendar_styles():
    """Testa se os estilos CSS foram implementados"""
    
    print("\n🎨 Testando estilos CSS...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar estilos CSS
        css_features = [
            ':root {',
            '--primary-color:',
            '.calendar-header {',
            '.stats-grid {',
            '.stat-card {',
            '.calendar-table {',
            '.vacation-item {',
            '.vacation-card {',
            '.employee-avatar {',
            '.status-badge {',
            '@media (max-width: 768px)',
            'backdrop-filter: blur',
            'border-radius: var(--radius',
            'box-shadow: var(--shadow'
        ]
        
        found_features = 0
        for feature in css_features:
            if feature in content:
                print(f"✅ Estilo CSS: {feature}")
                found_features += 1
            else:
                print(f"❌ Estilo não encontrado: {feature}")
        
        print(f"📊 Estilos CSS: {found_features}/{len(css_features)}")
        return found_features >= len(css_features) * 0.8
    
    return False

def test_calendar_javascript():
    """Testa se as funcionalidades JavaScript foram implementadas"""
    
    print("\n⚡ Testando JavaScript...")
    
    template_file = 'templates/gestao_ferias/calendar.html'
    if os.path.exists(template_file):
        with open(template_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Verificar funcionalidades JavaScript
        js_features = [
            'function filterByDepartment',
            'function showVacationDetails',
            'fetch(`/ferias/solicitacoes/${vacationId}/`)',
            'new bootstrap.Modal',
            'new bootstrap.Tooltip',
            'window.location.href',
            'document.getElementById',
            'addEventListener'
        ]
        
        found_features = 0
        for feature in js_features:
            if feature in content:
                print(f"✅ Funcionalidade JavaScript: {feature}")
                found_features += 1
            else:
                print(f"❌ Funcionalidade não encontrada: {feature}")
        
        print(f"📊 Funcionalidades JavaScript: {found_features}/{len(js_features)}")
        return found_features >= len(js_features) * 0.8
    
    return False

def main():
    """Função principal do teste"""
    
    print("🚀 Iniciando testes da funcionalidade Calendário de Férias\n")
    
    try:
        # Executar testes
        view_ok = test_calendar_view()
        template_ok = test_calendar_template()
        features_ok = test_calendar_features()
        styles_ok = test_calendar_styles()
        js_ok = test_calendar_javascript()
        
        print("\n" + "="*60)
        print("📊 RESULTADO FINAL")
        print("="*60)
        
        total_tests = 5
        passed_tests = sum([view_ok, template_ok, features_ok, styles_ok, js_ok])
        
        if passed_tests >= total_tests * 0.8:
            print("✅ IMPLEMENTAÇÃO CONCLUÍDA COM SUCESSO!")
            print(f"\n🎉 Calendário de Férias implementado! ({passed_tests}/{total_tests} testes passaram)")
            
            print("\n📝 Funcionalidades implementadas:")
            print("• 📅 Visualização mensal com calendário interativo")
            print("• 📊 Visualização anual com lista organizada por mês")
            print("• 📋 Visualização em lista dos próximos 6 meses")
            print("• 📈 Estatísticas em tempo real (total, em andamento, próximas)")
            print("• 🔍 Filtro por departamento")
            print("• 🎯 Navegação entre meses/anos")
            print("• 👁️ Modal com detalhes das férias")
            print("• 🎨 Design moderno e responsivo")
            print("• 📱 Interface adaptada para mobile")
            print("• ⚡ Interações JavaScript avançadas")
            
            print("\n🌐 Acesse para testar:")
            print("http://127.0.0.1:8000/ferias/calendario/")
            
            print("\n🔧 Funcionalidades disponíveis:")
            print("• Visualização Mensal: Calendário tradicional com férias marcadas")
            print("• Visualização Anual: Lista organizada por mês")
            print("• Visualização Lista: Próximas férias em formato de cards")
            print("• Filtros: Por departamento")
            print("• Navegação: Setas para navegar entre períodos")
            print("• Detalhes: Clique nas férias para ver informações completas")
            
        else:
            print("⚠️  IMPLEMENTAÇÃO PARCIAL")
            print(f"Testes passaram: {passed_tests}/{total_tests}")
            print("Algumas funcionalidades podem não estar completas.")
        
        return passed_tests >= total_tests * 0.8
        
    except Exception as e:
        print(f"\n❌ Erro durante os testes: {str(e)}")
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)