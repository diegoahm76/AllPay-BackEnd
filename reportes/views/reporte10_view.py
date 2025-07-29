import math
from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from permissions.permissions_reportes import PermisoConsultarReporteLibroCompra, PermisoConsultarReportePrecioNacional
from recaudos.models.recaudos_models import FacturaUnica, Pagos, LiquidacionesFacturaUnica, PorcentajesCobro, FechasCierre, DetallesFacturaUnica
from recaudos.serializers.pagos_serializer import ObtenerPagosSerializer, PagosSerializer
from recaudos.models.recaudos_models import LiquidacionesFacturaUnica
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.views.cartera_view import obtener_url_documento
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from reportes import serializers
from reportes.serializers.reportes_serializers import FacturaUnicaRecaudadorSerializer, PrecioNacionalCacaoSerializer, ConsolidadoProduccionNacionalCacaoSerializer
from seguridad.utils import Util
from django.utils.dateparse import parse_date
from seguridad.models.transversal_models import Personas, Municipio, Departamento
from django.db.models import Sum, Count, Q, F, DecimalField
from rest_framework.pagination import PageNumberPagination
from decimal import Decimal
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from datetime import timedelta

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
    
class ConsolidadoProduccionNacionalCacaoView(APIView):
    """Vista para el Reporte 10: Consolidado Producción Nacional de Cacao"""
    permission_classes = [IsAuthenticated, PermisoConsultarReportePrecioNacional]  # Usar el mismo permiso por ahora
    pagination_class = CustomPagination

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')
        municipio_id = request.query_params.get('municipio')
        departamento_id = request.query_params.get('departamento')

        # Validar parámetros requeridos
        if not fecha_inicio or not fecha_final:
            return Response({
                "success": False,
                'detail': 'Los parámetros fecha_inicio y fecha_final son obligatorios'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar formato de fechas
        try:
            fecha_inicio = parse_date(fecha_inicio)
            if not fecha_inicio:
                raise ValueError
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio'. Use YYYY-MM-DD."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_final = parse_date(fecha_final)
            if not fecha_final:
                raise ValueError
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_final'. Use YYYY-MM-DD."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar rango de fechas
        if fecha_inicio > fecha_final:
            return Response({
                "success": False,
                'detail': 'La fecha de inicio no puede ser mayor que la fecha final.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Construir filtros dinámicamente
        filtros = {
            'fecha_compra__date__gte': fecha_inicio,
            'fecha_compra__date__lte': fecha_final
        }

        # Agregar filtros opcionales por ID
        if municipio_id:
            try:
                municipio = Municipio.objects.get(cod_municipio=municipio_id)
                filtros['id_municipio_cacao'] = municipio
            except Municipio.DoesNotExist:
                return Response({
                    "success": False,
                    'detail': 'El municipio especificado no existe.'
                }, status=status.HTTP_404_NOT_FOUND)

        if departamento_id:
            try:
                departamento = Departamento.objects.get(cod_departamento=departamento_id)
                filtros['id_departamento_cacao'] = departamento
            except Departamento.DoesNotExist:
                return Response({
                    "success": False,
                    'detail': 'El departamento especificado no existe.'
                }, status=status.HTTP_404_NOT_FOUND)

        # Obtener facturas con los filtros aplicados
        print(f"🔍 [DEBUG] Iniciando consulta de facturas consolidado con filtros: {filtros}")
        facturas = FacturaUnica.objects.filter(**filtros)
        print(f"📊 [DEBUG] Se encontraron {facturas.count()} facturas para consolidado")

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Calcular consolidado y totales en paralelo
        print("⚙️ [DEBUG] Iniciando cálculos consolidado en paralelo...")
        
        # Usar ThreadPoolExecutor para ejecutar ambos cálculos en paralelo
        with ThreadPoolExecutor(max_workers=2) as executor:
            # Enviar ambas tareas al pool de hilos
            future_consolidado = executor.submit(self.calcular_consolidado_por_ubicacion, facturas)
            future_totales_mes = executor.submit(self.calcular_totales_por_mes, facturas)
            
            # Obtener resultados conforme se completan
            print("🔄 [DEBUG] Esperando resultados de cálculos consolidado...")
            datos_consolidado = future_consolidado.result()
            totales_por_mes = future_totales_mes.result()
            
        print("✅ [DEBUG] Cálculos consolidado completados")

        # Aplicar paginación a los datos consolidados
        print("📄 [DEBUG] Aplicando paginación al consolidado...")
        paginator = self.pagination_class()
        
        # Convertir la lista a un objeto que simule un queryset para la paginación
        from django.core.paginator import Paginator as DjangoPaginator
        django_paginator = DjangoPaginator(datos_consolidado, paginator.page_size)
        
        # Obtener número de página desde query params
        page_number = request.query_params.get('page', 1)
        try:
            page_number = int(page_number)
        except (ValueError, TypeError):
            page_number = 1
            
        # Obtener la página específica
        try:
            page = django_paginator.page(page_number)
        except:
            page = django_paginator.page(1)
        
        # Serializar solo los datos de la página actual
        serializer = ConsolidadoProduccionNacionalCacaoSerializer(page.object_list, many=True)
        
        # Calcular información de paginación
        total_pages = django_paginator.num_pages
        current_page = page.number
        
        # URLs de navegación
        next_url = None
        previous_url = None
        
        if page.has_next():
            next_url = request.build_absolute_uri(f"?{request.GET.urlencode()}&page={page.next_page_number()}")
            next_url = next_url.replace(f"&page={page_number}", "").replace(f"page={page_number}&", "").replace(f"page={page_number}", "")
            if "?" in next_url and not next_url.endswith("?"):
                next_url += f"&page={page.next_page_number()}"
            else:
                next_url += f"?page={page.next_page_number()}"
                
        if page.has_previous():
            previous_url = request.build_absolute_uri(f"?{request.GET.urlencode()}&page={page.previous_page_number()}")
            previous_url = previous_url.replace(f"&page={page_number}", "").replace(f"page={page_number}&", "").replace(f"page={page_number}", "")
            if "?" in previous_url and not previous_url.endswith("?"):
                previous_url += f"&page={page.previous_page_number()}"
            else:
                previous_url += f"?page={page.previous_page_number()}"

        return Response({
            "success": True,
            "count": len(datos_consolidado),
            "total_pages": total_pages,
            "current_page": current_page,
            "next": next_url,
            "previous": previous_url,
            "data": {
                "consolidado": serializer.data,
                "totales_por_mes": totales_por_mes
            }
        }, status=status.HTTP_200_OK)

    def procesar_ubicacion(self, ubicacion_info, facturas):
        """Procesa una ubicación (departamento/municipio) y calcula sus datos mensuales"""
        try:
            departamento_nombre = ubicacion_info['departamento']
            municipio_nombre = ubicacion_info['municipio']
            departamento_id = ubicacion_info['departamento_id']
            municipio_id = ubicacion_info['municipio_id']
            
            print(f"🔄 [DEBUG] Procesando ubicación {departamento_nombre}/{municipio_nombre} en hilo separado")
            
            # Filtrar facturas para esta ubicación
            facturas_ubicacion = facturas.filter(
                id_departamento_cacao=departamento_id,
                id_municipio_cacao=municipio_id
            )
            
            print(f"📋 [DEBUG] Ubicación {departamento_nombre}/{municipio_nombre} tiene {facturas_ubicacion.count()} facturas")
            
            # Inicializar datos mensuales
            resultado = {
                'departamento': departamento_nombre,
                'municipio': municipio_nombre,
            }
            
            # Calcular datos por mes
            meses = [
                'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
                'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'
            ]
            
            for i, mes in enumerate(meses, 1):
                # Filtrar facturas del mes específico
                facturas_mes = facturas_ubicacion.filter(fecha_compra__month=i)
                
                # Calcular agregaciones para el mes
                agregaciones = facturas_mes.aggregate(
                    total_kilos=Sum('total_kilos'),
                    total_cuota_fomento=Sum('cuota_fomento')
                )
                
                resultado[f'{mes}_total_kilos'] = int(agregaciones['total_kilos'] or 0)
                resultado[f'{mes}_total_cuota_fomento'] = int(agregaciones['total_cuota_fomento'] or 0)
            
            print(f"✅ [DEBUG] Ubicación {departamento_nombre}/{municipio_nombre} procesada exitosamente")
            return resultado
            
        except Exception as e:
            print(f"❌ [ERROR] Error procesando ubicación {ubicacion_info}: {str(e)}")
            return None

    def calcular_consolidado_por_ubicacion(self, facturas):
        """Calcula el consolidado agrupado por departamento/municipio usando ThreadPoolExecutor"""
        print("🔄 [DEBUG] Iniciando calcular_consolidado_por_ubicacion con concurrencia...")
        
        # Obtener ubicaciones únicas (departamento + municipio)
        print("🌍 [DEBUG] Obteniendo ubicaciones únicas...")
        ubicaciones_query = facturas.values(
            'id_departamento_cacao', 'id_municipio_cacao',
            'id_departamento_cacao__nombre', 'id_municipio_cacao__nombre'
        ).distinct()
        
        ubicaciones = []
        for ubicacion in ubicaciones_query:
            ubicaciones.append({
                'departamento': ubicacion['id_departamento_cacao__nombre'],
                'municipio': ubicacion['id_municipio_cacao__nombre'],
                'departamento_id': ubicacion['id_departamento_cacao'],
                'municipio_id': ubicacion['id_municipio_cacao']
            })
        
        print(f"🌍 [DEBUG] Se encontraron {len(ubicaciones)} ubicaciones únicas")
        
        # Lista thread-safe para almacenar resultados
        datos_consolidado = []
        
        # Usar ThreadPoolExecutor para procesar ubicaciones en paralelo
        print("🚀 [DEBUG] Iniciando procesamiento consolidado concurrente...")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            # Enviar todas las tareas al pool de hilos
            future_to_ubicacion = {
                executor.submit(self.procesar_ubicacion, ubicacion, facturas): ubicacion 
                for ubicacion in ubicaciones
            }
            
            # Recopilar resultados conforme se completan
            completed_count = 0
            for future in as_completed(future_to_ubicacion):
                ubicacion = future_to_ubicacion[future]
                completed_count += 1
                
                try:
                    resultado = future.result()
                    if resultado is not None:
                        datos_consolidado.append(resultado)
                        print(f"✅ [DEBUG] Completado {completed_count}/{len(ubicaciones)} ubicaciones")
                    else:
                        print(f"⚠️ [WARNING] Ubicación {ubicacion} devolvió resultado nulo")
                        
                except Exception as e:
                    print(f"❌ [ERROR] Error obteniendo resultado para ubicación {ubicacion}: {str(e)}")
        
        print(f"🎉 [DEBUG] Procesamiento consolidado completado. {len(datos_consolidado)} ubicaciones procesadas")
        return datos_consolidado

    def calcular_totales_por_mes(self, facturas):
        """Calcula los totales consolidados por mes"""
        print("📊 [DEBUG] Iniciando cálculo de totales por mes...")
        
        totales_por_mes = {}
        
        # Calcular totales para cada mes
        meses = [
            ('enero', 1), ('febrero', 2), ('marzo', 3), ('abril', 4),
            ('mayo', 5), ('junio', 6), ('julio', 7), ('agosto', 8),
            ('septiembre', 9), ('octubre', 10), ('noviembre', 11), ('diciembre', 12)
        ]
        
        for mes_nombre, mes_numero in meses:
            print(f"🔢 [DEBUG] Calculando totales para {mes_nombre}...")
            
            facturas_mes = facturas.filter(fecha_compra__month=mes_numero)
            agregaciones = facturas_mes.aggregate(
                total_kilos=Sum('total_kilos'),
                total_cuota_fomento=Sum('cuota_fomento')
            )
            
            totales_por_mes[mes_nombre] = {
                'total_kilos': int(agregaciones['total_kilos'] or 0),
                'total_cuota_fomento': int(agregaciones['total_cuota_fomento'] or 0)
            }
        
        print("✅ [DEBUG] Totales por mes completados")
        return totales_por_mes