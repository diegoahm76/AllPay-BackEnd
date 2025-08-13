from datetime import datetime
from dateutil.relativedelta import relativedelta
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from recaudos.models.recaudos_models import FacturaUnica
from django.db.models import Sum

from reportes.views.reporte5_view import formato_numero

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

        # Validar que el periodo 1 comience después que el periodo 2
        if fecha_inicio_1 <= fecha_inicio_2:
            return Response({
                "success": False,
                "detail": "El periodo 1 debe iniciar después que el periodo 2."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar que no haya solapamiento entre los periodos
        if fecha_inicio_1 <= fecha_fin_2 and fecha_inicio_2 <= fecha_fin_1:
            return Response({
                "success": False,
                "detail": "Los periodos no pueden solaparse."
            }, status=status.HTTP_400_BAD_REQUEST)


        facturas_periodo_1 = FacturaUnica.objects.filter(estado_factura='PA', fecha_compra__range=(fecha_inicio_1, fecha_fin_1))
        facturas_periodo_2 = FacturaUnica.objects.filter(estado_factura='PA', fecha_compra__range=(fecha_inicio_2, fecha_fin_2))

        # Agrupacion de facturas por meses segun el periodo 1
        total_kilos_periodo_1 = facturas_periodo_1.aggregate(total_kilos=Sum('total_kilos'))['total_kilos'] or 0
        total_cuota_periodo_1 = facturas_periodo_1.aggregate(cuota_fomento=Sum('cuota_fomento'))['cuota_fomento'] or 0
        tabla_meses_periodo_1 = list(facturas_periodo_1.values('fecha_compra__month').annotate(
            total_kilos=Sum('total_kilos'),
            total_cuota=Sum('cuota_fomento')
        ).order_by('fecha_compra__month'))

        # Calcular porcentaje para cada mes
        for item in tabla_meses_periodo_1:
            item['mes'] = mes_en_letras(item['fecha_compra__month'])
            item.pop('fecha_compra__month', None)
            item['total_toneladas'] = item.pop('total_kilos', 0) / 1000
            item['total_cuota_fomento'] = item.pop('total_cuota', 0)

        # Agrupacion de facturas por meses segun el periodo 2
        total_kilos_periodo_2 = facturas_periodo_2.aggregate(total_kilos=Sum('total_kilos'))['total_kilos'] or 0
        total_cuota_periodo_2 = facturas_periodo_2.aggregate(cuota_fomento=Sum('cuota_fomento'))['cuota_fomento'] or 0
        tabla_meses_periodo_2 = list(facturas_periodo_2.values('fecha_compra__month').annotate(
            total_kilos=Sum('total_kilos'),
            total_cuota=Sum('cuota_fomento')
        ).order_by('fecha_compra__month'))

        # Calcular porcentaje para cada mes
        for item in tabla_meses_periodo_2:
            item['mes'] = mes_en_letras(item['fecha_compra__month'])
            item.pop('fecha_compra__month', None)
            item['total_toneladas'] = item.pop('total_kilos', 0) / 1000
            item['total_cuota_fomento'] = item.pop('total_cuota', 0)

        total_kilos_periodo_e = 0
        total_cuota_periodo_e = 0
        tabla_meses_periodo_e = []

        if calcular_variacion:
            total_kilos_periodo_e = +(total_kilos_periodo_1 - total_kilos_periodo_2) + total_kilos_periodo_1
            total_cuota_periodo_e = +(total_cuota_periodo_1 - total_cuota_periodo_2) + total_cuota_periodo_1
            tabla_meses_periodo_e = []

            # Calcular porcentaje para cada mes
            for item in tabla_meses_periodo_1:
                if item['mes'] in [mes['mes'] for mes in tabla_meses_periodo_2]:
                    item_mes = next(mes for mes in tabla_meses_periodo_2 if mes['mes'] == item['mes'])
                    item_toneladas = item['total_toneladas'] - item_mes['total_toneladas']
                    item_cuota = item['total_cuota_fomento'] - item_mes['total_cuota_fomento']
                    tabla_meses_periodo_e.append({
                        "mes": item['mes'],
                        "variacion_toneladas": item_toneladas,
                        "variacion_cuota_fomento": item_cuota
                    })
                else:
                    tabla_meses_periodo_e.append({
                        "mes": item['mes'],
                        "variacion_toneladas": item['total_toneladas']*2,
                        "variacion_cuota_fomento": item['total_cuota_fomento']*2
                    })

        return Response({
            "success": True,
            "detail": "Datos obtenidos correctamente.",
            "data": {
                "total_toneladas_periodo_1": total_kilos_periodo_1/1000,
                "total_toneladas_periodo_2": total_kilos_periodo_2/1000,
                "total_toneladas_periodo_e": total_kilos_periodo_e/1000,
                "total_cuota_periodo_1": total_cuota_periodo_1,
                "total_cuota_periodo_2": total_cuota_periodo_2,
                "total_cuota_periodo_e": total_cuota_periodo_e,
                "tabla_meses_periodo_1": list(tabla_meses_periodo_1),
                "tabla_meses_periodo_2": list(tabla_meses_periodo_2),
                "tabla_meses_periodo_e": list(tabla_meses_periodo_e)
            }
        })


