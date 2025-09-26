from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from permissions.permissions_reportes import PermisoConsultarReporteLibroCompra
from recaudos.views.cartera_view import obtener_url_documento
from reportes.serializers.reportes_serializers import FacturaUnicaRecaudadorSerializer, LibroCompraConsolidadoSerializer
from reportes.utils import CustomPagination, formato_miles, formato_precio
from seguridad.utils import Util
from django.utils.dateparse import parse_date
from seguridad.models.transversal_models import Personas
from django.db.models import Sum


#Reporte 1.1: Libro de compra
class FacturasPorRecaudadorView(APIView):
    permission_classes = [IsAuthenticated, PermisoConsultarReporteLibroCompra]
    pagination_class = CustomPagination

    def get(self, request):
        id_recaudador = request.query_params.get('id_recaudador')
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')
        sin_paginacion = request.query_params.get('sin_paginacion', 'false').lower() in ['true', '1', 'si', 'yes']

        if not id_recaudador:
            return Response({
                "success": False,
                'detail': 'Parámetro requerido: id_recaudador'}, 
                status=status.HTTP_400_BAD_REQUEST)
        
        if not fecha_inicio or not fecha_final:
            return Response({
                "success": False,
                "detail": "Los parámetros 'fecha_inicio' y 'fecha_final' son obligatorios."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            recaudador = Personas.objects.get(id_persona=id_recaudador)
        except Personas.DoesNotExist:
            return Response({
                "success": False,
                'detail': 'El recaudador no existe.'}, 
                status=status.HTTP_404_NOT_FOUND)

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

        if fecha_inicio and fecha_final and fecha_inicio > fecha_final:
            return Response({
                "success": False,
                'detail': 'La fecha de inicio no puede ser mayor que la fecha final.'
            }, status=status.HTTP_400_BAD_REQUEST)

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

        # Calcular totales usando agregación optimizada
        totales = facturas.aggregate(
            total_cuota_fomento=Sum('cuota_fomento'),
            total_kilos=Sum('total_kilos')
        )
        
        valor_cuota_fomento_total = totales['total_cuota_fomento'] or 0
        total_kilos = totales['total_kilos'] or 0

        # Lógica condicional para paginación
        if sin_paginacion:
            # Sin paginación: retornar todos los datos
            serializer = FacturaUnicaRecaudadorSerializer(facturas, many=True)
            return Response({
                'success': True,
                'data': {
                    'facturas': serializer.data,
                    'Valor_cuota_fomento_total': valor_cuota_fomento_total,
                    'total_kilos': total_kilos,
                    'total_registros': facturas.count()
                },
                'message': 'Facturas consultadas exitosamente (sin paginación).'
            }, status=status.HTTP_200_OK)
        else:
            # Con paginación: usar el paginador
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(facturas, request)
            serializer = FacturaUnicaRecaudadorSerializer(page, many=True)

            return paginator.get_paginated_response({
                'facturas': serializer.data,
                'Valor_cuota_fomento_total': valor_cuota_fomento_total,
                'total_kilos': total_kilos
            })


class DescargarLibroCompraRecaudadorView(APIView):
    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')
        id_recaudador = request.query_params.get('id_recaudador')

        if not fecha_inicio or not fecha_final or not id_recaudador:
            return Response({
                "success": False,
                "detail": "Debe enviar los parámetros 'fecha_inicio', 'fecha_final' y 'id_recaudador'."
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
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio' o 'fecha_final'."
            }, status=status.HTTP_400_BAD_REQUEST)

        recaudador = Personas.objects.filter(id_persona=id_recaudador).first()
        if not recaudador:
            return Response({
                "success": False,
                "detail": "No se encontró el recaudador."
            }, status=status.HTTP_404_NOT_FOUND)

        facturas = FacturaUnica.objects.filter(
            id_persona_recaudador=recaudador,
            fecha_compra__date__gte=fecha_inicio,
            fecha_compra__date__lte=fecha_final
        ).select_related(
            'id_persona_proveedor',
            'id_municipio_cacao',
            'id_departamento_cacao'
        ).order_by('fecha_compra')

        if not facturas.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron facturas para los parámetros dados."
            }, status=status.HTTP_404_NOT_FOUND)

        items = []
        total_kilos = 0
        total_bruto = 0
        total_cuota = 0
        total_neto = 0

        for f in facturas:
            kilos = f.total_kilos or 0
            bruto = f.valor_bruto or 0
            cuota = f.cuota_fomento or 0
            neto = f.valor_neto or 0
            detalle = DetallesFacturaUnica.objects.filter(id_factura_unica=f).first()
            tipo_cacao = detalle.id_tipo_cacao.nombre if detalle and detalle.id_tipo_cacao else ""
            precio_kilo = detalle.valor_kilo if detalle else 0

            # Nombre completo o razón social del proveedor
            proveedor = f.id_persona_proveedor
            if proveedor:
                if proveedor.tipo_persona == 'N':
                    nombreproveedor = f"{proveedor.primer_nombre or ''} {proveedor.segundo_nombre or ''} {proveedor.primer_apellido or ''} {proveedor.segundo_apellido or ''}".strip()
                    nombreproveedor = ' '.join(nombreproveedor.split())
                else:
                    nombreproveedor = proveedor.razon_social or proveedor.nombre_comercial or ''
            else:
                nombreproveedor = ''

            items.append({
                "tcacao": tipo_cacao,
                "fcompra": f.fecha_compra.strftime('%d/%m/%Y') if f.fecha_compra else '',
                "nfactura": f.nro_factura_unica,
                "nitproveedor": proveedor.numero_documento if proveedor else '',
                "nombreproveedor": nombreproveedor,
                "municipio": f.id_municipio_cacao.nombre if f.id_municipio_cacao else '',
                "departamento": f.id_departamento_cacao.nombre if f.id_departamento_cacao else '',
                "kilos": formato_miles(kilos),
                "precio": formato_precio(precio_kilo),
                "vbruto": formato_precio(bruto),
                "cuota": formato_precio(cuota),
                "vneto": formato_precio(neto),
                "fpago": f.id_liq_factura_unica.fecha_pago.strftime('%d/%m/%Y') if f.id_liq_factura_unica and f.id_liq_factura_unica.fecha_pago else '',
                "docpago": f.id_liq_factura_unica.nro_doc_pago if f.id_liq_factura_unica else ''
            })

            total_kilos += kilos
            total_bruto += bruto
            total_cuota += cuota
            total_neto += neto

        # Nombre completo o razón social del recaudador
        if recaudador.tipo_persona == 'N':
            nombrerecaudador = f"{recaudador.primer_nombre or ''} {recaudador.segundo_nombre or ''} {recaudador.primer_apellido or ''} {recaudador.segundo_apellido or ''}".strip()
            nombrerecaudador = ' '.join(nombrerecaudador.split())
        else:
            nombrerecaudador = recaudador.razon_social or recaudador.nombre_comercial or ''

        # Obtener teléfono según tipo de persona
        if recaudador.tipo_persona == 'N':
            # Para personas naturales, usar teléfono celular personal
            telefono_recaudador = recaudador.telefono_celular or ''
        else:
            # Para personas jurídicas, priorizar teléfonos de empresa
            telefono_recaudador = (recaudador.telefono_empresa or 
                                 recaudador.telefono_celular_empresa or 
                                 recaudador.telefono_empresa_2 or 
                                 recaudador.telefono_celular or '')

        # Obtener ciudad/municipio según tipo de persona
        if recaudador.tipo_persona == 'N':
            # Para personas naturales, usar municipio de residencia
            ciudad_recaudador = recaudador.municipio_residencia.nombre if hasattr(recaudador, 'municipio_residencia') and recaudador.municipio_residencia else ''
        else:
            # Para personas jurídicas, priorizar municipio de notificación o laboral
            if hasattr(recaudador, 'cod_municipio_notificacion_nal') and recaudador.cod_municipio_notificacion_nal:
                ciudad_recaudador = recaudador.cod_municipio_notificacion_nal.nombre
            elif hasattr(recaudador, 'cod_municipio_laboral_nal') and recaudador.cod_municipio_laboral_nal:
                ciudad_recaudador = recaudador.cod_municipio_laboral_nal.nombre
            elif hasattr(recaudador, 'municipio_residencia') and recaudador.municipio_residencia:
                ciudad_recaudador = recaudador.municipio_residencia.nombre
            else:
                ciudad_recaudador = ''

        variables = {
            "i": {
                "nombrerecaudador": nombrerecaudador,
                "tipodoc": recaudador.tipo_documento.nombre if recaudador.tipo_documento else '',
                "numerorecaudador": recaudador.numero_documento,
                "dirrecaudador": recaudador.direccion_notificaciones or '',
                "ciudadecaudador": ciudad_recaudador,
                "telerecaudador": telefono_recaudador,
                "emailrecaudador": recaudador.email or '',
                "fechainicio": fecha_inicio.strftime('%d/%m/%Y') if fecha_inicio else '',
                "fechafinal": fecha_final.strftime('%d/%m/%Y') if fecha_final else '',
                "totalkilos": formato_miles(total_kilos),
                "tvbruto": formato_precio(total_bruto),
                "tvcuotas": formato_precio(total_cuota),
                "tvneto": formato_precio(total_neto),
            },
            "items": items
        }

        plantilla = PlantillasDoc.objects.filter(nombre="Plantilla Libro Compra Cacao Recaudador").first()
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
            "detail": "Documento generado correctamente.",
            "data": {
                "id_documento_generado": documento_generado.id_documento_generado,
                "documento_generado": documento_generado.documento_generado.name,
                "archivo": Util.obtener_archivos(documento_generado.documento_generado.name)
            }
        }, status=status.HTTP_200_OK)

