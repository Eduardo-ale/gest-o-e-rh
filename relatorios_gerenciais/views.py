from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, date, timedelta
import json
import calendar

from authentication.decorators import require_permission
from .models import (
    IndicadorGerencial, RelatorioPersonalizado, HistoricoAbsenteismo,
    HistoricoTurnover, ConfiguracaoMeta
)
from .services import CalculadoraIndicadores, GeradorRelatorios
from .exporters_simple import ExportadorRelatorios


@login_required
def dashboard_gerencial(request):
    """View principal do dashboard gerencial"""
    try:
        gerador = GeradorRelatorios()
        
        # Obter dados do dashboard executivo com tratamento de erro
        try:
            dados_dashboard = gerador.gerar_dashboard_executivo()
        except Exception as e:
            # Se falhar, criar dados padrão
            hoje = timezone.now().date()
            primeiro_dia = hoje.replace(day=1)
            dados_dashboard = {
                'periodo_atual': {
                    'inicio': primeiro_dia,
                    'fim': hoje,
                    'indicadores': {
                        'absenteismo': {'percentual': 0, 'horas_perdidas': 0, 'funcionarios_ativos': 0, 'dias_uteis': 0},
                        'turnover': {'percentual': 0, 'admissoes': 0, 'demissoes': 0, 'funcionarios_medio': 0},
                        'produtividade': {'produtividade_media': 0, 'total_funcionarios': 0, 'horas_extras_total': 0},
                        'custo_folha': {'custo_total_bruto': 0, 'custo_total_liquido': 0, 'custo_medio_funcionario': 0}
                    }
                },
                'variacoes': {
                    'absenteismo': 0,
                    'turnover': 0,
                    'produtividade': 0,
                    'custo_folha': 0
                }
            }
        
        # Obter departamentos para filtros
        from authentication.models import Employee
        try:
            departamentos = Employee.objects.values_list('department', flat=True).distinct().exclude(department__isnull=True).exclude(department='')
        except Exception:
            departamentos = ['Geral']
        
        # Obter relatórios salvos do usuário
        try:
            relatorios_salvos = RelatorioPersonalizado.objects.filter(
                Q(usuario=request.user) | Q(publico=True)
            ).order_by('-atualizado_em')[:5]
        except Exception:
            relatorios_salvos = []
        
        context = {
            'dados_dashboard': dados_dashboard,
            'departamentos': departamentos,
            'relatorios_salvos': relatorios_salvos,
            'hoje': timezone.now().date()
        }
        
        return render(request, 'relatorios_gerenciais/dashboard_simple.html', context)
        
    except Exception as e:
        # Em caso de erro crítico, renderizar página de erro
        context = {
            'erro': str(e),
            'dados_dashboard': {
                'periodo_atual': {
                    'inicio': timezone.now().date().replace(day=1),
                    'fim': timezone.now().date(),
                    'indicadores': {
                        'absenteismo': {'percentual': 0, 'horas_perdidas': 0, 'funcionarios_ativos': 0, 'dias_uteis': 0},
                        'turnover': {'percentual': 0, 'admissoes': 0, 'demissoes': 0, 'funcionarios_medio': 0},
                        'produtividade': {'produtividade_media': 0, 'total_funcionarios': 0, 'horas_extras_total': 0},
                        'custo_folha': {'custo_total_bruto': 0, 'custo_total_liquido': 0, 'custo_medio_funcionario': 0}
                    }
                },
                'variacoes': {'absenteismo': 0, 'turnover': 0, 'produtividade': 0, 'custo_folha': 0}
            },
            'departamentos': ['Geral'],
            'relatorios_salvos': [],
            'hoje': timezone.now().date()
        }
        return render(request, 'relatorios_gerenciais/dashboard_simple.html', context)


