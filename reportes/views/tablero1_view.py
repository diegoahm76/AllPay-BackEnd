import math
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.models.recaudos_models import CargueSicex
from recaudos.utils import Utils
from recaudos.views.cartera_view import obtener_url_documento
from recaudos.serializers.tipos_cacao_serializers import CargueSicexSerializer
from rest_framework.pagination import PageNumberPagination
from seguridad.utils import Util
from django.db.models import Sum, F, FloatField, ExpressionWrapper


def formato_peso(valor):
    if valor is None:
        valor = 0.0
    try:
        valor = float(valor)
        valor_formateado = "${:,.2f}".format(valor).replace(",", "TEMP").replace(".", ",").replace("TEMP", ".")
        return valor_formateado
    except (ValueError, TypeError):
        raise ValidationError("El valor no es un número válido.")

   
def formato_numero(numero):
    if numero is None:
        return "0,00"
    return f"{numero:,.2f}".replace(",", "TEMP").replace(".", ",").replace("TEMP", ".")

    
class TableroControlSicex(APIView):

    permission_classes = [IsAuthenticated]
    serializer_class = CargueSicexSerializer

    def get(self, request):        

        # Obtener los parámetros de fecha de inicio y fin del request
        fecha_inicio = request.query_params.get('fecha_inicio', None)
        fecha_fin = request.query_params.get('fecha_fin', None)
        posicion = request.query_params.get('posicion', None)
        aduana_embarque = request.query_params.get('aduana_embarque', None)
        continente = request.query_params.get('continente', None)
        via = request.query_params.get('via', None)
        comparativo_agno = request.query_params.get('comparativo_agno', None)
        tipo_cargue = request.query_params.get('tipo_cargue', None)
        tipo_cargue = tipo_cargue.upper() if tipo_cargue else None
        
        if fecha_inicio is None or fecha_fin is None or tipo_cargue is None:
            return Response({
                "success": False,
                "detail": "Parámetros requeridos: fecha_inicio, fecha_fin y tipo_cargue."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if fecha_inicio > fecha_fin:
            return Response({
                "success": False,
                "detail": "La fecha de inicio no puede ser mayor que la fecha de fin."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        cargues_sicex = CargueSicex.objects.filter(cod_tipo_cargue=tipo_cargue)
            
        if fecha_inicio:
            cargues_sicex = cargues_sicex.filter(fecha__date__gte=fecha_inicio)
        if fecha_fin:
            cargues_sicex = cargues_sicex.filter(fecha__date__lte=fecha_fin)
        if posicion:
            cargues_sicex = cargues_sicex.filter(posicion__icontains=posicion)
        if aduana_embarque:
            cargues_sicex = cargues_sicex.filter(aduana_embarque__icontains=aduana_embarque)
        if continente:
            cargues_sicex = cargues_sicex.filter(continente__icontains=continente)
        if via:
            cargues_sicex = cargues_sicex.filter(via__icontains=via)    

        if not cargues_sicex:
            return Response({
                "success": False,
                "detail": "No se encontraron registros."
            }, status=status.HTTP_404_NOT_FOUND)
        
        total_toneladas = cargues_sicex.aggregate(total_toneladas_neto=Sum('total_toneladas_neto'))['total_toneladas_neto'] or 0
     
        # 1. Agrupar por país con suma
        tabla_pais = list(cargues_sicex.values('pais').annotate(
            total_toneladas_neto=Sum('total_toneladas_neto')
        ).order_by('-total_toneladas_neto'))

        for item in tabla_pais:
            toneladas = float(item['total_toneladas_neto']) or 0
            item['porcentaje'] = round((toneladas * 100.0 / float(total_toneladas)), 2) if total_toneladas else 0

        # 2. Agrupar por empresa con suma
        tabla_empresa = list(cargues_sicex.values('empresa_declarante').annotate(
            total_toneladas_neto=Sum('total_toneladas_neto')
        ).order_by('-total_toneladas_neto'))

        for item in tabla_empresa:
            toneladas = float(item['total_toneladas_neto']) or 0
            item['porcentaje'] = round((toneladas * 100.0 / float(total_toneladas)), 2) if total_toneladas else 0

        data_agno_comparativo = {}

        return Response({
            "success": True,
            "data": {
                "total_toneladas": formato_numero(total_toneladas),
                "tabla_pais": list(tabla_pais),
                "tabla_empresa": list(tabla_empresa),
                "data_agno_comparativo": data_agno_comparativo,
            }
        })
