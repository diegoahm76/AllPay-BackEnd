from datetime import datetime
from dateutil.relativedelta import relativedelta
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from recaudos.models.recaudos_models import FacturaUnica
from django.db.models import Sum
from reportes.serializers.reportes_serializers import TableroComprasSerializer
from reportes.utils import CustomPagination, UtilsReportes

class TableroControlComprasCacaoTabla(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = TableroComprasSerializer
    pagination_class = CustomPagination

    def get(self, request, *args, **kwargs):
        fecha_inicio_str = request.query_params.get('fecha_inicio', None)
        fecha_fin_str = request.query_params.get('fecha_fin', None)
        estado = request.query_params.get('estado', None)
        departamento = request.query_params.get('departamento', None)
        municipio = request.query_params.get('municipio', None)

        if not fecha_inicio_str or not fecha_fin_str:
            return Response({"error": "Las fechas de inicio y fin son requeridas."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d')
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d')
        except (ValueError, TypeError):
            return Response({"error": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        
        if fecha_inicio > fecha_fin:
            return Response({"error": "La fecha de inicio no puede ser mayor que la fecha de fin."}, status=status.HTTP_400_BAD_REQUEST)

        # Filtrar las facturas por fecha
        facturas = FacturaUnica.objects.filter(fecha__range=(fecha_inicio, fecha_fin))

        if estado:
            facturas = facturas.filter(estado=estado)
        if departamento:
            facturas = facturas.filter(departamento=departamento)
        if municipio:
            facturas = facturas.filter(municipio=municipio)

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Aplicar paginación
        paginator = self.pagination_class()
        paginated_facturas = paginator.paginate_queryset(facturas, request)

        serializer = self.serializer_class(paginated_facturas, many=True)
        return paginator.get_paginated_response({
            'facturas': serializer.data
        })
    
class TableroControlComprasCacao(APIView):
    permission_classes = [IsAuthenticated]


    def get(self, request, *args, **kwargs):
        fecha_inicio_str = request.query_params.get('fecha_inicio', None)
        fecha_fin_str = request.query_params.get('fecha_fin', None)
        estado = request.query_params.get('estado', None)
        departamento = request.query_params.get('departamento', None)
        municipio = request.query_params.get('municipio', None)

        if not fecha_inicio_str or not fecha_fin_str:
            return Response({"error": "Las fechas de inicio y fin son requeridas."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d')
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d')
        except (ValueError, TypeError):
            return Response({"error": "Invalid date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        
        if fecha_inicio > fecha_fin:
            return Response({"error": "La fecha de inicio no puede ser mayor que la fecha de fin."}, status=status.HTTP_400_BAD_REQUEST)

        # Filtrar las facturas por fecha
        facturas = FacturaUnica.objects.filter(fecha__range=(fecha_inicio, fecha_fin))

        if estado:
            facturas = facturas.filter(estado=estado)
        if departamento:
            facturas = facturas.filter(departamento=departamento)
        if municipio:
            facturas = facturas.filter(municipio=municipio)

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)