@login_required
@require_http_methods(["GET"])
def api_indicadores(request):
    """API para obter indicadores com filtros"""
    try:
        # Parâmetros de filtro
        data_inicio = request.GET.get('data_inicio')
        data_fim = request.GET.get('data_fim')
        departamento = request.GET.get('departamento')
        indicadores = request.GET.getlist('indicadores')
        
        # Validar datas
        if data_inicio:
            data_inicio = datetime.strptime(data_inicio, '%Y-%m-%d').date()
        else:
            data_inicio = timezone.now().date().replace(day=1)
        
        if data_fim:
            data_fim = datetime.strptime(data_fim, '%Y-%m-%d').date()
        else:
            hoje = timezone.now().date()
            data_fim = hoje.replace(day=calendar.monthrange(hoje.year, hoje.month)[1])
        
        # Se não especificou indicadores, retornar todos
        if not indicadores:
            indicadores = ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
        
        calculadora = CalculadoraIndicadores()
        dados = {}
        
        for indicador in indicadores:
            if indicador == 'absenteismo':
                dados[indicador] = calculadora.calcular_absenteismo(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'turnover':
                dados[indicador] = calculadora.calcular_turnover(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'produtividade':
                dados[indicador] = calculadora.calcular_produtividade(
                    data_inicio, data_fim, departamento
                )
            elif indicador == 'custo_folha':
                dados[indicador] = calculadora.calcular_custo_folha(
                    data_inicio, data_fim, departamento
                )
        
        return JsonResponse({
            'success': True,
            'data': dados,
            'filtros': {
                'data_inicio': data_inicio.isoformat(),
                'data_fim': data_fim.isoformat(),
                'departamento': departamento
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@require_http_methods(["GET"])
def api_comparativo(request):
    """API para relatório comparativo entre períodos"""
    try:
        # Parâmetros
        periodo1_inicio = datetime.strptime(request.GET.get('periodo1_inicio'), '%Y-%m-%d').date()
        periodo1_fim = datetime.strptime(request.GET.get('periodo1_fim'), '%Y-%m-%d').date()
        periodo2_inicio = datetime.strptime(request.GET.get('periodo2_inicio'), '%Y-%m-%d').date()
        periodo2_fim = datetime.strptime(request.GET.get('periodo2_fim'), '%Y-%m-%d').date()
        
        departamento = request.GET.get('departamento')
        indicadores = request.GET.getlist('indicadores')
        
        if not indicadores:
            indicadores = ['absenteismo', 'turnover', 'produtividade']
        
        gerador = GeradorRelatorios()
        dados = gerador.gerar_relatorio_comparativo(
            [(periodo1_inicio, periodo1_fim), (periodo2_inicio, periodo2_fim)],
            indicadores,
            departamento
        )
        
        return JsonResponse({
            'success': True,
            'data': dados
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@require_http_methods(["POST"])
def salvar_relatorio(request):
    """Salva um relatório personalizado"""
    try:
        data = json.loads(request.body)
        
        relatorio = RelatorioPersonalizado.objects.create(
            nome=data['nome'],
            descricao=data.get('descricao', ''),
            usuario=request.user,
            filtros=data['filtros'],
            indicadores_selecionados=data['indicadores'],
            configuracao_grafico=data.get('configuracao_grafico', {}),
            publico=data.get('publico', False)
        )
        
        return JsonResponse({
            'success': True,
            'relatorio_id': str(relatorio.id),
            'message': 'Relatório salvo com sucesso!'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@require_http_methods(["GET"])
def carregar_relatorio(request, relatorio_id):
    """Carrega um relatório personalizado salvo"""
    try:
        relatorio = RelatorioPersonalizado.objects.filter(
            Q(id=relatorio_id) & (Q(usuario=request.user) | Q(publico=True))
        ).first()
        
        if not relatorio:
            return JsonResponse({
                'success': False,
                'error': 'Relatório não encontrado'
            }, status=404)
        
        return JsonResponse({
            'success': True,
            'relatorio': {
                'id': str(relatorio.id),
                'nome': relatorio.nome,
                'descricao': relatorio.descricao,
                'filtros': relatorio.filtros,
                'indicadores': relatorio.indicadores_selecionados,
                'configuracao_grafico': relatorio.configuracao_grafico,
                'publico': relatorio.publico,
                'criado_em': relatorio.criado_em.isoformat(),
                'usuario': relatorio.usuario.get_full_name()
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@require_permission('relatorios_gerenciais.add_configuracaometa')
def configurar_metas(request):
    """View para configuração de metas"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            
            # Desativar metas anteriores do mesmo tipo/departamento
            ConfiguracaoMeta.objects.filter(
                tipo_indicador=data['tipo_indicador'],
                departamento=data.get('departamento'),
                ativo=True
            ).update(ativo=False)
            
            # Criar nova meta
            meta = ConfiguracaoMeta.objects.create(
                tipo_indicador=data['tipo_indicador'],
                departamento=data.get('departamento'),
                meta_valor=data['meta_valor'],
                meta_minima=data.get('meta_minima'),
                meta_maxima=data.get('meta_maxima'),
                vigencia_inicio=datetime.strptime(data['vigencia_inicio'], '%Y-%m-%d').date(),
                vigencia_fim=datetime.strptime(data['vigencia_fim'], '%Y-%m-%d').date() if data.get('vigencia_fim') else None,
                criado_por=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Meta configurada com sucesso!',
                'meta_id': str(meta.id)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
    
    # GET - Listar metas ativas
    metas = ConfiguracaoMeta.objects.filter(ativo=True).order_by('tipo_indicador', 'departamento')
    
    from authentication.models import Employee
    departamentos = Employee.objects.values_list('department', flat=True).distinct()
    
    context = {
        'metas': metas,
        'departamentos': departamentos,
        'tipos_indicador': IndicadorGerencial.TIPOS_INDICADOR
    }
    
    return render(request, 'relatorios_gerenciais/configurar_metas.html', context)


@login_required
@require_http_methods(["GET"])
def exportar_relatorio(request):
    """Exporta relatório para Excel ou PDF"""
    try:
        formato = request.GET.get('formato', 'excel')  # excel ou pdf
        data_inicio = datetime.strptime(request.GET.get('data_inicio'), '%Y-%m-%d').date()
        data_fim = datetime.strptime(request.GET.get('data_fim'), '%Y-%m-%d').date()
        departamento = request.GET.get('departamento')
        indicadores = request.GET.getlist('indicadores')
        
        if not indicadores:
            indicadores = ['absenteismo', 'turnover', 'produtividade', 'custo_folha']
        
        exportador = ExportadorRelatorios()
        
        if formato == 'excel':
            arquivo, nome_arquivo = exportador.exportar_excel(
                data_inicio, data_fim, indicadores, departamento
            )
            content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        else:  # PDF
            arquivo, nome_arquivo = exportador.exportar_pdf(
                data_inicio, data_fim, indicadores, departamento
            )
            content_type = 'application/pdf'
        
        response = HttpResponse(arquivo, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{nome_arquivo}"'
        
        return response
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


@login_required
@require_http_methods(["GET"])
def historico_indicadores(request):
    """View para histórico de indicadores"""
    tipo_indicador = request.GET.get('tipo')
    departamento = request.GET.get('departamento')
    periodo = request.GET.get('periodo', 'mensal')
    
    filtros = Q()
    if tipo_indicador:
        filtros &= Q(tipo=tipo_indicador)
    if departamento:
        filtros &= Q(departamento=departamento)
    if periodo:
        filtros &= Q(periodo=periodo)
    
    indicadores = IndicadorGerencial.objects.filter(filtros).order_by('-data_referencia')[:12]
    
    # Preparar dados para gráfico
    dados_grafico = []
    for indicador in reversed(indicadores):
        dados_grafico.append({
            'data': indicador.data_referencia.isoformat(),
            'valor': float(indicador.valor),
            'meta': float(indicador.meta) if indicador.meta else None
        })
    
    context = {
        'indicadores': indicadores,
        'dados_grafico': json.dumps(dados_grafico),
        'tipo_selecionado': tipo_indicador,
        'departamento_selecionado': departamento,
        'periodo_selecionado': periodo,
        'tipos_indicador': IndicadorGerencial.TIPOS_INDICADOR,
        'periodos': IndicadorGerencial.PERIODOS
    }
    
    return render(request, 'relatorios_gerenciais/historico.html', context)