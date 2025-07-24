import math
from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from datetime import datetime
from permissions.permissions_reportes import PermisoConsultarReporteLibroCompra
from recaudos.models.recaudos_models import FacturaUnica, Pagos
from recaudos.serializers.pagos_serializer import ObtenerPagosSerializer, PagosSerializer
from recaudos.models.recaudos_models import LiquidacionesFacturaUnica
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.views.cartera_view import obtener_url_documento
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from reportes import serializers
from reportes.serializers.reportes_serializers import FacturaUnicaRecaudadorSerializer
from seguridad.utils import Util
from django.utils.dateparse import parse_date
from seguridad.models.transversal_models import Personas
from django.db.models import Sum
from rest_framework.pagination import PageNumberPagination

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size' 
    max_page_size = 100  

    def get_paginated_response(self, data):
        total_pages = math.ceil(self.page.paginator.count / self.page.paginator.per_page)
        current_page = self.page.number

        return Response({
            "success": True,
            "count": self.page.paginator.count,
            "total_pages": total_pages,
            "current_page": current_page,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "data": data
        })

class FacturasPorRecaudadorView(APIView):
    permission_classes = [IsAuthenticated, PermisoConsultarReporteLibroCompra]
    pagination_class = CustomPagination

    def get(self, request):
        id_recaudador = request.query_params.get('id_recaudador')
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')

        # Validar parámetro requerido
        if not id_recaudador:
            return Response({
                "success": False,
                'detail': 'Parámetro requerido: id_recaudador'}, 
                status=status.HTTP_400_BAD_REQUEST)

        # Validar que el recaudador exista
        try:
            recaudador = Personas.objects.get(id_persona=id_recaudador)
        except Personas.DoesNotExist:
            return Response({
                "success": False,
                'detail': 'El recaudador no existe.'}, 
                status=status.HTTP_404_NOT_FOUND)

        # Validar formato de fechas solo si se envían
        if fecha_inicio:
            try:
                fecha_inicio = parse_date(fecha_inicio)
                if not fecha_inicio:
                    raise ValueError
            except Exception:
                return Response({
                    "success": False,
                    "detail": "Formato inválido para 'fecha_inicio'."
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            fecha_inicio = None

        if fecha_final:
            try:
                fecha_final = parse_date(fecha_final)
                if not fecha_final:
                    raise ValueError
            except Exception:
                return Response({
                    "success": False,
                    "detail": "Formato inválido para 'fecha_final'."
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            fecha_final = None

        # Validar rango de fechas si ambos existen
        if fecha_inicio and fecha_final and fecha_inicio > fecha_final:
            return Response({
                "success": False,
                'detail': 'La fecha de inicio no puede ser mayor que la fecha final.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Construir filtros dinámicamente
        filtros = {'id_persona_recaudador': id_recaudador}
        if fecha_inicio:
            filtros['fecha_compra__date__gte'] = fecha_inicio
        if fecha_final:
            filtros['fecha_compra__date__lte'] = fecha_final

        facturas = FacturaUnica.objects.filter(**filtros).order_by('-nro_factura_unica')

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(facturas, request)
        serializer = FacturaUnicaRecaudadorSerializer(page, many=True)

        valor_cuota_fomento_total = facturas.aggregate(total=Sum('cuota_fomento'))['total'] or 0

        return paginator.get_paginated_response({
            'facturas': serializer.data,
            'Valor_cuota_fomento_total': valor_cuota_fomento_total
        })