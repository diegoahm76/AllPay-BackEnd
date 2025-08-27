from datetime import datetime, date
from decimal import Decimal
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from recaudos.models.recaudos_models import FacturaUnica
from django.db.models import Sum


def mes_en_letras(mes):

    if mes is None:
        return None
    
    if mes < 1 or mes > 12:
        raise ValidationError("El mes debe estar entre 1 y 12.")
    
    # Diccionario para mapear números de mes a nombres
    meses = {
        1: "ENERO",
        2: "FEBRERO",
        3: "MARZO",
        4: "ABRIL",
        5: "MAYO",
        6: "JUNIO",
        7: "JULIO",
        8: "AGOSTO",
        9: "SEPTIEMBRE",
        10: "OCTUBRE",
        11: "NOVIEMBRE",
        12: "DICIEMBRE"
    }
    return meses.get(mes, None)

def generar_meses_completos(fecha_inicio, fecha_fin, queryset):
    # Crear dict con datos reales
    datos_por_mes = {item['fecha_compra__month']: item for item in queryset}

    # Lista de meses entre fecha_inicio y fecha_fin (incluyendo año si fuera distinto)
    meses_rango = []
    año, mes = fecha_inicio.year, fecha_inicio.month
    while date(año, mes, 1) <= date(fecha_fin.year, fecha_fin.month, 1):
        meses_rango.append((año, mes))
        # Avanzar un mes
        if mes == 12:
            año += 1
            mes = 1
        else:
            mes += 1

    # Construir lista final
    resultado = []
    for año, mes in meses_rango:
        if mes in datos_por_mes:
            item = datos_por_mes[mes]
            resultado.append({
                "mes": mes_en_letras(mes),
                "total_toneladas": (item.get('total_kilos', 0) or 0) / 1000,
                "total_cuota_fomento": item.get('total_cuota', 0) or 0
            })
        else:
            resultado.append({
                "mes": mes_en_letras(mes),
                "total_toneladas": 0,
                "total_cuota_fomento": 0
            })
    return resultado


def obtener_datos_periodo(fecha_inicio, fecha_fin):
    facturas = FacturaUnica.objects.filter(
        estado_factura='PA', 
        fecha_compra__range=(fecha_inicio, fecha_fin)
    )
    total_toneladas = (facturas.aggregate(total_kilos=Sum('total_kilos'))['total_kilos'] or 0) / 1000
    total_cuota = facturas.aggregate(cuota_fomento=Sum('cuota_fomento'))['cuota_fomento'] or 0
    qs = facturas.values('fecha_compra__month').annotate(
        total_kilos=Sum('total_kilos'),
        total_cuota=Sum('cuota_fomento')
    ).order_by('fecha_compra__month')
    tabla_meses = generar_meses_completos(fecha_inicio, fecha_fin, qs)
    return total_toneladas, total_cuota, tabla_meses



