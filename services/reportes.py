# services/reportes.py
from typing import Tuple, List, Dict
from django.db.models import QuerySet, Sum, Case, When, IntegerField, F
from recaudos.models.recaudos_models import FacturaUnica

MESES = [
    ('enero',      1),
    ('febrero',    2),
    ('marzo',      3),
    ('abril',      4),
    ('mayo',       5),
    ('junio',      6),
    ('julio',      7),
    ('agosto',     8),
    ('septiembre', 9),
    ('octubre',   10),
    ('noviembre', 11),
    ('diciembre', 12),
]


def _annotaciones_mes(alias: str, campo: str) -> Dict[str, Case]:
    """
    Devuelve un dict {f'{alias}_{mes}': Sum(Case(...))} para los 12 meses.
    ```
    alias='kilos', campo='total_kilos'  -> kilos_enero, kilos_febrero, ...
    alias='cuota', campo='cuota_fomento'
    ```
    """
    return {
        f'{mes}_{alias}': Sum(
            Case(
                When(fecha_compra__month=num, then=F(campo)),
                default=0,
                output_field=IntegerField()
            )
        )
        for mes, num in MESES
    }


def obtener_consolidado_facturas(qs: QuerySet) -> Tuple[List[dict], dict]:
    """
    Devuelve (lista_consolidado, totales_mensuales) usando **una única** query.
    """
    # ------------- Query para el detalle por ubicación -------------
    detalle_qs = (
        qs
        .select_related('id_departamento_cacao', 'id_municipio_cacao')
        .values(
            'id_departamento_cacao__nombre',
            'id_municipio_cacao__nombre'
        )
        .annotate(
            **_annotaciones_mes('kilos', 'total_kilos'),
            **_annotaciones_mes('cuota', 'cuota_fomento'),
            total_kilos=Sum('total_kilos'),
            total_cuota=Sum('cuota_fomento')
        )
        .order_by('id_departamento_cacao__nombre',
                  'id_municipio_cacao__nombre')
    )

    consolidado = []
    for r in detalle_qs:
        # Convertir el formato de campos para que coincida con el código existente
        item = {
            'departamento': r['id_departamento_cacao__nombre'],
            'municipio': r['id_municipio_cacao__nombre'],
            'total_kilos_anual': r['total_kilos'],
            'total_cuota_fomento_anual': r['total_cuota']
        }
        
        # Agregar campos mensuales con el formato esperado
        for mes, num in MESES:
            item[f'{mes}_total_kilos'] = r[f'{mes}_kilos']
            item[f'{mes}_total_cuota_fomento'] = r[f'{mes}_cuota']
        
        consolidado.append(item)

    # ------------- Query para totales nacionales (1 fila) -------------
    totales_raw = qs.aggregate(
        **_annotaciones_mes('kilos', 'total_kilos'),
        **_annotaciones_mes('cuota', 'cuota_fomento'),
        total_kilos=Sum('total_kilos'),
        total_cuota=Sum('cuota_fomento')
    )
    
    # Convertir totales al formato esperado
    totales_por_mes = {}
    for mes, num in MESES:
        totales_por_mes[mes] = {
            'total_kilos': totales_raw[f'{mes}_kilos'],
            'total_cuota_fomento': totales_raw[f'{mes}_cuota']
        }

    return consolidado, totales_por_mes 