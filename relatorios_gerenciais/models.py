from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
import uuid


class IndicadorGerencial(models.Model):
    """Modelo base para armazenamento de indicadores gerenciais"""
    
    TIPOS_INDICADOR = [
        ('absenteismo', 'Absenteísmo'),
        ('turnover', 'Turnover'),
        ('produtividade', 'Produtividade'),
        ('satisfacao', 'Satisfação'),
        ('horas_extras', 'Horas Extras'),
        ('custo_folha', 'Custo da Folha'),
    ]
    
    PERIODOS = [
        ('mensal', 'Mensal'),
        ('trimestral', 'Trimestral'),
        ('semestral', 'Semestral'),
        ('anual', 'Anual'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tipo = models.CharField(max_length=20, choices=TIPOS_INDICADOR)
    periodo = models.CharField(max_length=15, choices=PERIODOS)
    data_referencia = models.DateField()
    valor = models.DecimalField(max_digits=10, decimal_places=4)
    meta = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    departamento = models.CharField(max_length=100, null=True, blank=True)
    detalhes = models.JSONField(default=dict, blank=True)
    calculado_em = models.DateTimeField(auto_now_add=True)
    calculado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Indicador Gerencial'
        verbose_name_plural = 'Indicadores Gerenciais'
        unique_together = ['tipo', 'periodo', 'data_referencia', 'departamento']
        ordering = ['-data_referencia', 'tipo']
    
    def __str__(self):
        dept = f" - {self.departamento}" if self.departamento else ""
        return f"{self.get_tipo_display()} {self.data_referencia}{dept}: {self.valor}%"


class RelatorioPersonalizado(models.Model):
    """Modelo para relatórios personalizados salvos pelos usuários"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nome = models.CharField(max_length=200)
    descricao = models.TextField(blank=True)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    filtros = models.JSONField(default=dict)
    indicadores_selecionados = models.JSONField(default=list)
    configuracao_grafico = models.JSONField(default=dict)
    publico = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Relatório Personalizado'
        verbose_name_plural = 'Relatórios Personalizados'
        ordering = ['-atualizado_em']
    
    def __str__(self):
        return f"{self.nome} - {self.usuario.get_full_name()}"


class HistoricoAbsenteismo(models.Model):
    """Histórico detalhado de absenteísmo por funcionário"""
    
    TIPOS_AUSENCIA = [
        ('falta', 'Falta'),
        ('atestado', 'Atestado Médico'),
        ('licenca', 'Licença'),
        ('ferias', 'Férias'),
        ('folga', 'Folga'),
        ('atraso', 'Atraso'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    funcionario = models.ForeignKey('authentication.Employee', on_delete=models.CASCADE)
    data_inicio = models.DateField()
    data_fim = models.DateField()
    tipo_ausencia = models.CharField(max_length=20, choices=TIPOS_AUSENCIA)
    horas_perdidas = models.DecimalField(max_digits=5, decimal_places=2)
    justificativa = models.TextField(blank=True)
    documento_comprobatorio = models.FileField(upload_to='absenteismo/', null=True, blank=True)
    registrado_em = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Histórico de Absenteísmo'
        verbose_name_plural = 'Históricos de Absenteísmo'
        ordering = ['-data_inicio']
    
    def __str__(self):
        return f"{self.funcionario.full_name} - {self.get_tipo_ausencia_display()} ({self.data_inicio})"


class HistoricoTurnover(models.Model):
    """Histórico de turnover da empresa"""
    
    TIPOS_SAIDA = [
        ('demissao_sem_justa_causa', 'Demissão sem Justa Causa'),
        ('demissao_justa_causa', 'Demissão por Justa Causa'),
        ('pedido_demissao', 'Pedido de Demissão'),
        ('aposentadoria', 'Aposentadoria'),
        ('fim_contrato', 'Fim de Contrato'),
        ('morte', 'Falecimento'),
        ('transferencia', 'Transferência'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    funcionario = models.ForeignKey('authentication.Employee', on_delete=models.CASCADE)
    data_admissao = models.DateField()
    data_desligamento = models.DateField()
    tipo_saida = models.CharField(max_length=30, choices=TIPOS_SAIDA)
    tempo_empresa_dias = models.IntegerField()
    departamento_saida = models.CharField(max_length=100)
    cargo_saida = models.CharField(max_length=100)
    salario_saida = models.DecimalField(max_digits=10, decimal_places=2)
    motivo_detalhado = models.TextField(blank=True)
    custo_substituicao = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    registrado_em = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Histórico de Turnover'
        verbose_name_plural = 'Históricos de Turnover'
        ordering = ['-data_desligamento']
    
    def __str__(self):
        return f"{self.funcionario.full_name} - {self.data_desligamento}"


class ConfiguracaoMeta(models.Model):
    """Configuração de metas para os indicadores"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tipo_indicador = models.CharField(max_length=20, choices=IndicadorGerencial.TIPOS_INDICADOR)
    departamento = models.CharField(max_length=100, null=True, blank=True)
    meta_valor = models.DecimalField(max_digits=10, decimal_places=4)
    meta_minima = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    meta_maxima = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    vigencia_inicio = models.DateField()
    vigencia_fim = models.DateField(null=True, blank=True)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        verbose_name = 'Configuração de Meta'
        verbose_name_plural = 'Configurações de Metas'
        ordering = ['-vigencia_inicio']
    
    def __str__(self):
        dept = f" - {self.departamento}" if self.departamento else ""
        return f"Meta {self.get_tipo_indicador_display()}{dept}: {self.meta_valor}%"