class TableroControlEstimados(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Obtener parámetros
        fecha_inicio_periodo_1_str = request.query_params.get('fecha_inicio_periodo_1')
        fecha_fin_periodo_1_str = request.query_params.get('fecha_fin_periodo_1')
        fecha_inicio_periodo_2_str = request.query_params.get('fecha_inicio_periodo_2')
        fecha_fin_periodo_2_str = request.query_params.get('fecha_fin_periodo_2')
        calcular_variacion = request.query_params.get('calcular_variacion', 'false').lower() == 'true'

        # Validar parámetros presentes
        if not all([fecha_inicio_periodo_1_str, fecha_fin_periodo_1_str, fecha_inicio_periodo_2_str, fecha_fin_periodo_2_str]):
            return Response({
                "success": False,
                "detail": "Parámetros requeridos: fecha_inicio_periodo_1, fecha_fin_periodo_1, fecha_inicio_periodo_2 y fecha_fin_periodo_2."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Convertir a fecha
        try:
            fecha_inicio_1 = datetime.strptime(fecha_inicio_periodo_1_str, "%Y-%m-%d").date()
            fecha_fin_1 = datetime.strptime(fecha_fin_periodo_1_str, "%Y-%m-%d").date()
            fecha_inicio_2 = datetime.strptime(fecha_inicio_periodo_2_str, "%Y-%m-%d").date()
            fecha_fin_2 = datetime.strptime(fecha_fin_periodo_2_str, "%Y-%m-%d").date()
        except ValueError:
            return Response({
                "success": False,
                "detail": "Formato de fecha inválido. Use YYYY-MM-DD."
            }, status=status.HTTP_400_BAD_REQUEST)

        fecha_actual = datetime.now().date()

        # Validar que ninguna fecha sea mayor a la actual
        if any(f > fecha_actual for f in [fecha_inicio_1, fecha_fin_1, fecha_inicio_2, fecha_fin_2]):
            return Response({
                "success": False,
                "detail": "Las fechas no pueden ser mayores que la fecha actual."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar que fecha inicio <= fecha fin
        if fecha_inicio_1 > fecha_fin_1 or fecha_inicio_2 > fecha_fin_2:
            return Response({
                "success": False,
                "detail": "La fecha de inicio no puede ser mayor que la fecha de fin en ninguno de los periodos."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar que el periodo 2 comience después que el periodo 1
        if fecha_inicio_2 <= fecha_inicio_1:
            return Response({
                "success": False,
                "detail": "El periodo 2 debe iniciar después que el periodo 1."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar que no haya solapamiento entre los periodos
        if fecha_inicio_1 <= fecha_fin_2 and fecha_inicio_2 <= fecha_fin_1:
            return Response({
                "success": False,
                "detail": "Los periodos no pueden solaparse."
            }, status=status.HTTP_400_BAD_REQUEST)

        # PERIODO 1 y PERIODO 2 usando la función
        total_tonelada_periodo_1, total_cuota_periodo_1, tabla_meses_periodo_1 = obtener_datos_periodo(fecha_inicio_1, fecha_fin_1)
        total_tonelada_periodo_2, total_cuota_periodo_2, tabla_meses_periodo_2 = obtener_datos_periodo(fecha_inicio_2, fecha_fin_2)

        # Inicializar variables
        total_toneladas_periodo_e = 0
        total_cuota_periodo_e = 0
        total_toneladas_var = 0
        total_cuota_var = 0
        total_porcentaje_ton_var = 0
        tabla_meses_var = []
        tabla_meses_periodo_e = []

        # Cálculo de variaciones
        if calcular_variacion:
            total_toneladas_var = total_tonelada_periodo_2 - total_tonelada_periodo_1
            total_cuota_var = total_cuota_periodo_2 - total_cuota_periodo_1
            total_porcentaje_ton_var = (total_tonelada_periodo_2 - total_tonelada_periodo_1) / total_tonelada_periodo_1 * 100 if total_tonelada_periodo_1 != 0 else 0

            # Comparar meses uno a uno
            for mes1, mes2 in zip(tabla_meses_periodo_1, tabla_meses_periodo_2):
                var_ton = mes2['total_toneladas'] - mes1['total_toneladas']
                var_cuota = mes2['total_cuota_fomento'] - mes1['total_cuota_fomento']
                porc_var_ton = (var_ton / mes1['total_toneladas'] * 100) if mes1['total_toneladas'] != 0 else 0
                porc_var_cuota = (var_cuota / mes1['total_cuota_fomento'] * 100) if mes1['total_cuota_fomento'] != 0 else 0

                tabla_meses_var.append({
                    "mes": mes2['mes'],
                    "variacion_toneladas": var_ton,
                    "variacion_cuota_fomento": var_cuota,
                    "porc_variacion_toneladas": porc_var_ton,
                    "porc_variacion_cuota_fomento": porc_var_cuota
                })

                # Calcular periodo E
                tabla_meses_periodo_e.append({
                    "mes": mes2['mes'],
                    "total_toneladas": Decimal(mes2['total_toneladas']) * Decimal(1 + porc_var_ton / 100),
                    "total_cuota_fomento": Decimal(mes2['total_cuota_fomento']) * Decimal(1 + porc_var_cuota / 100)
                })

            # Totales periodo E
            total_toneladas_periodo_e = sum(m['total_toneladas'] for m in tabla_meses_periodo_e)
            total_cuota_periodo_e = sum(m['total_cuota_fomento'] for m in tabla_meses_periodo_e)


        return Response({
            "success": True,
            "detail": "Datos obtenidos correctamente.",
            "data": {
                "total_toneladas_periodo_1": total_tonelada_periodo_1,
                "total_cuota_periodo_1": total_cuota_periodo_1,

                "total_toneladas_periodo_2": total_tonelada_periodo_2,
                "total_cuota_periodo_2": total_cuota_periodo_2,

                "total_toneladas_variacion": total_toneladas_var,
                "total_cuota_variacion": total_cuota_var,
                "total_porcentaje_ton_variacion": total_porcentaje_ton_var,

                "total_toneladas_periodo_e": total_toneladas_periodo_e,
                "total_cuota_periodo_e": total_cuota_periodo_e,

                "tabla_meses_periodo_1": list(tabla_meses_periodo_1),
                "tabla_meses_periodo_2": list(tabla_meses_periodo_2),
                "tabla_meses_variacion": list(tabla_meses_var),
                "tabla_meses_periodo_e": list(tabla_meses_periodo_e)
            }
        })


