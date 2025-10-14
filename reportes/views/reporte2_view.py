from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica, PorcentajesCobro
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.views.cartera_view import obtener_url_documento
from reportes.serializers.reportes_serializers import ReporteConsolidadoSerializer
from seguridad.utils import Util
from django.utils.dateparse import parse_date
from django.db.models import Sum, Q, Value
from django.db.models.functions import Concat
from reportes.utils import CustomPagination, formato_miles, formato_precio


#Reporte 2: REPORTE CONSOLIDADO PAGO CUOTA DE FOMENTO
class ReporteConsolidadoPagoCuotaFomentoView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get(self, request):
        import time
        start_time = time.time()
        print("=== INICIO REPORTE CONSOLIDADO PAGO CUOTA FOMENTO ===")
        filtros = {}

        # Parámetros de ubicación
        id_departamento_cacao = request.query_params.get('id_departamento_cacao')
        id_municipio_cacao = request.query_params.get('id_municipio_cacao')
        sin_paginacion_raw = request.query_params.get('sin_paginacion', 'false')
        sin_paginacion = sin_paginacion_raw.lower() in ['true', '1', 'si', 'yes']
        
        print(f"Parámetros recibidos:")
        print(f"  - sin_paginacion_raw: '{sin_paginacion_raw}'")
        print(f"  - sin_paginacion: {sin_paginacion}")
        print(f"  - id_departamento_cacao: {id_departamento_cacao}")
        print(f"  - id_municipio_cacao: {id_municipio_cacao}")
        print(f"  - Todos los query_params: {dict(request.query_params)}")

        if id_departamento_cacao:
            filtros['id_departamento_cacao'] = id_departamento_cacao
        if id_municipio_cacao:
            filtros['id_municipio_cacao'] = id_municipio_cacao

        # Fechas (respecto a LiquidacionesFacturaUnica.fecha_pago)
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')

        # Validar que ambos parámetros de fecha sean obligatorios
        if not fecha_inicio or not fecha_final:
            return Response({
                "success": False,
                "detail": "Los parámetros 'fecha_inicio' y 'fecha_final' son obligatorios."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_inicio = parse_date(fecha_inicio)
            fecha_final = parse_date(fecha_final)
            if not fecha_inicio or not fecha_final:
                raise ValueError
            if fecha_inicio > fecha_final:
                return Response({
                    "success": False,
                    "detail": "La fecha de inicio no puede ser mayor que la fecha final."
                }, status=status.HTTP_400_BAD_REQUEST)
            filtros['id_liq_factura_unica__fecha_pago__date__gte'] = fecha_inicio
            filtros['id_liq_factura_unica__fecha_pago__date__lte'] = fecha_final
            print(f"Fechas procesadas:")
            print(f"  - fecha_inicio: {fecha_inicio}")
            print(f"  - fecha_final: {fecha_final}")
        except:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio' o 'fecha_final'."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Parámetros de proveedor
        numero_documento_proveedor = request.query_params.get('numero_documento_proveedor')
        nombres_proveedor = request.query_params.get('nombres_proveedor')

        if numero_documento_proveedor:
            filtros['id_persona_proveedor__numero_documento'] = numero_documento_proveedor

        # Parámetro unificado de recaudador
        recaudador = request.query_params.get('recaudador')
        numero_documento_recaudador = request.query_params.get('numero_documento_recaudador')

        if numero_documento_recaudador:
            filtros['id_persona_recaudador__numero_documento'] = numero_documento_recaudador

        # Consulta base
        facturas_time = time.time()
        facturas = FacturaUnica.objects.filter(estado_factura = 'PA')
        facturas = facturas.filter(**filtros)
        print(f"Filtros aplicados: {filtros}")
        print(f"Total facturas base encontradas: {facturas.count()}")
        print(f"⏱️ Tiempo consulta facturas base: {time.time() - facturas_time:.2f}s")

        # Filtro avanzado recaudador 
        if recaudador:
            facturas = facturas.annotate(
                nombre_completo=Concat(
                    'id_persona_recaudador__primer_nombre', Value(' '),
                    'id_persona_recaudador__segundo_nombre', Value(' '),
                    'id_persona_recaudador__primer_apellido', Value(' '),
                    'id_persona_recaudador__segundo_apellido'
                ),
                nombres=Concat(
                    'id_persona_recaudador__primer_nombre', Value(' '),
                    'id_persona_recaudador__segundo_nombre'
                ),
                primer_nombre_apellido=Concat(
                    'id_persona_recaudador__primer_nombre', Value(' '),
                    'id_persona_recaudador__primer_apellido'
                ),
                primer_nombre_segundo_apellido=Concat(
                    'id_persona_recaudador__primer_nombre', Value(' '),
                    'id_persona_recaudador__segundo_apellido'
                ),
                segundo_nombre_apellido=Concat(
                    'id_persona_recaudador__segundo_nombre', Value(' '),
                    'id_persona_recaudador__primer_apellido'
                ),
                segundo_nombre_segundo_apellido=Concat(
                    'id_persona_recaudador__segundo_nombre', Value(' '),
                    'id_persona_recaudador__segundo_apellido'
                ),
            ).filter(
                Q(nombre_completo__icontains=recaudador) |
                Q(nombres__icontains=recaudador) |
                Q(primer_nombre_apellido__icontains=recaudador) |
                Q(primer_nombre_segundo_apellido__icontains=recaudador) |
                Q(segundo_nombre_apellido__icontains=recaudador) |
                Q(segundo_nombre_segundo_apellido__icontains=recaudador) |
                Q(id_persona_recaudador__primer_nombre__icontains=recaudador) |
                Q(id_persona_recaudador__segundo_nombre__icontains=recaudador) |
                Q(id_persona_recaudador__primer_apellido__icontains=recaudador) |
                Q(id_persona_recaudador__segundo_apellido__icontains=recaudador) |
                Q(id_persona_recaudador__razon_social__icontains=recaudador)
            )

        # Filtro avanzado proveedor (combinaciones)
        if nombres_proveedor:
            facturas = facturas.annotate(
                proveedor_nombre_completo=Concat(
                    'id_persona_proveedor__primer_nombre', Value(' '),
                    'id_persona_proveedor__segundo_nombre', Value(' '),
                    'id_persona_proveedor__primer_apellido', Value(' '),
                    'id_persona_proveedor__segundo_apellido'
                ),
                proveedor_nombres=Concat(
                    'id_persona_proveedor__primer_nombre', Value(' '),
                    'id_persona_proveedor__segundo_nombre'
                ),
                proveedor_primer_nombre_apellido=Concat(
                    'id_persona_proveedor__primer_nombre', Value(' '),
                    'id_persona_proveedor__primer_apellido'
                ),
                proveedor_primer_nombre_segundo_apellido=Concat(
                    'id_persona_proveedor__primer_nombre', Value(' '),
                    'id_persona_proveedor__segundo_apellido'
                ),
                proveedor_segundo_nombre_apellido=Concat(
                    'id_persona_proveedor__segundo_nombre', Value(' '),
                    'id_persona_proveedor__primer_apellido'
                ),
                proveedor_segundo_nombre_segundo_apellido=Concat(
                    'id_persona_proveedor__segundo_nombre', Value(' '),
                    'id_persona_proveedor__segundo_apellido'
                ),
            ).filter(
                Q(proveedor_nombre_completo__icontains=nombres_proveedor) |
                Q(proveedor_nombres__icontains=nombres_proveedor) |
                Q(proveedor_primer_nombre_apellido__icontains=nombres_proveedor) |
                Q(proveedor_primer_nombre_segundo_apellido__icontains=nombres_proveedor) |
                Q(proveedor_segundo_nombre_apellido__icontains=nombres_proveedor) |
                Q(proveedor_segundo_nombre_segundo_apellido__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__primer_nombre__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__segundo_nombre__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__primer_apellido__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__segundo_apellido__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__razon_social__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__nombre_comercial__icontains=nombres_proveedor)
            )

        # Consulta final
        facturas = facturas.order_by('-nro_factura_unica')
        print(f"Total facturas después de filtros avanzados: {facturas.count()}")

        if not facturas.exists():
            print("ERROR: No se encontraron facturas")
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # Optimizar consulta de detalles con select_related y ordenación
        detalles_time = time.time()
        detalle_facturas = DetallesFacturaUnica.objects.filter(
            id_factura_unica__in=facturas
        ).select_related(
            'id_factura_unica__id_persona_recaudador',
            'id_factura_unica__id_persona_proveedor', 
            'id_factura_unica__id_municipio_cacao',
            'id_factura_unica__id_departamento_cacao',
            'id_factura_unica__id_liq_factura_unica',
            'id_tipo_cacao'
        ).order_by('-id_factura_unica__nro_factura_unica', 'id_detalle_factura_unica')
        print(f"Total detalles de facturas encontrados: {detalle_facturas.count()}")
        print(f"⏱️ Tiempo consulta detalles: {time.time() - detalles_time:.2f}s")

        # Calcular totales tanto de facturas como de detalles
        totales_facturas = facturas.aggregate(
            total_cuota_fomento=Sum('cuota_fomento'),
            total_kilos_facturas=Sum('total_kilos'),
            total_valor_bruto=Sum('valor_bruto'),
            total_valor_neto=Sum('valor_neto')
        )
        print(f"Totales calculados: {totales_facturas}")
        
        # Optimizar cálculo de kilos ajustado usando agregación en BD
        from django.db.models import Case, When, F, DecimalField
        
        porcentaje_cacao = PorcentajesCobro.objects.filter(cod_tipo_cobro='PC').first()
        porcentaje_valor = porcentaje_cacao.valor if porcentaje_cacao else 1
        print(f"Porcentaje cacao encontrado: {porcentaje_valor}")
        
        # Calcular kilos ajustados directamente en la BD (más eficiente)
        total_kilos_ajustado = detalle_facturas.aggregate(
            total_kilos_ajustado=Sum(
                Case(
                    When(id_tipo_cacao__nombre='Cacao en baba', 
                         then=F('nro_kilos') * porcentaje_valor),
                    default=F('nro_kilos'),
                    output_field=DecimalField(max_digits=12, decimal_places=2)
                )
            )
        )['total_kilos_ajustado'] or 0
        
        print(f"Total kilos ajustado calculado (optimizado): {total_kilos_ajustado}")

        # Lógica condicional para paginación
        if sin_paginacion:
            print("=== PROCESANDO SIN PAGINACIÓN ===")
            
            # Sin paginación: convertir a lista para evitar múltiples consultas
            lista_time = time.time()
            detalle_facturas_list = list(detalle_facturas)
            total_registros = len(detalle_facturas_list)
            print(f"Detalles convertidos a lista. Total registros: {total_registros}")
            print(f"⏱️ Tiempo conversión a lista: {time.time() - lista_time:.2f}s")
            
            # Serialización optimizada manual para sin paginación
            serializer_time = time.time()
            
            # Crear datos manualmente sin usar DRF serializer (más rápido)
            serialized_data = []
            porcentaje_cacao = PorcentajesCobro.objects.filter(cod_tipo_cobro='PC').first()
            porcentaje_valor = porcentaje_cacao.valor if porcentaje_cacao else 1
            
            for detalle in detalle_facturas_list:
                # Calcular total_kilos
                if detalle.id_tipo_cacao.nombre == 'Cacao en baba':
                    total_kilos = detalle.nro_kilos * porcentaje_valor
                else:
                    total_kilos = detalle.nro_kilos
                
                # Nombre recaudador
                recaudador = detalle.id_factura_unica.id_persona_recaudador
                if recaudador.tipo_persona == 'N':
                    nombre_recaudador = f"{recaudador.primer_nombre} {recaudador.primer_apellido}"
                else:
                    nombre_recaudador = recaudador.razon_social or recaudador.nombre_comercial
                
                # Nombre proveedor
                proveedor = detalle.id_factura_unica.id_persona_proveedor
                if proveedor.tipo_persona == 'N':
                    nombre_proveedor = f"{proveedor.primer_nombre} {proveedor.primer_apellido}"
                else:
                    nombre_proveedor = proveedor.razon_social or proveedor.nombre_comercial
                
                item = {
                    'id_persona_recaudador': str(recaudador.id_persona),
                    'nombre_recaudador': nombre_recaudador,
                    'tipo_documento_recaudador': recaudador.tipo_documento.nombre if recaudador.tipo_documento else None,
                    'nro_documento_recaudador': recaudador.numero_documento,
                    'id_tipo_cacao': detalle.id_tipo_cacao.id_tipo_cacao,
                    'nombre_tipo_cacao': detalle.id_tipo_cacao.nombre,
                    'nro_factura_unica': detalle.id_factura_unica.nro_factura_unica,
                    'fecha_compra': str(detalle.id_factura_unica.fecha_compra) if detalle.id_factura_unica.fecha_compra else None,
                    'fecha_creacion': str(detalle.id_factura_unica.fecha_creacion) if detalle.id_factura_unica.fecha_creacion else None,
                    'tipo_documento_proveedor': proveedor.tipo_documento.nombre if proveedor.tipo_documento else None,
                    'nro_documento_proveedor': proveedor.numero_documento,
                    'nombre_proveedor': nombre_proveedor,
                    'id_municipio_cacao': detalle.id_factura_unica.id_municipio_cacao.cod_municipio if detalle.id_factura_unica.id_municipio_cacao else None,
                    'municipio_cacao_nombre': detalle.id_factura_unica.id_municipio_cacao.nombre if detalle.id_factura_unica.id_municipio_cacao else None,
                    'id_departamento_cacao': detalle.id_factura_unica.id_departamento_cacao.cod_departamento if detalle.id_factura_unica.id_departamento_cacao else None,
                    'departamento_cacao_nombre': detalle.id_factura_unica.id_departamento_cacao.nombre if detalle.id_factura_unica.id_departamento_cacao else None,
                    'total_kilos': float(total_kilos),
                    'nro_kilos': float(detalle.nro_kilos),
                    'valor_bruto': float(detalle.id_factura_unica.valor_bruto) if detalle.id_factura_unica.valor_bruto else 0,
                    'cuota_fomento': float(detalle.id_factura_unica.cuota_fomento) if detalle.id_factura_unica.cuota_fomento else 0,
                    'valor_neto': float(detalle.id_factura_unica.valor_neto) if detalle.id_factura_unica.valor_neto else 0,
                    'valor_kilo': float(detalle.valor_kilo) if detalle.valor_kilo else 0,
                    'nro_documento_soporte': detalle.id_factura_unica.nro_documento_soporte,
                    'doc_pago_url': None,  # Temporalmente null por performance
                    'fecha_pago': str(detalle.id_factura_unica.id_liq_factura_unica.fecha_pago) if detalle.id_factura_unica.id_liq_factura_unica and detalle.id_factura_unica.id_liq_factura_unica.fecha_pago else None,
                    'nro_doc_pago': detalle.id_factura_unica.id_liq_factura_unica.nro_doc_pago if detalle.id_factura_unica.id_liq_factura_unica else None,
                }
                serialized_data.append(item)
            
            print(f"Serialización manual completada. Total items: {len(serialized_data)}")
            print(f"⏱️ Tiempo serialización manual: {time.time() - serializer_time:.2f}s")
            
            response_data = {
                'success': True,
                'data': {
                    'facturas': serialized_data,
                    'totales': {
                        'valor_cuota_fomento_total': totales_facturas['total_cuota_fomento'] or 0,
                        'total_kilos_facturas': totales_facturas['total_kilos_facturas'] or 0,
                        'total_kilos_ajustado': total_kilos_ajustado,
                        'total_valor_bruto': totales_facturas['total_valor_bruto'] or 0,
                        'total_valor_neto': totales_facturas['total_valor_neto'] or 0
                    },
                    'total_registros': total_registros
                },
                'message': 'Reporte consolidado consultado exitosamente (sin paginación).'
            }
            print("=== RESPUESTA SIN PAGINACIÓN LISTA ===")
            print(f"⏱️ TIEMPO TOTAL: {time.time() - start_time:.2f}s")
            return Response(response_data, status=status.HTTP_200_OK)
        else:
            print("=== PROCESANDO CON PAGINACIÓN ===")
            # Con paginación: usar el paginador
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(detalle_facturas, request)
            serializer = ReporteConsolidadoSerializer(page, many=True)
            print(f"Paginación aplicada. Items en página: {len(page) if page else 0}")

            response = paginator.get_paginated_response({
                'facturas': serializer.data,
                'totales': {
                    'valor_cuota_fomento_total': totales_facturas['total_cuota_fomento'] or 0,
                    'total_kilos_facturas': totales_facturas['total_kilos_facturas'] or 0,
                    'total_kilos_ajustado': total_kilos_ajustado,
                    'total_valor_bruto': totales_facturas['total_valor_bruto'] or 0,
                    'total_valor_neto': totales_facturas['total_valor_neto'] or 0
                }
            })
            print("=== RESPUESTA CON PAGINACIÓN LISTA ===")
            return response
    


class DescargarReporteConsolidadoPagoCuotaFomentoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        filtros = {}

        # Filtros de ubicación
        id_departamento_cacao = request.query_params.get('id_departamento_cacao')
        id_municipio_cacao = request.query_params.get('id_municipio_cacao')
        if id_departamento_cacao:
            filtros['id_departamento_cacao'] = id_departamento_cacao
        if id_municipio_cacao:
            filtros['id_municipio_cacao'] = id_municipio_cacao

        # Fechas
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')

        # Validar que ambos parámetros de fecha sean obligatorios
        if not fecha_inicio or not fecha_final:
            return Response({
                "success": False,
                "detail": "Los parámetros 'fecha_inicio' y 'fecha_final' son obligatorios."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if fecha_inicio:
            try:
                fecha_inicio = parse_date(fecha_inicio)
                if not fecha_inicio:
                    raise ValueError
                filtros['id_liq_factura_unica__fecha_pago__date__gte'] = fecha_inicio
            except:
                return Response({"success": False, "detail": "Formato inválido para 'fecha_inicio'."},
                                status=status.HTTP_400_BAD_REQUEST)
        if fecha_final:
            try:
                fecha_final = parse_date(fecha_final)
                if not fecha_final:
                    raise ValueError
                filtros['id_liq_factura_unica__fecha_pago__date__lte'] = fecha_final
            except:
                return Response({"success": False, "detail": "Formato inválido para 'fecha_final'."},
                                status=status.HTTP_400_BAD_REQUEST)

        if fecha_inicio and fecha_final and fecha_inicio > fecha_final:
            return Response({"success": False, "detail": "La fecha de inicio no puede ser mayor que la fecha final."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Proveedor
        numero_documento_proveedor = request.query_params.get('numero_documento_proveedor')
        nombres_proveedor = request.query_params.get('nombres_proveedor')
        if numero_documento_proveedor:
            filtros['id_persona_proveedor__numero_documento'] = numero_documento_proveedor

        # Recaudador
        recaudador = request.query_params.get('recaudador')
        numero_documento_recaudador = request.query_params.get('numero_documento_recaudador')
        if numero_documento_recaudador:
            filtros['id_persona_recaudador__numero_documento'] = numero_documento_recaudador

        # Consulta base
        facturas = FacturaUnica.objects.filter(estado_factura = 'PA')
        facturas = facturas.filter(**filtros)


        # Filtro avanzado de recaudador
        if recaudador:
            facturas = facturas.annotate(
                nombre_completo=Concat('id_persona_recaudador__primer_nombre', Value(' '),
                                       'id_persona_recaudador__segundo_nombre', Value(' '),
                                       'id_persona_recaudador__primer_apellido', Value(' '),
                                       'id_persona_recaudador__segundo_apellido'),
            ).filter(
                Q(nombre_completo__icontains=recaudador) |
                Q(id_persona_recaudador__razon_social__icontains=recaudador)
            )

        # Filtro avanzado de proveedor
        if nombres_proveedor:
            facturas = facturas.annotate(
                proveedor_nombre_completo=Concat('id_persona_proveedor__primer_nombre', Value(' '),
                                                 'id_persona_proveedor__segundo_nombre', Value(' '),
                                                 'id_persona_proveedor__primer_apellido', Value(' '),
                                                 'id_persona_proveedor__segundo_apellido'),
            ).filter(
                Q(proveedor_nombre_completo__icontains=nombres_proveedor) |
                Q(id_persona_proveedor__razon_social__icontains=nombres_proveedor)
            )

        if not facturas.exists():
            return Response({"success": False, "detail": "No se encontraron datos con los filtros aplicados."},
                            status=status.HTTP_404_NOT_FOUND)

        detalle_facturas = DetallesFacturaUnica.objects.filter(id_factura_unica__in=facturas)

        # Preparar items para la plantilla
        items = []
        total_kilos = 0
        total_bruto = 0
        total_cuota = 0
        total_neto = 0
        total_cuota = 0

        for f in facturas:
            if not f.id_liq_factura_unica or not f.id_liq_factura_unica.fecha_pago:
                continue
            total_kilos += f.total_kilos or 0
            total_bruto += f.valor_bruto or 0
            total_cuota += f.cuota_fomento or 0
            total_neto += f.valor_neto or 0

        for df in detalle_facturas:
            if not df.id_factura_unica.id_liq_factura_unica or not df.id_factura_unica.id_liq_factura_unica.fecha_pago:
                continue

            kilos = df.id_factura_unica.total_kilos or 0
            bruto = df.id_factura_unica.valor_bruto or 0
            cuota = df.id_factura_unica.cuota_fomento or 0
            neto = df.id_factura_unica.valor_neto or 0
            precio_kilo = df.valor_kilo if df else 0

            if df.id_factura_unica.id_persona_recaudador:
                if df.id_factura_unica.id_persona_recaudador.tipo_persona == 'N':
                    nombrerecaudador = f"{df.id_factura_unica.id_persona_recaudador.primer_nombre or ''} {df.id_factura_unica.id_persona_recaudador.primer_apellido or ''}".strip()
                else:
                    nombrerecaudador = df.id_factura_unica.id_persona_recaudador.razon_social or ''
            else:
                nombrerecaudador = ''

            proveedor = df.id_factura_unica.id_persona_proveedor
            if proveedor:
                if proveedor.tipo_persona == 'N':
                    nombreproveedor = f"{proveedor.primer_nombre or ''} {proveedor.primer_apellido or ''}".strip()
                else:
                    nombreproveedor = proveedor.razon_social or proveedor.nombre_comercial or ''
            else:
                nombreproveedor = ''
            
            total_kilos_apr = 0

            porcentaje_cacao = PorcentajesCobro.objects.filter(cod_tipo_cobro='PC').first()
            if porcentaje_cacao and df.id_tipo_cacao.nombre == 'Cacao en baba':
                total_kilos_apr = df.nro_kilos * porcentaje_cacao.valor
            else:
                total_kilos_apr = df.nro_kilos

            items.append({
                "ndocumento": df.id_factura_unica.id_persona_recaudador.numero_documento if df.id_factura_unica.id_persona_recaudador else '',
                "nombrerecaudador": nombrerecaudador,
                "tcacao": df.id_tipo_cacao.nombre if df.id_tipo_cacao else '',
                "fcompra": df.id_factura_unica.fecha_compra.strftime('%d/%m/%Y') if df.id_factura_unica.fecha_compra else '',
                "nfactura": df.id_factura_unica.nro_factura_unica or '',
                "nitproveedor": df.id_factura_unica.id_persona_proveedor.numero_documento if df.id_factura_unica.id_persona_proveedor else '',
                "nombreproveedor": nombreproveedor,
                "municipio": df.id_factura_unica.id_municipio_cacao.nombre if df.id_factura_unica.id_municipio_cacao else '',
                "departamento": df.id_factura_unica.id_departamento_cacao.nombre if df.id_factura_unica.id_departamento_cacao else '',
                "kilos": formato_miles(total_kilos_apr),
                "precio": formato_precio(precio_kilo),
                "vbruto": formato_precio(bruto),
                "cuota": formato_precio(cuota),
                "vneto": formato_precio(neto),
                "docpago": df.id_factura_unica.id_liq_factura_unica.nro_doc_pago if df.id_factura_unica.id_liq_factura_unica else '',
                "fpago": df.id_factura_unica.id_liq_factura_unica.fecha_pago.strftime('%d/%m/%Y') if df.id_factura_unica.id_liq_factura_unica and df.id_factura_unica.id_liq_factura_unica.fecha_pago else '',
            })

        variables = {
            "items": items,
            "fechainicio": fecha_inicio.strftime('%d/%m/%Y') if fecha_inicio else '',
            "fechafinal": fecha_final.strftime('%d/%m/%Y') if fecha_final else '',
            "totalkilos": formato_miles(total_kilos),
            "tvbruto": formato_precio(total_bruto),
            "tvcuotas": formato_precio(total_cuota),
            "tvneto": formato_precio(total_neto)
           
            
        }
        plantilla = PlantillasDoc.objects.filter(nombre="Reporte Cuota Fomento Por Recaudador").first()
        if not plantilla:
            return Response({
                "success": False,
                "detail": "No se encontró la plantilla para generar el reporte."
            }, status=status.HTTP_404_NOT_FOUND)

        url_documento = obtener_url_documento(request, plantilla.id_plantilla_doc, variables, False)
        documento_generado = DocumentosGenerados.objects.filter(id_documento_generado=url_documento).first()

        if not documento_generado or not documento_generado.documento_generado:
            return Response({
                "success": False,
                "detail": "No se encontró el documento generado."
            }, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "success": True,
            "detail": "Reporte generado correctamente.",
            "data": {
                "id_documento_generado": documento_generado.id_documento_generado,
                "documento_generado": documento_generado.documento_generado.name,
                "archivo": Util.obtener_archivos(documento_generado.documento_generado.name)
            }
        }, status=status.HTTP_200_OK)
    

