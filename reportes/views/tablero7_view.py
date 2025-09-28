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
from reportes.utils import CustomPagination
from recaudos.choices.cod_estado_factura_choices import cod_estado_factura_CHOICES
from seguridad.models.transversal_models import Departamento, Municipio 

class TableroControlComprasCacaoTabla(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = TableroComprasSerializer
    pagination_class = CustomPagination

    def get(self, request, *args, **kwargs):
        fecha_inicio_str = request.query_params.get('fecha_inicio', None)
        fecha_fin_str = request.query_params.get('fecha_fin', None)
        estado = request.query_params.get('estado', None)
        id_departamento = request.query_params.get('id_departamento', None)
        id_municipio = request.query_params.get('id_municipio', None)
        id_recaudador = request.query_params.get('id_recaudador', None)
        sin_paginacion = request.query_params.get('sin_paginacion', 'false').lower() in ['true', '1', 'si', 'yes']

        if not fecha_inicio_str or not fecha_fin_str:
            return Response({"success": False, "detail": "Las fechas de inicio y fin son requeridas."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d')
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d')
        except (ValueError, TypeError):
            return Response({"success": False, "detail": "El formato de fecha es inválido. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        if fecha_inicio > fecha_fin:
            return Response({"success": False, "detail": "La fecha de inicio no puede ser mayor que la fecha de fin."}, status=status.HTTP_400_BAD_REQUEST)

        # Filtrar las facturas por fecha y ordenar por fecha descendente
        facturas = FacturaUnica.objects.filter(fecha_compra__range=(fecha_inicio, fecha_fin)).order_by('-fecha_compra')

        if estado:
            facturas = facturas.filter(estado_factura=estado)
        if id_departamento:
            try:
                id_departamento = int(id_departamento)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de departamento es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_departamento_cacao=id_departamento)
        if id_municipio:
            try:
                id_municipio = int(id_municipio)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de municipio es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_municipio_cacao=id_municipio)
        if id_recaudador:
            try:
                id_recaudador = int(id_recaudador)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de recaudador es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_persona_recaudador=id_recaudador)

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Calcular totales antes de la paginación
        totales = facturas.aggregate(
            total_kilos=Sum('total_kilos'),
            total_cuota_fomento=Sum('cuota_fomento'),
            total_valor_bruto=Sum('valor_bruto'),
            total_valor_neto=Sum('valor_neto')
        )

        totales_data = {
            'total_kilos': totales['total_kilos'] or 0,
            'total_cuota_fomento': totales['total_cuota_fomento'] or 0,
            'total_valor_bruto': totales['total_valor_bruto'] or 0,
            'total_valor_neto': totales['total_valor_neto'] or 0
        }

        # Lógica condicional para paginación
        if sin_paginacion:
            # Sin paginación: retornar todos los datos
            serializer = self.serializer_class(facturas, many=True)
            return Response({
                'success': True,
                'data': {
                    'facturas': serializer.data,
                    'totales': totales_data,
                    'total_registros': facturas.count()
                },
                'message': 'Tablero de control consultado exitosamente (sin paginación).'
            }, status=status.HTTP_200_OK)
        else:
            # Con paginación: usar el paginador
            paginator = self.pagination_class()
            paginated_facturas = paginator.paginate_queryset(facturas, request)
            serializer = self.serializer_class(paginated_facturas, many=True)
            return paginator.get_paginated_response({
                'facturas': serializer.data,
                'totales': totales_data
            })
    
class TableroControlComprasCacao(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        fecha_inicio_str = request.query_params.get('fecha_inicio', None)
        fecha_fin_str = request.query_params.get('fecha_fin', None)
        estado = request.query_params.get('estado', None)
        id_departamento = request.query_params.get('id_departamento', None)
        id_municipio = request.query_params.get('id_municipio', None)
        id_recaudador = request.query_params.get('id_recaudador', None)

        if not fecha_inicio_str or not fecha_fin_str:
            return Response({"success": False, "detail": "Las fechas de inicio y fin son requeridas."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d')
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d')
        except (ValueError, TypeError):
            return Response({"success": False, "detail": "El formato de fecha es inválido. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)

        if fecha_inicio > fecha_fin:
            return Response({"success": False, "detail": "La fecha de inicio no puede ser mayor que la fecha de fin."}, status=status.HTTP_400_BAD_REQUEST)

        # Filtrar las facturas por fecha
        facturas = FacturaUnica.objects.filter(fecha_compra__range=(fecha_inicio, fecha_fin))

        if estado:
            facturas = facturas.filter(estado_factura=estado)
        if id_departamento:
            try:
                id_departamento = int(id_departamento)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de departamento es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_departamento_cacao=id_departamento)
        if id_municipio:
            try:
                id_municipio = int(id_municipio)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de municipio es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_municipio_cacao=id_municipio)
        if id_recaudador:
            try:
                id_recaudador = int(id_recaudador)
            except (ValueError, TypeError):
                return Response({"success": False, "detail": "El formato del ID de recaudador es inválido."}, status=status.HTTP_400_BAD_REQUEST)
            facturas = facturas.filter(id_persona_recaudador=id_recaudador)

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Agregar nombre del estado de factura
        tabla_estado = facturas.values('estado_factura').annotate(
            kilos = Sum('total_kilos'),
            valor_bruto=Sum('valor_bruto'),
            cuota_fomento=Sum('cuota_fomento')
            ).order_by('estado_factura')
        
        for item in tabla_estado:
            estado_codigo = item['estado_factura']
            estado_nombre = dict(cod_estado_factura_CHOICES).get(estado_codigo, "Desconocido")
            item['estado_factura'] = str(estado_nombre).upper()

        tabla_cuota_departamento = facturas.values('id_departamento_cacao').annotate(
            valor_bruto=Sum('valor_bruto'),
            cuota_fomento=Sum('cuota_fomento')
        ).order_by('id_departamento_cacao__nombre')

        for item in tabla_cuota_departamento:
            departamento_codigo = item['id_departamento_cacao']
            try:
                departamento_nombre = Departamento.objects.get(cod_departamento=departamento_codigo).nombre
            except (ValueError, TypeError, Departamento.DoesNotExist):
                departamento_nombre = "Desconocido"
            item['departamento_cacao'] = str(departamento_nombre).upper()

        tabla_kilo_departamento = None
        if id_departamento:
            tabla_kilo_departamento = facturas.values('id_municipio_cacao').annotate(
                total_kilos=Sum('total_kilos'),
                cuota_fomento=Sum('cuota_fomento')
            ).order_by('id_municipio_cacao__nombre')

            for item in tabla_kilo_departamento:
                municipio_codigo = item['id_municipio_cacao']
                try:
                    municipio_nombre = Municipio.objects.get(cod_municipio=municipio_codigo).nombre
                except (ValueError, TypeError, Municipio.DoesNotExist):
                    municipio_nombre = "Desconocido"

                item['municipio_cacao'] = str(municipio_nombre).upper()

        return Response({
            "success": True,
            "tabla_estado": tabla_estado,
            "tabla_cuota_departamento": tabla_cuota_departamento,
            "tabla_kilo_departamento": tabla_kilo_departamento
        }, status=status.HTTP_200_OK)