#Reporte 1.2: Libro de compra consolidado
class ReporteLibroCompraConsolidadoView(APIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')
        sin_paginacion = request.query_params.get('sin_paginacion', 'false').lower() in ['true', '1', 'si', 'yes']

        # Validar fechas obligatorias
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
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio' o 'fecha_final'."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Optimización: usar only() para traer solo los campos necesarios
        # y prefetch_related para optimizar consultas relacionadas
        facturas = FacturaUnica.objects.filter(
            fecha_compra__date__gte=fecha_inicio,
            fecha_compra__date__lte=fecha_final
        ).select_related(
            'id_persona_recaudador__tipo_documento',
            'id_persona_proveedor__tipo_documento',
            'id_municipio_cacao',
            'id_departamento_cacao'
        ).only(
            # Campos de FacturaUnica necesarios
            'id_factura_unica',
            'fecha_compra',
            'nro_factura_unica',
            'total_kilos',
            'valor_bruto',
            'cuota_fomento',
            'valor_neto',
            'estado_factura',
            # Campos de recaudador
            'id_persona_recaudador__tipo_documento__nombre',
            'id_persona_recaudador__numero_documento',
            'id_persona_recaudador__tipo_persona',
            'id_persona_recaudador__primer_nombre',
            'id_persona_recaudador__segundo_nombre',
            'id_persona_recaudador__primer_apellido',
            'id_persona_recaudador__segundo_apellido',
            'id_persona_recaudador__razon_social',
            'id_persona_recaudador__nombre_comercial',
            # Campos de proveedor
            'id_persona_proveedor__tipo_documento__nombre',
            'id_persona_proveedor__numero_documento',
            'id_persona_proveedor__tipo_persona',
            'id_persona_proveedor__primer_nombre',
            'id_persona_proveedor__primer_apellido',
            'id_persona_proveedor__razon_social',
            'id_persona_proveedor__nombre_comercial',
            # Campos de ubicación
            'id_municipio_cacao__nombre',
            'id_departamento_cacao__nombre'
        ).order_by('-fecha_compra')

        if not facturas.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron facturas para los parámetros dados."
            }, status=status.HTTP_404_NOT_FOUND)

        # Optimización: calcular totales en una sola consulta
        totales = facturas.aggregate(
            total_cuota_fomento=Sum('cuota_fomento'),
            total_kilos=Sum('total_kilos'),
            total_valor_bruto=Sum('valor_bruto'),
            total_valor_neto=Sum('valor_neto')
        )

        totales_data = {
            'valor_cuota_fomento_total': totales['total_cuota_fomento'] or 0,
            'total_kilos': totales['total_kilos'] or 0,
            'total_valor_bruto': totales['total_valor_bruto'] or 0,
            'total_valor_neto': totales['total_valor_neto'] or 0
        }

        # Lógica condicional para paginación
        if sin_paginacion:
            # Sin paginación: retornar todos los datos
            serializer = LibroCompraConsolidadoSerializer(facturas, many=True)
            return Response({
                'success': True,
                'data': {
                    'facturas': serializer.data,
                    'totales': totales_data,
                    'total_registros': facturas.count()
                },
                'message': 'Reporte consolidado consultado exitosamente (sin paginación).'
            }, status=status.HTTP_200_OK)
        else:
            # Con paginación: usar el paginador
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(facturas, request)
            serializer = LibroCompraConsolidadoSerializer(page, many=True)

            return paginator.get_paginated_response({
                'facturas': serializer.data,
                'totales': totales_data
            })

