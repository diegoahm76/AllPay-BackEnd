import math
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.models.recaudos_models import Pagos
from recaudos.utils import Utils
from recaudos.views.cartera_view import obtener_url_documento
from rest_framework.pagination import PageNumberPagination
from seguridad.models.transversal_models import Personas
from seguridad.utils import Util
from reportes.serializers.reportes_serializers import ReportePagosEnLineaSerializer
from datetime import datetime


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
    

class ReportePagosEnLineaView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination
    serializer_class = ReportePagosEnLineaSerializer

    def get(self, request):
        # Obtener filtros de fecha
        fecha_inicio = self.request.query_params.get('fecha_inicio', None)
        fecha_fin = self.request.query_params.get('fecha_fin', None)
        
        # Query base desde Pagos
        pagos = Pagos.objects.all()
        # Aplicar filtros de fecha
        if fecha_inicio:
            try:
                fecha_inicio_parsed = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                pagos = pagos.filter(fecha_estado_pago__date__gte=fecha_inicio_parsed)
            except ValueError:
                pass  # Ignorar si el formato de fecha es incorrecto
                
        if fecha_fin:
            try:
                fecha_fin_parsed = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
                pagos = pagos.filter(fecha_estado_pago__date__lte=fecha_fin_parsed)
            except ValueError:
                pass  # Ignorar si el formato de fecha es incorrecto

        # Ordenar por fecha de estado de pago
        pagos = pagos.order_by('-fecha_estado_pago')
        if not pagos.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron pagos para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(pagos, request)
        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class DescargarReportePagosEnLineaView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination
    serializer_class = ReportePagosEnLineaSerializer

    def get_nombre_recaudador(self, persona):
        recaudador = Personas.objects.filter(id_persona=persona.id_persona).first()
        if recaudador.tipo_persona == 'N':
            return ' '.join([
                recaudador.primer_nombre or '',
                recaudador.segundo_nombre or '',
                recaudador.primer_apellido or '',
                recaudador.segundo_apellido or ''
            ]).strip()
        else:
            return recaudador.razon_social or recaudador.nombre_comercial

    def get(self, request):
        # Obtener filtros de fecha
        fecha_inicio = self.request.query_params.get('fecha_inicio', None)
        fecha_fin = self.request.query_params.get('fecha_fin', None)
        
        # Query base desde Pagos
        pagos = Pagos.objects.all()
        # Aplicar filtros de fecha
        if fecha_inicio:
            try:
                fecha_inicio_parsed = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                pagos = pagos.filter(fecha_estado_pago__date__gte=fecha_inicio_parsed)
            except ValueError:
                pass  # Ignorar si el formato de fecha es incorrecto
                
        if fecha_fin:
            try:
                fecha_fin_parsed = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
                pagos = pagos.filter(fecha_estado_pago__date__lte=fecha_fin_parsed)
            except ValueError:
                pass  # Ignorar si el formato de fecha es incorrecto

        # Ordenar por fecha de estado de pago
        pagos = pagos.order_by('-fecha_estado_pago')
        if not pagos.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron pagos para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        id_plantilla = PlantillasDoc.objects.filter(nombre="Plantilla Reporte Pagos Linea").first()
        
        # Obtener el archivo asociado a la factura 
        variables = {
            "fechainicio": Utils.formatear_fecha(fecha_inicio),
            "fechafinal": Utils.formatear_fecha(fecha_fin),
        }

        items = []
        v_totalcuota = 0
        v_totalinteres = 0

        for pago in pagos:
            # Asignar los valores de cada campo del pago a las variables
            items.append({
                'fregistro': pago.fecha_estado_pago.strftime('%d-%m-%Y') if pago.fecha_estado_pago else '',
                'nitrecaudador': pago.id_liquidacion_pago.id_persona_liquida.numero_documento if pago.id_liquidacion_pago else '',
                'nrecaudador': f"{pago.id_persona_recaudador.primer_nombre} {pago.id_persona_recaudador.primer_apellido}" if pago.id_persona_recaudador else '',
                'fcompra': pago.fecha_compra.strftime('%d-%m-%Y') if pago.fecha_compra else '',
                'nfactura': pago.numero_factura,
                'vcuota': str(pago.valor_cuota),
                'valorinteres': str(pago.valor_interes),
                'fpago': pago.fecha_pago.strftime('%d-%m-%Y') if pago.fecha_pago else '',
                'ncomprobante': pago.numero_comprobante,
            })
            v_totalcuota += pago.valor_cuota or 0
            v_totalinteres += pago.valor_interes or 0
        
        variables['items'] = items
        variables['totalcuota'] = str(v_totalcuota)
        variables['totalinteres'] = str(v_totalinteres)
        url_documento = obtener_url_documento(request, id_plantilla.id_plantilla_doc, variables, True)
        documento_generado = DocumentosGenerados.objects.filter(id_documento_generado=url_documento).first()
        if not documento_generado:
            raise ValidationError("Documento no encontrado.")
        
        documento_generado.id_documento_generado
        if not documento_generado.documento_generado:
            return Response({
                "success": False,
                "detail": "No se encontró el documento generado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        data_response = {
            "id_documento_generado": documento_generado.id_documento_generado,
            "documento_generado": documento_generado.documento_generado.name,
            "archivo": Util.obtener_archivos(documento_generado.documento_generado.name)
        }

        return Response({
            "success": True,
            "detail": "Documento generado correctamente.",
            "data": data_response
        }, status=status.HTTP_200_OK)