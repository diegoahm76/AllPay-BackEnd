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


class PrecioNacionalCacaoView(APIView):
    """Vista para el Reporte 7: Precio Nacional del Cacao"""
    permission_classes = [IsAuthenticated, PermisoConsultarReportePrecioNacional]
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
        print(f"🔍 [DEBUG] Iniciando consulta de facturas con filtros: {filtros}")
        facturas = FacturaUnica.objects.filter(**filtros)
        print(f"📊 [DEBUG] Se encontraron {facturas.count()} facturas")

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Agrupar por recaudador y calcular totales en paralelo
        print("⚙️ [DEBUG] Iniciando cálculos en paralelo...")
        
        # Usar ThreadPoolExecutor para ejecutar ambos cálculos en paralelo
        with ThreadPoolExecutor(max_workers=2) as executor:
            # Enviar ambas tareas al pool de hilos
            future_recaudadores = executor.submit(self.calcular_datos_por_recaudador, facturas)
            future_totales = executor.submit(self.calcular_totales_generales_optimizado, facturas)
            
            # Obtener resultados conforme se completan
            print("🔄 [DEBUG] Esperando resultados de cálculos paralelos...")
            datos_recaudadores = future_recaudadores.result()
            totales = future_totales.result()
            
        print("✅ [DEBUG] Cálculos paralelos completados")

        # Aplicar paginación a los datos de recaudadores
        print("📄 [DEBUG] Aplicando paginación...")
        paginator = self.pagination_class()
        
        # Convertir la lista a un objeto que simule un queryset para la paginación
        from django.core.paginator import Paginator as DjangoPaginator
        django_paginator = DjangoPaginator(datos_recaudadores, paginator.page_size)
        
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
        serializer = PrecioNacionalCacaoSerializer(page.object_list, many=True)
        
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
            "count": len(datos_recaudadores),
            "total_pages": total_pages,
            "current_page": current_page,
            "next": next_url,
            "previous": previous_url,
            "data": {
                "recaudadores": serializer.data,
                "totales": totales
            }
        }, status=status.HTTP_200_OK)

    def procesar_recaudador(self, recaudador_id, facturas):
        """Procesa un solo recaudador y devuelve sus datos calculados"""
        try:
            print(f"🔄 [DEBUG] Procesando recaudador {recaudador_id} en hilo separado")
            
            # Filtrar facturas para este recaudador
            facturas_recaudador = facturas.filter(id_persona_recaudador=recaudador_id)
            print(f"📋 [DEBUG] Recaudador {recaudador_id} tiene {facturas_recaudador.count()} facturas")
            
            # Obtener objeto recaudador
            recaudador = Personas.objects.get(id_persona=recaudador_id)
            
            # Calcular totales por recaudador usando agregaciones optimizadas
            print(f"💰 [DEBUG] Calculando agregaciones para recaudador {recaudador_id}...")
            agregaciones = facturas_recaudador.aggregate(
                total_kilos=Sum('total_kilos'),
                total_valor_bruto=Sum('valor_bruto'),
                total_cuota_fomento=Sum('cuota_fomento')
            )
            
            total_kilos = agregaciones['total_kilos'] or Decimal('0')
            total_valor_bruto = agregaciones['total_valor_bruto'] or Decimal('0')
            total_cuota_fomento = agregaciones['total_cuota_fomento'] or Decimal('0')
            
            # Calcular TOTAL PRECIO KILO optimizado con una sola consulta
            print(f"🧮 [DEBUG] Calculando precio kilo para recaudador {recaudador_id}...")
            
            # Optimización: usar una consulta con JOIN para obtener todos los detalles de una vez
            detalles_sum = DetallesFacturaUnica.objects.filter(
                id_factura_unica__in=facturas_recaudador
            ).aggregate(
                total_precio_kilo=Sum(F('valor_kilo') * F('nro_kilos'), output_field=DecimalField())
            )
            
            total_precio_kilo = detalles_sum['total_precio_kilo'] or Decimal('0')
            
            # Aplicar la fórmula del precio promedio corregida
            # PRECIO PROMEDIO = TOTAL CUOTA FOMENTO / 0.03 / TOTAL KILOS
            precio_promedio = Decimal('0')
            if total_kilos > 0:
                precio_promedio = total_cuota_fomento / Decimal('0.03') / total_kilos
            
            # Calcular intereses
            print(f"🏦 [DEBUG] Calculando intereses para recaudador {recaudador_id}...")
            total_intereses = self.calcular_intereses_recaudador(facturas_recaudador)
            
            # Obtener información del recaudador
            nombre_recaudador = self.obtener_nombre_recaudador(recaudador)
            tipo_recaudador = self.obtener_tipo_recaudador(recaudador)
            
            resultado = {
                'nit_cc_recaudador': recaudador.numero_documento,
                'nombre_recaudador': nombre_recaudador,
                'tipo_recaudador': tipo_recaudador,
                'total_kilos': int(total_kilos),
                'precio_promedio': int(round(precio_promedio)),
                'total_valor_cuota_fomento': int(total_cuota_fomento),
                'total_valor_intereses': int(round(total_intereses))
            }
            
            print(f"✅ [DEBUG] Recaudador {recaudador_id} procesado exitosamente")
            return resultado
            
        except Exception as e:
            print(f"❌ [ERROR] Error procesando recaudador {recaudador_id}: {str(e)}")
            return None

    def calcular_datos_por_recaudador(self, facturas):
        """Calcula los datos agrupados por recaudador usando ThreadPoolExecutor"""
        print("🔄 [DEBUG] Iniciando calcular_datos_por_recaudador con concurrencia...")
        
        # Obtener lista de recaudadores únicos
        print("👥 [DEBUG] Obteniendo lista de recaudadores únicos...")
        recaudadores = list(facturas.values_list('id_persona_recaudador', flat=True).distinct())
        print(f"👤 [DEBUG] Se encontraron {len(recaudadores)} recaudadores únicos")
        
        # Lista thread-safe para almacenar resultados
        datos_recaudadores = []
        
        # Usar ThreadPoolExecutor para procesar recaudadores en paralelo
        print("🚀 [DEBUG] Iniciando procesamiento concurrente con ThreadPoolExecutor...")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            # Enviar todas las tareas al pool de hilos
            future_to_recaudador = {
                executor.submit(self.procesar_recaudador, recaudador_id, facturas): recaudador_id 
                for recaudador_id in recaudadores
            }
            
            # Recopilar resultados conforme se completan
            completed_count = 0
            for future in as_completed(future_to_recaudador):
                recaudador_id = future_to_recaudador[future]
                completed_count += 1
                
                try:
                    resultado = future.result()
                    if resultado is not None:
                        datos_recaudadores.append(resultado)
                        print(f"✅ [DEBUG] Completado {completed_count}/{len(recaudadores)} recaudadores")
                    else:
                        print(f"⚠️ [WARNING] Recaudador {recaudador_id} devolvió resultado nulo")
                        
                except Exception as e:
                    print(f"❌ [ERROR] Error obteniendo resultado para recaudador {recaudador_id}: {str(e)}")
        
        print(f"🎉 [DEBUG] Procesamiento concurrente completado. {len(datos_recaudadores)} recaudadores procesados exitosamente")
        print("✅ [DEBUG] calcular_datos_por_recaudador completado")
        
        return datos_recaudadores
    
    def calcular_intereses_recaudador(self, facturas_recaudador):
        """Calcula los intereses totales para un recaudador usando la configuración correcta"""
        total_intereses = Decimal('0')
        fecha_actual = timezone.now().date()
        
        # Obtener la configuración de días de pago
        dias_pago = FechasCierre.objects.filter(cod_tipo_cobro_fecha="CF").values_list('dias_pago', flat=True).first()
        if not dias_pago:
            return total_intereses
        
        # Obtener tasa de interés
        porcentaje_cobro = PorcentajesCobro.objects.filter(cod_tipo_cobro="PI").first()
        if not porcentaje_cobro:
            return total_intereses
        
        tasa_interes = porcentaje_cobro.valor
        
        for factura in facturas_recaudador:
            # Calcular fecha límite de pago (mes siguiente + días de pago configurados)
            mes_siguiente = factura.fecha_compra + relativedelta(months=1)
            try:
                fecha_limite_pago = mes_siguiente.replace(day=dias_pago)
            except ValueError:
                # Si el día no existe en el mes (ej. 31 de febrero), usar el último día válido
                primer_dia_siguiente_mes = (mes_siguiente + relativedelta(months=1)).replace(day=1)
                fecha_limite_pago = primer_dia_siguiente_mes - timedelta(days=1)
            
            fecha_limite_pago_date = fecha_limite_pago.date() if isinstance(fecha_limite_pago, datetime) else fecha_limite_pago
            dias_mora = max((fecha_actual - fecha_limite_pago_date).days, 0)
            
            # Calcular intereses si hay mora
            if dias_mora > 0:
                intereses_factura = (factura.cuota_fomento * tasa_interes * Decimal(dias_mora)) / Decimal('365')
                total_intereses += intereses_factura
        
        return round(total_intereses, 2)
    
    def obtener_nombre_recaudador(self, recaudador):
        """Obtiene el nombre completo del recaudador"""
        if recaudador.tipo_persona == 'N':
            nombre_completo = " ".join(filter(None, [
                recaudador.primer_nombre,
                recaudador.segundo_nombre,
                recaudador.primer_apellido,
                recaudador.segundo_apellido
            ]))
            return nombre_completo.strip()
        else:
            return recaudador.razon_social or recaudador.nombre_comercial or ""
    
    def obtener_tipo_recaudador(self, recaudador):
        """Obtiene el tipo de recaudador"""
        if recaudador.cod_tipo_comprador:
            tipos = {
                'P': 'PROCESADOR',
                'C': 'COMERCIANTE', 
                'E': 'EXPORTADOR'
            }
            return tipos.get(recaudador.cod_tipo_comprador, recaudador.cod_tipo_comprador)
        return 'NO ESPECIFICADO'
    
    def calcular_totales_generales_optimizado(self, facturas):
        """Calcula los totales generales del reporte optimizado para ejecución en paralelo"""
        print("📊 [DEBUG] Iniciando cálculo de totales generales optimizado en hilo separado...")
        
        # Calcular agregaciones directamente desde las facturas (más eficiente)
        print("🔢 [DEBUG] Calculando agregaciones totales desde facturas...")
        agregaciones_facturas = facturas.aggregate(
            total_kilos=Sum('total_kilos'),
            total_cuota_fomento=Sum('cuota_fomento'),
            total_valor_bruto=Sum('valor_bruto')
        )
        
        total_kilos = agregaciones_facturas['total_kilos'] or Decimal('0')
        total_cuota_fomento = agregaciones_facturas['total_cuota_fomento'] or Decimal('0')
        
        # Calcular el precio promedio total usando la fórmula corregida
        print("🧮 [DEBUG] Calculando precio promedio total con fórmula corregida...")
        print(f"📋 [DEBUG] Total kilos: {total_kilos}")
        print(f"🎯 [DEBUG] Total cuota fomento: {total_cuota_fomento}")
        
        # Aplicar fórmula del precio promedio corregida
        # PRECIO PROMEDIO = TOTAL CUOTA FOMENTO / 0.03 / TOTAL KILOS
        precio_promedio_total = Decimal('0')
        if total_kilos > 0:
            precio_promedio_total = total_cuota_fomento / Decimal('0.03') / total_kilos
            print(f"📈 [DEBUG] Precio promedio total: {precio_promedio_total}")
        
        # Formatear valores como enteros
        def formatear_valor(valor):
            return int(round(valor))
        
        resultado = {
            'total_kilos': formatear_valor(total_kilos),
            'total_valor_cuota_fomento': formatear_valor(total_cuota_fomento),
            'precio_promedio_total': formatear_valor(precio_promedio_total)
        }
        
        print("✅ [DEBUG] Totales generales optimizados completados")
        return resultado

    def calcular_totales_generales(self, datos_recaudadores, facturas):
        """Calcula los totales generales del reporte (función legacy - mantenida por compatibilidad)"""
        print("📊 [DEBUG] Iniciando cálculo de totales generales...")
        
        print("🔢 [DEBUG] Sumando totales de recaudadores...")
        total_kilos = sum(Decimal(str(r['total_kilos'])) for r in datos_recaudadores)
        total_cuota_fomento = sum(Decimal(str(r['total_valor_cuota_fomento'])) for r in datos_recaudadores)
        total_intereses = sum(Decimal(str(r['total_valor_intereses'])) for r in datos_recaudadores)
        
        # Calcular el precio promedio total usando la fórmula exacta
        print("🧮 [DEBUG] Calculando precio promedio total con todas las facturas...")
        print(f"📋 [DEBUG] Total de facturas a procesar: {facturas.count()}")
        
        total_precio_kilo = Decimal('0')
        for i, factura in enumerate(facturas):
            if i % 100 == 0:  # Print cada 100 facturas
                print(f"  📄 [DEBUG] Procesando factura {i+1}/{facturas.count()} para totales")
            detalles = DetallesFacturaUnica.objects.filter(id_factura_unica=factura)
            for detalle in detalles:
                total_precio_kilo += detalle.valor_kilo * detalle.nro_kilos
        
        print(f"💰 [DEBUG] Total precio kilo calculado: {total_precio_kilo}")
        print(f"🎯 [DEBUG] Total cuota fomento: {total_cuota_fomento}")
        
        precio_promedio_total = Decimal('0')
        if total_cuota_fomento > 0:
            precio_promedio_total = total_precio_kilo / Decimal('0.03') / total_cuota_fomento
            print(f"📈 [DEBUG] Precio promedio total calculado: {precio_promedio_total}")
        
        # Formatear valores: enteros si no hay decimales significativos, decimal si los hay
        def formatear_valor(valor):
            # Redondear a entero para todos los totales
            return int(round(valor))
        
        print("✅ [DEBUG] Totales generales completados")
        return {
            'total_kilos': formatear_valor(total_kilos),
            'total_valor_cuota_fomento': formatear_valor(total_cuota_fomento),
            'precio_promedio_total': formatear_valor(precio_promedio_total)
        }