# Descargar libro de compra consolidado
class DescargarReporteLibroCompraConsolidadoView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')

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
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio' o 'fecha_final'."
            }, status=status.HTTP_400_BAD_REQUEST)

        facturas = FacturaUnica.objects.filter(
            fecha_compra__date__gte=fecha_inicio,
            fecha_compra__date__lte=fecha_final
        ).select_related(
            'id_persona_recaudador',
            'id_persona_proveedor',
            'id_municipio_cacao',
            'id_departamento_cacao'
        ).order_by('fecha_compra')

        if not facturas.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron facturas para los parámetros dados."
            }, status=status.HTTP_404_NOT_FOUND)

        items = []
        total_kilos = 0
        total_bruto = 0
        total_cuota = 0
        total_neto = 0

        for f in facturas:
            kilos = f.total_kilos or 0
            bruto = f.valor_bruto or 0
            cuota = f.cuota_fomento or 0
            neto = f.valor_neto or 0
            detalle = DetallesFacturaUnica.objects.filter(id_factura_unica=f).first()
            precio_kilo = detalle.valor_kilo if detalle else 0

            # Nombre recaudador
            rec = f.id_persona_recaudador
            if rec:
                if rec.tipo_persona == 'N':
                    nombrerecaudador = f"{rec.primer_nombre or ''} {rec.primer_apellido or ''}".strip()
                else:
                    nombrerecaudador = rec.razon_social or rec.nombre_comercial or ''
            else:
                nombrerecaudador = ''

            # Nombre proveedor
            prov = f.id_persona_proveedor
            if prov:
                if prov.tipo_persona == 'N':
                    nombreproveedor = f"{prov.primer_nombre or ''} {prov.primer_apellido or ''}".strip()
                else:
                    nombreproveedor = prov.razon_social or prov.nombre_comercial or ''
            else:
                nombreproveedor = ''

            items.append({
                "ndocumento": rec.numero_documento if rec else '',
                "nombrerecaudador": nombrerecaudador,
                "fcompra": f.fecha_compra.strftime('%d/%m/%Y') if f.fecha_compra else '',
                "nfactura": f.nro_factura_unica,
                "nitproveedor": prov.numero_documento if prov else '',
                "nombreproveedor": nombreproveedor,
                "municipio": f.id_municipio_cacao.nombre if f.id_municipio_cacao else '',
                "departamento": f.id_departamento_cacao.nombre if f.id_departamento_cacao else '',
                "kilos": formato_miles(kilos),
                "precio": formato_precio(precio_kilo),
                "vbruto": formato_precio(bruto),
                "cuota": formato_precio(cuota),
                "vneto": formato_precio(neto)
            })

            total_kilos += kilos
            total_bruto += bruto
            total_cuota += cuota
            total_neto += neto

        variables = {
            "i": {
                "fechainicio": fecha_inicio.strftime('%d/%m/%Y'),
                "fechafinal": fecha_final.strftime('%d/%m/%Y'),
                "totalkilos": formato_miles(total_kilos),
                "tvbruto": formato_precio(total_bruto),
                "tvcuotas": formato_precio(total_cuota),
                "tvneto": formato_precio(total_neto)
            },
            "items": items
        }

        plantilla = PlantillasDoc.objects.filter(nombre="Plantilla Libro Compra Fecha").first()
        if not plantilla:
            return Response({
                "success": False,
                "detail": "No se encontró la plantilla para generar el documento."
            }, status=status.HTTP_404_NOT_FOUND)

        url_documento = obtener_url_documento(request, plantilla.id_plantilla_doc, variables, True)
        documento_generado = DocumentosGenerados.objects.filter(id_documento_generado=url_documento).first()

        if not documento_generado or not documento_generado.documento_generado:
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
