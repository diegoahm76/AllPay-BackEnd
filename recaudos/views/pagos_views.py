from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from datetime import datetime
from recaudos.models.recaudos_models import Pagos
from recaudos.models.recaudos_models import FacturaUnica
from recaudos.serializers.pagos_serializer import ObtenerPagosSerializer, PagosSerializer
from recaudos.models.recaudos_models import LiquidacionesFacturaUnica
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.views.cartera_view import obtener_url_documento
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from seguridad.utils import Util
from django.db.utils import ProgrammingError, OperationalError, DatabaseError
from django.db import transaction
from recaudos.models.acuerdos_pago_models import DetalleAcuerdoPago
from django.utils import timezone

class PagosWebhookView(generics.GenericAPIView):
    queryset = Pagos.objects.all()
    serializer_class = PagosSerializer
    #permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def actualizar_estado_facturas(self, liquidacion):
        facturas = liquidacion.faturaunica_set.all()
        for factura in facturas:
            factura.estado_factura = 'PA'
            factura.save()

    def actualizar_plan_pago_pagado(self, liquidacion):
        facturas = liquidacion.faturaunica_set.all()
        for factura in facturas:
            detalle = factura.detalleacuerdopago_set.first()
            if detalle and detalle.id_cuota_acuerdo_pago:
                cuota = detalle.id_cuota_acuerdo_pago
                cuota.pagada = True
                cuota.fecha_pago = datetime.now()
                cuota.save()
                plan = cuota.id_plan_pago
                # Si todas las cuotas del plan están pagadas, marcar el plan y la solicitud como pagados
                if plan and not plan.cuotasacuerdopago_set.filter(pagada=False).exists():
                    plan.estado = "PA"
                    plan.save()
                    # Cambiar el estado de la solicitud asociada a "pagado" si existe
                    solicitud = plan.id_solicitud_acuerdo_pago
                    if solicitud:
                        solicitud.estado = 'PA'
                        solicitud.save()

    def post(self, request):
        data = request.data
        print(data)
        data_in = {}
        if data.get('type') =='verification':
            return Response({'details': 'Webhook de verificación recibido'}, status=status.HTTP_200_OK)
        
        pago = self.get_queryset().filter(id_liquidacion_pago__nro_doc_pago=data.get('transaction').get('order_id')).first()
        liquidacion = LiquidacionesFacturaUnica.objects.filter(nro_doc_pago=data.get('transaction').get('order_id')).first()

        match(data.get('type')):
            case 'charge.created':
                print(pago)
                print(liquidacion)
                data_in['cod_pago_realizado'] = data.get('transaction').get('id')
                data_in['cod_estado_pago'] = 'PE'
                data_in['id_liquidacion_pago'] = liquidacion.id_liq_factura_unica
                data_in['cod_medio_pago'] = 'bank_account'
                data_in['fecha_estado_pago'] = data.get('event_date')
                data_in['nombres_persona_paga'] = data.get('transaction').get('customer').get('name')
                data_in['apellidos_persona_paga'] = data.get('transaction').get('customer').get('last_name')
                data_in['email_persona_paga'] = data.get('transaction').get('customer').get('email')
                data_in['nro_celular_persona_paga'] = data.get('transaction').get('customer').get('phone')
                if not pago:
                    serializer = self.serializer_class(data=data_in)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    return Response(serializer.data, status=status.HTTP_201_CREATED)
                else:
                    serializer = self.serializer_class(pago, data=data_in, partial=True)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    return Response(serializer.data, status=status.HTTP_200_OK)


            case 'charge.cancelled':
                data_in['cod_estado_pago'] = 'CA'
                data_in['fecha_estado_pago'] = data.get('event_date')
            case 'charge.failed':
                data_in['cod_estado_pago'] = 'FA'
                data_in['fecha_estado_pago'] = data.get('event_date')
            case 'charge.succeeded':
                data_in['cod_estado_pago'] = 'AP'
                data_in['fecha_estado_pago'] = data.get('event_date')
                data_in['valor_pagado'] = data.get('transaction').get('amount')
                data_in['fecha_pago'] = data.get('event_date')
                if liquidacion:
                    liquidacion.cod_estado = 'P'
                    liquidacion.save()
                    self.actualizar_estado_facturas(liquidacion)
                    self.actualizar_plan_pago_pagado(liquidacion)

            case _:
                return Response({'details': 'Tipo de pago no válido o webhook ya verificado'}, status=status.HTTP_400_BAD_REQUEST)
            
        serializer = self.serializer_class(pago, data=data_in, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

def obtener_url_documento(request, id_plantilla, variables, pdf):
# Simular el "request" como objeto que lleva los datos directamente
    class FakeRequest:
        def __init__(self, user, variables, id_documento=None):
            self.user = user
            self.data = {
                "id_plantilla_doc": id_plantilla,
                "variables": variables,
                "documento_generado": id_documento
            }

    # Debug: imprimir las variables que se envían al generador de documentos
    print(f"DEBUG obtener_url_documento - Variables que se envían al GeneradorDocumentosView:")
    for key, value in variables.items():
        print(f"{key}: {value} (tipo: {type(value)})")

    fake_request = FakeRequest(request.user, variables, None)

    generador_documento = GeneradorDocumentosView()
    convertidor_documento = ConvertWordToPdfView()
    data_documento = generador_documento.borrador(fake_request)

    if data_documento:
        id_documento_generado = data_documento.data.get("id_documento_generado")
        if not id_documento_generado:
            raise ValidationError("No se pudo generar el documento.")
        post_request = FakeRequest(request.user, variables, id_documento_generado)  
        if pdf:     
            respuesta = convertidor_documento.post(post_request)
            if respuesta.status_code != status.HTTP_201_CREATED:
                raise ValidationError("No se pudo obtener la URL del documento PDF generado.")    
        return id_documento_generado

    return "No se generó el documento"    

class PagosListView(generics.ListAPIView):
    serializer_class = ObtenerPagosSerializer
    permission_classes = [IsAuthenticated]

    def formatear_fecha_pago(self, fecha_str):
        """Convierte la fecha ISO a formato legible"""
        if not fecha_str:
            return ""
        
        try:
            fecha = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
            return fecha.strftime('%d/%m/%Y %H:%M:%S')
        except:
            return fecha_str

    def formatear_valor_monetario(self, valor):
        """Formatea valores monetarios como números enteros con símbolo de pesos"""
        if valor is None or valor == '' or valor == 0:
            return "$0"
        
        try:
            # Convertir directamente a float y luego a entero para eliminar decimales
            valor_numerico = float(valor)
            valor_entero = int(round(valor_numerico))
            
            # Formatear con separadores de miles y símbolo de peso (formato colombiano)
            return f"${valor_entero:,}".replace(',', '.')
        except (ValueError, TypeError) as e:
            print(f"Error formateando valor {valor}: {e}")
            return "$0"

    def generar_variables_documento_pago(self, datos_pago):
        """
        Mapea los datos del servicio de pagos a las variables del documento
        """
        # Construir nombre completo
        nombre_completo = ""
        if datos_pago.get('nombres_persona_paga'):
            nombre_completo = datos_pago['nombres_persona_paga']
        if datos_pago.get('apellidos_persona_paga') and datos_pago.get('apellidos_persona_paga') != 'None':
            nombre_completo += f" {datos_pago['apellidos_persona_paga']}"
        
        # Usar fecha_pago si existe, sino fecha_estado_pago
        fecha_pago = datos_pago.get('fecha_pago') or datos_pago.get('fecha_estado_pago')
        fecha_formateada = self.formatear_fecha_pago(fecha_pago)
        
        # Debug: imprimir valores antes del formateo
        print(f"DEBUG - Valores antes del formateo:")
        print(f"valor_pagado: {datos_pago.get('valor_pagado')} (tipo: {type(datos_pago.get('valor_pagado'))})")
        print(f"valor_cuota_fomento: {datos_pago.get('valor_cuota_fomento')} (tipo: {type(datos_pago.get('valor_cuota_fomento'))})")
        print(f"valor_intereses: {datos_pago.get('valor_intereses')} (tipo: {type(datos_pago.get('valor_intereses'))})")
        
        # Formatear valores monetarios
        valor_pago_formateado = self.formatear_valor_monetario(datos_pago.get('valor_pagado', ''))
        valor_cuota_formateado = self.formatear_valor_monetario(datos_pago.get('valor_cuota_fomento', ''))
        valor_intereses_formateado = self.formatear_valor_monetario(datos_pago.get('valor_intereses', ''))
        
        # Debug: imprimir valores después del formateo
        print(f"DEBUG - Valores después del formateo:")
        print(f"VALORPAGO: {valor_pago_formateado}")
        print(f"VALORCUOTA: {valor_cuota_formateado}")
        print(f"VALORINTERESES: {valor_intereses_formateado}")
        
        variables = {
            "FECHAPAGO": fecha_formateada,
            "NUMDOCUMENTO": datos_pago.get('numero_documento_pago', ''),
            "VALORPAGO": valor_pago_formateado,
            "VALORCUOTA": valor_cuota_formateado,
            "VALORINTERESES": valor_intereses_formateado,
            "ESTADOPAGO": datos_pago.get('cod_estado_pago', ''),
            "CODIGOAUTORIZACION": datos_pago.get('cod_pago_realizado', ''),
            "MEDIOPAGO": datos_pago.get('cod_medio_pago', ''),
            "NOMBRECOMPLETO": nombre_completo.strip(),
            "EMAIL": datos_pago.get('email_persona_paga', '')
        }
        
        # Debug: imprimir todas las variables que se van a enviar
        print(f"DEBUG - Variables finales que se envían al documento:")
        for key, value in variables.items():
            print(f"{key}: {value}")
        
        return variables

    def generar_documento_pago(self, request, datos_pago, id_plantilla_doc=93):
        """
        Genera el documento de pago automáticamente en formato PDF y guarda la referencia en el modelo
        """
        try:
            # Verificar que la plantilla existe
            plantilla = PlantillasDoc.objects.filter(id_plantilla_doc=id_plantilla_doc).first()
            if not plantilla:
                return None
            
            # Generar variables para el documento
            variables = self.generar_variables_documento_pago(datos_pago)
            
            # Generar el documento en PDF (siguiendo el patrón de paz y salvo)
            id_documento_generado = obtener_url_documento(
                request, 
                id_plantilla_doc, 
                variables, 
                pdf=True  # Cambiar a True para generar PDF
            )
            
            if not id_documento_generado:
                return None
                
            # Obtener información del documento generado
            documento = DocumentosGenerados.objects.filter(
                id_documento_generado=id_documento_generado
            ).first()
            
            if not documento:
                return None
            
            # Guardar la referencia del documento en el pago (siguiendo el patrón de paz y salvo)
            pago = Pagos.objects.filter(
                cod_pago_realizado=datos_pago.get('cod_pago_realizado')
            ).first()
            
            if pago:
                pago.doc_pago = documento
                pago.save()
            
            # Devolver archivo en PDF (siguiendo el patrón de paz y salvo)
            return {
                "id_documento_generado": documento.id_documento_generado,
                "documento_generado": documento.documento_generado.name,
                "archivo": Util.obtener_archivos(documento.documento_generado.name) if documento.documento_generado else None
            }
            
        except Exception as e:
            # Si hay error en la generación del documento, no fallar la consulta principal
            print(f"Error generando documento: {str(e)}")
            return None

    def get(self, request):
        id_liquidacion_pago = request.query_params.get('id_liquidacion_pago')
        cod_pago_realizado = request.query_params.get('cod_pago_realizado')
        id_plantilla_doc = request.query_params.get('id_plantilla_doc', 93)  # Por defecto 93
        generar_documento = request.query_params.get('generar_documento', 'true').lower() == 'true'
        
        queryset = Pagos.objects.all()
        if cod_pago_realizado:
            queryset = queryset.filter(cod_pago_realizado=cod_pago_realizado)
        if id_liquidacion_pago:
            queryset = queryset.filter(id_liquidacion_pago=id_liquidacion_pago)

        if queryset.count() > 0:
            queryset = queryset.last()  # Obtener el último pago si hay varios

        if not queryset:
            return Response({'detail': 'No se encontraron pagos.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.get_serializer(queryset)
        datos_pago = serializer.data
        
        # Preparar respuesta
        response_data = {
            "pago": datos_pago,
            "documento": None
        }
        
        # Generar documento si se solicita
        if generar_documento:
            try:
                id_plantilla_doc = int(id_plantilla_doc)
                documento_info = self.generar_documento_pago(request, datos_pago, id_plantilla_doc)
                response_data["documento"] = documento_info
            except ValueError:
                response_data["documento"] = {"error": "ID de plantilla inválido"}
            except Exception as e:
                response_data["documento"] = {"error": f"Error generando documento: {str(e)}"}
        
        return Response(response_data, status=status.HTTP_200_OK)

class DocumentoPagoView(APIView):
    """
    Vista para generar documentos de pago con plantilla específica
    """
    permission_classes = [IsAuthenticated]
    
    def formatear_fecha_pago(self, fecha_str):
        """Convierte la fecha ISO a formato legible"""
        if not fecha_str:
            return ""
        
        try:
            fecha = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
            return fecha.strftime('%d/%m/%Y %H:%M:%S')
        except:
            return fecha_str

    def formatear_valor_monetario(self, valor):
        """Formatea valores monetarios como números enteros con símbolo de pesos"""
        if valor is None or valor == '' or valor == 0:
            return "$0"
        
        try:
            # Convertir directamente a float y luego a entero para eliminar decimales
            valor_numerico = float(valor)
            valor_entero = int(round(valor_numerico))
            
            # Formatear con separadores de miles y símbolo de peso (formato colombiano)
            return f"${valor_entero:,}".replace(',', '.')
        except (ValueError, TypeError) as e:
            print(f"Error formateando valor {valor}: {e}")
            return "$0"

    def generar_variables_documento_pago(self, datos_pago):
        """
        Mapea los datos del servicio de pagos a las variables del documento
        """
        # Construir nombre completo
        nombre_completo = ""
        if datos_pago.get('nombres_persona_paga'):
            nombre_completo = datos_pago['nombres_persona_paga']
        if datos_pago.get('apellidos_persona_paga') and datos_pago.get('apellidos_persona_paga') != 'None':
            nombre_completo += f" {datos_pago['apellidos_persona_paga']}"
        
        # Usar fecha_pago si existe, sino fecha_estado_pago
        fecha_pago = datos_pago.get('fecha_pago') or datos_pago.get('fecha_estado_pago')
        fecha_formateada = self.formatear_fecha_pago(fecha_pago)
        
        # Debug: imprimir valores antes del formateo
        print(f"DEBUG - Valores antes del formateo:")
        print(f"valor_pagado: {datos_pago.get('valor_pagado')} (tipo: {type(datos_pago.get('valor_pagado'))})")
        print(f"valor_cuota_fomento: {datos_pago.get('valor_cuota_fomento')} (tipo: {type(datos_pago.get('valor_cuota_fomento'))})")
        print(f"valor_intereses: {datos_pago.get('valor_intereses')} (tipo: {type(datos_pago.get('valor_intereses'))})")
        
        # Formatear valores monetarios
        valor_pago_formateado = self.formatear_valor_monetario(datos_pago.get('valor_pagado', ''))
        valor_cuota_formateado = self.formatear_valor_monetario(datos_pago.get('valor_cuota_fomento', ''))
        valor_intereses_formateado = self.formatear_valor_monetario(datos_pago.get('valor_intereses', ''))
        
        # Debug: imprimir valores después del formateo
        print(f"DEBUG - Valores después del formateo:")
        print(f"VALORPAGO: {valor_pago_formateado}")
        print(f"VALORCUOTA: {valor_cuota_formateado}")
        print(f"VALORINTERESES: {valor_intereses_formateado}")
        
        variables = {
            "FECHAPAGO": fecha_formateada,
            "NUMDOCUMENTO": datos_pago.get('numero_documento_pago', ''),
            "VALORPAGO": valor_pago_formateado,
            "VALORCUOTA": valor_cuota_formateado,
            "VALORINTERESES": valor_intereses_formateado,
            "ESTADOPAGO": datos_pago.get('cod_estado_pago', ''),
            "CODIGOAUTORIZACION": datos_pago.get('cod_pago_realizado', ''),
            "MEDIOPAGO": datos_pago.get('cod_medio_pago', ''),
            "NOMBRECOMPLETO": nombre_completo.strip(),
            "EMAIL": datos_pago.get('email_persona_paga', '')
        }
        
        # Debug: imprimir todas las variables que se van a enviar
        print(f"DEBUG - Variables finales que se envían al documento:")
        for key, value in variables.items():
            print(f"{key}: {value}")
        
        return variables

    def post(self, request):
        """
        Genera un documento de pago utilizando los datos del servicio de pagos
        """
        try:
            # Obtener parámetros de la request
            id_plantilla_doc = request.data.get('id_plantilla_doc')
            cod_pago_realizado = request.data.get('cod_pago_realizado')
            id_liquidacion_pago = request.data.get('id_liquidacion_pago')
            
            # Validaciones
            if not id_plantilla_doc:
                raise ValidationError("El parámetro 'id_plantilla_doc' es obligatorio.")
            
            if not cod_pago_realizado and not id_liquidacion_pago:
                raise ValidationError("Debe proporcionar 'cod_pago_realizado' o 'id_liquidacion_pago'.")
            
            # Verificar que la plantilla existe
            plantilla = PlantillasDoc.objects.filter(id_plantilla_doc=id_plantilla_doc).first()
            if not plantilla:
                raise ValidationError(f"No se encontró la plantilla con ID {id_plantilla_doc}.")
            
            # Obtener datos del pago
            queryset = Pagos.objects.all()
            if cod_pago_realizado:
                queryset = queryset.filter(cod_pago_realizado=cod_pago_realizado)
            if id_liquidacion_pago:
                queryset = queryset.filter(id_liquidacion_pago=id_liquidacion_pago)

            if queryset.count() > 0:
                pago = queryset.last()  # Obtener el último pago si hay varios
            else:
                raise ValidationError("No se encontraron pagos con los parámetros proporcionados.")

            # Serializar datos del pago
            serializer = ObtenerPagosSerializer(pago)
            datos_pago = serializer.data
            
            # Generar variables para el documento
            variables = self.generar_variables_documento_pago(datos_pago)
            
            # Generar el documento en PDF (siguiendo el patrón de paz y salvo)
            id_documento_generado = obtener_url_documento(
                request, 
                id_plantilla_doc, 
                variables, 
                pdf=True  # Cambiar a True para generar PDF
            )
            
            if not id_documento_generado:
                raise ValidationError("No se pudo generar el documento.")
                
            # Obtener información del documento generado
            documento = DocumentosGenerados.objects.filter(
                id_documento_generado=id_documento_generado
            ).first()
            
            if not documento:
                raise ValidationError("No se encontró el documento generado.")
            
            # Guardar la referencia del documento en el pago (siguiendo el patrón de paz y salvo)
            if pago:
                pago.doc_pago = documento
                pago.save()
            
            data_response = {
                "id_documento_generado": documento.id_documento_generado,
                "documento_generado": documento.documento_generado.name,
                "archivo": Util.obtener_archivos(documento.documento_generado.name) if documento.documento_generado else None,
                "datos_pago": datos_pago
            }
            
            return Response({
                "success": True,
                "detail": "Documento de pago generado correctamente.",
                "data": data_response
            }, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "success": False,
                "detail": f"Error interno: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MarcarFacturasPagadasPorRangoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            desde = request.data.get('nro_factura_desde')
            hasta = request.data.get('nro_factura_hasta')
            medio_pago = request.data.get('cod_medio_pago', 'bank_account')
            valor_pagado = request.data.get('valor_pagado')
            fecha_pago = request.data.get('fecha_pago')

            if desde is None or hasta is None:
                return Response({
                    'success': False,
                    'detail': 'Debe enviar nro_factura_desde y nro_factura_hasta.'
                }, status=status.HTTP_400_BAD_REQUEST)

            facturas = FacturaUnica.objects.filter(
                nro_factura_unica__gte=desde,
                nro_factura_unica__lte=hasta
            )
            if not facturas.exists():
                return Response({'success': False, 'detail': 'No se encontraron facturas en el rango.'}, status=status.HTTP_404_NOT_FOUND)

            # Tomar todas las facturas del rango (sin importar estado previo)
            cuota_fomento_total = sum([f.cuota_fomento for f in facturas])
            intereses_total = 0

            doc_pago_id = request.data.get('doc_pago_id')
            if not doc_pago_id:
                return Response({'success': False, 'detail': 'doc_pago_id es obligatorio para crear/actualizar la liquidación.'}, status=status.HTTP_400_BAD_REQUEST)

            doc_pago = DocumentosGenerados.objects.filter(id_documento_generado=doc_pago_id).first()
            if not doc_pago or not getattr(doc_pago, 'consecutivo', None):
                return Response({'success': False, 'detail': 'Documento de pago inválido o sin consecutivo.'}, status=status.HTTP_400_BAD_REQUEST)

            liquidacion = LiquidacionesFacturaUnica.objects.filter(nro_doc_pago=doc_pago.consecutivo).first()
            if liquidacion:
                liquidacion.valor_pagar = cuota_fomento_total
                liquidacion.valor_intereses = intereses_total
                liquidacion.id_persona_liquida = request.user.persona
                liquidacion.fecha_liquidacion = timezone.now()
                liquidacion.doc_pago = doc_pago
                liquidacion.codigo_barras = request.data.get('codigo_barras', getattr(liquidacion, 'codigo_barras', '') or '')
                liquidacion.save()
            else:
                liquidacion = LiquidacionesFacturaUnica.objects.create(
                    cod_estado='L',
                    nro_doc_pago=doc_pago.consecutivo,
                    fecha_pago=None,
                    valor_pagar=cuota_fomento_total,
                    valor_intereses=intereses_total,
                    fecha_liquidacion=timezone.now(),
                    id_persona_liquida=request.user.persona,
                    doc_pago=doc_pago,
                    codigo_barras=request.data.get('codigo_barras', ''),
                )

            # Asociar TODAS las facturas del rango a la liquidación
            facturas.update(id_liq_factura_unica=liquidacion)

            pago = None
            nota = None
            try:
                with transaction.atomic():
                    pago, _ = Pagos.objects.get_or_create(
                        id_liquidacion_pago=liquidacion,
                        defaults={
                            'cod_pago_realizado': doc_pago.consecutivo,
                            'cod_estado_pago': 'AP',
                            'fecha_estado_pago': timezone.now(),
                            'cod_medio_pago': medio_pago,
                            'valor_pagado': valor_pagado or cuota_fomento_total,
                            'fecha_pago': fecha_pago or timezone.now(),
                        }
                    )
                    if pago.cod_estado_pago != 'AP':
                        pago.cod_estado_pago = 'AP'
                        pago.valor_pagado = valor_pagado or cuota_fomento_total
                        pago.fecha_estado_pago = timezone.now()
                        pago.fecha_pago = fecha_pago or timezone.now()
                        pago.cod_medio_pago = medio_pago
                        pago.save()
            except (ProgrammingError, OperationalError, DatabaseError) as e:
                # Si faltan columnas en la tabla Pagos, revertimos solo el bloque de pago y continuamos
                error_msg = str(e).split("\n")[0]
                nota = f"Pago no registrado por esquema de BD: {error_msg}"


            liquidacion.cod_estado = 'P'
            liquidacion.fecha_pago = timezone.now()
            liquidacion.save()

            # Marcar TODAS las facturas del rango como pagadas
            facturas.update(estado_factura='PA')

            # Marcar cuotas asociadas como pagadas (si existen)
            try:
                detalles = DetalleAcuerdoPago.objects.filter(
                    id_factura_unica__in=facturas.values_list('id_factura_unica', flat=True),
                    id_cuota_acuerdo_pago__isnull=False
                ).select_related('id_cuota_acuerdo_pago', 'id_cuota_acuerdo_pago__id_plan_pago', 'id_cuota_acuerdo_pago__id_plan_pago__id_solicitud_acuerdo_pago')

                cuotas_actualizadas = set()
                for det in detalles:
                    cuota = det.id_cuota_acuerdo_pago
                    if cuota and cuota.id_cuota_acuerdo_pago not in cuotas_actualizadas:
                        cuota.pagada = True
                        cuota.fecha_pago = timezone.now()
                        cuota.save()
                        cuotas_actualizadas.add(cuota.id_cuota_acuerdo_pago)

                        plan = getattr(cuota, 'id_plan_pago', None)
                        if plan and not plan.cuotasacuerdopago_set.filter(pagada=False).exists():
                            plan.estado = 'PA'
                            plan.save()
                            solicitud = getattr(plan, 'id_solicitud_acuerdo_pago', None)
                            if solicitud:
                                solicitud.estado = 'PA'
                                solicitud.save()
            except Exception:
                # Si falla, no interrumpir el marcado principal
                pass

            return Response({
                'success': True,
                'detail': f'Facturas del {desde} al {hasta} marcadas como pagadas.',
                'nro_doc_pago': liquidacion.nro_doc_pago,
                'liquidacion': liquidacion.id_liq_factura_unica,
                'facturas_actualizadas': list(facturas.values_list('nro_factura_unica', flat=True)),
                'nota': nota
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'success': False, 'detail': f'Error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)