class GenerarDocumentoPrecioNacionalCacaoView(APIView):
    """Vista para generar el documento PDF del Reporte 7: Precio Nacional del Cacao"""
    permission_classes = [IsAuthenticated, PermisoConsultarReportePrecioNacional]
    
    def post(self, request):
        """Generar documento PDF del reporte de precio nacional del cacao"""
        try:
            # Obtener parámetros del request
            fecha_inicio = request.data.get('fecha_inicio')
            fecha_final = request.data.get('fecha_final')
            municipio_id = request.data.get('municipio')
            departamento_id = request.data.get('departamento')
            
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
            print(f"🔍 [DEBUG] Iniciando consulta de facturas con filtros: {filtros}")
            facturas = FacturaUnica.objects.filter(**filtros)
            print(f"📊 [DEBUG] Se encontraron {facturas.count()} facturas")
            
            if not facturas.exists():
                return Response({
                    "success": False,
                    'detail': 'No se encontraron facturas para los parámetros dados.'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Obtener los datos del reporte reutilizando la lógica existente
            precio_nacional_view = PrecioNacionalCacaoView()
            datos_recaudadores = precio_nacional_view.calcular_datos_por_recaudador(facturas)
            totales = precio_nacional_view.calcular_totales_generales_optimizado(facturas)
            
            # Calcular total de intereses sumando los intereses de todos los recaudadores
            total_intereses = sum(recaudador['total_valor_intereses'] for recaudador in datos_recaudadores)
            
            # Verificar que existe la plantilla "REPORTE 7"
            plantilla = PlantillasDoc.objects.filter(nombre="REPORTE 7").first()
            if not plantilla:
                return Response({
                    "success": False,
                    "detail": "No se encontró la plantilla 'REPORTE 7'."
                }, status=status.HTTP_404_NOT_FOUND)
            
            print(f"📄 [DEBUG] Plantilla encontrada - ID: {plantilla.id_plantilla_doc}, Nombre: {plantilla.nombre}")
            
            # Preparar los datos para la plantilla
            items = []
            for recaudador in datos_recaudadores:
                items.append({
                    'ndocumento': recaudador['nit_cc_recaudador'],
                    'nombrerecaudador': recaudador['nombre_recaudador'],
                    'tiporecaudador': recaudador['tipo_recaudador'],
                    'tkilos': recaudador['total_kilos'],
                    'ppromedio': recaudador['precio_promedio'],
                    'tcuota': recaudador['total_valor_cuota_fomento'],
                    'tinteres': recaudador['total_valor_intereses']
                })
            
            # Preparar variables para la plantilla
            fecha_actual = timezone.now()
            variables = {
                'items': items,
                # Variables principales con prefijo 'i.' como espera la plantilla
                'i': {
                    'fechainicio': fecha_inicio.strftime('%d/%m/%Y'),
                    'fechafinal': fecha_final.strftime('%d/%m/%Y'),
                    'dpto': departamento.nombre if departamento_id else 'TODOS',
                    'municipio': municipio.nombre if municipio_id else 'TODOS',
                    'totalkilos': totales['total_kilos'],
                    'tpromedio': totales['precio_promedio_total'],
                    'totalcuotas': totales['total_valor_cuota_fomento'],
                    'totalinteres': total_intereses  # Ahora incluye el total de intereses
                },
                # Variables adicionales que pueden ser útiles
                'fecha_generacion': fecha_actual.strftime('%d/%m/%Y'),
                'total_recaudadores': len(datos_recaudadores),
                'usuario_genera': f"{request.user.primer_nombre} {request.user.primer_apellido}" if hasattr(request.user, 'primer_nombre') else str(request.user)
            }
            
            print(f"📋 [DEBUG] Variables preparadas para la plantilla:")
            print(f"  - Total items: {len(items)}")
            print(f"  - Fecha inicio: {variables['i']['fechainicio']}")
            print(f"  - Fecha final: {variables['i']['fechafinal']}")
            print(f"  - Total recaudadores: {variables['total_recaudadores']}")
            
            # Generar el documento PDF
            try:
                print(f"🔄 [DEBUG] Intentando generar documento con plantilla ID {plantilla.id_plantilla_doc}")
                id_documento_generado = obtener_url_documento(request, plantilla.id_plantilla_doc, variables, True)
                print(f"📄 [DEBUG] Resultado de obtener_url_documento: {id_documento_generado}")
                
                if id_documento_generado and id_documento_generado != "No se generó el documento":
                    # Obtener el documento generado
                    documento = DocumentosGenerados.objects.filter(id_documento_generado=id_documento_generado).first()
                    if documento:
                        # Obtener URL del documento
                        url_documento = Util.obtener_archivos(documento.documento_generado.name)
                        if url_documento:
                            return Response({
                                "success": True,
                                "detail": "Documento generado exitosamente.",
                                "data": {
                                    "id_documento": id_documento_generado,
                                    "url_documento": url_documento,
                                    "fecha_generacion": documento.fecha_consecutivo,
                                    "total_recaudadores": len(datos_recaudadores),
                                    "periodo": f"{fecha_inicio.strftime('%d/%m/%Y')} - {fecha_final.strftime('%d/%m/%Y')}"
                                }
                            }, status=status.HTTP_201_CREATED)
                        else:
                            return Response({
                                "success": False,
                                "detail": "No se pudo obtener la URL del documento generado."
                            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    else:
                        return Response({
                            "success": False,
                            "detail": "No se encontró el documento generado en la base de datos."
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                else:
                    return Response({
                        "success": False,
                        "detail": "No se pudo generar el documento PDF."
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
            except Exception as e:
                print(f"❌ [ERROR] Error generando documento PDF: {str(e)}")
                return Response({
                    "success": False,
                    "detail": f"Error al generar el documento: {str(e)}"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            print(f"❌ [ERROR] Error general en generación de documento: {str(e)}")
            return Response({
                "success": False,
                "detail": f"Error interno del servidor: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)