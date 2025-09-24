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
        filtros = {}

        # Parámetros de ubicación
        id_departamento_cacao = request.query_params.get('id_departamento_cacao')
        id_municipio_cacao = request.query_params.get('id_municipio_cacao')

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
        facturas = FacturaUnica.objects.filter(estado_factura = 'PA')
        facturas = facturas.filter(**filtros)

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

        if not facturas.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        detalle_facturas = DetallesFacturaUnica.objects.filter(id_factura_unica__in=facturas)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(detalle_facturas, request)
        serializer = ReporteConsolidadoSerializer(page, many=True)

        # Calcular totales tanto de facturas como de detalles
        totales_facturas = facturas.aggregate(
            total_cuota_fomento=Sum('cuota_fomento'),
            total_kilos_facturas=Sum('total_kilos'),
            total_valor_bruto=Sum('valor_bruto'),
            total_valor_neto=Sum('valor_neto')
        )
        
        # Calcular total de kilos ajustado por tipo de cacao (desde detalles)
        total_kilos_ajustado = 0
        porcentaje_cacao = PorcentajesCobro.objects.filter(cod_tipo_cobro='PC').first()
        
        for detalle in detalle_facturas:
            if porcentaje_cacao and detalle.id_tipo_cacao.nombre == 'Cacao en baba':
                total_kilos_ajustado += detalle.nro_kilos * porcentaje_cacao.valor
            else:
                total_kilos_ajustado += detalle.nro_kilos

        return paginator.get_paginated_response({
            'facturas': serializer.data,
            'totales': {
                'valor_cuota_fomento_total': totales_facturas['total_cuota_fomento'] or 0,
                'total_kilos_facturas': totales_facturas['total_kilos_facturas'] or 0,
                'total_kilos_ajustado': total_kilos_ajustado,
                'total_valor_bruto': totales_facturas['total_valor_bruto'] or 0,
                'total_valor_neto': totales_facturas['total_valor_neto'] or 0
            }
        })
    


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
        plantilla = PlantillasDoc.objects.filter(nombre="Consolidado pago de cuota de fomento").first()
        if not plantilla:
            return Response({
                "success": False,
                "detail": "No se encontró la plantilla para generar el reporte."
            }, status=status.HTTP_404_NOT_FOUND)

        url_documento = obtener_url_documento(request, plantilla.id_plantilla_doc, variables, True)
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
    

