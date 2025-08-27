from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from decimal import Decimal

from recaudos.models.recaudos_models import Pagos, LiquidacionesFacturaUnica, Personas
from recaudos.serializers.pagos_zonapagos_serializers import InicioPagoInputSerializer, VerificarInputSerializer
from recaudos.integrations.zonapagos_client import inicio_pago, verificacion_pago
from recaudos.integrations.zonapagos_parser import parse_str_res_pago
from recaudos.integrations.zonapagos_utils import map_doc, ip_permitida, ESTADOS_FINALES, ESTADOS_PEND

ID_COMERCIO = settings.ZPAGOS["ID_COMERCIO"]
USR = settings.ZPAGOS["USUARIO"]
PWD = settings.ZPAGOS["CLAVE"]

class IniciarPagoRESTView(generics.CreateAPIView):
    """Vista para iniciar un pago en ZonaPagos"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InicioPagoInputSerializer

    def create(self, request, *args, **kwargs):
        data = self.serializer_class(data=request.data)
        data.is_valid(raise_exception=True)
        id_liq = data.validated_data["id_liquidacion"]
        id_per = data.validated_data["id_persona_pago"]

        liq = get_object_or_404(LiquidacionesFacturaUnica, pk=id_liq)
        per = get_object_or_404(Personas, pk=id_per)

        with transaction.atomic():
            pago = Pagos.objects.create(
                id_liquidacion_pago=liq,
                cod_estado_pago="PE",  # pendiente
                fecha_estado_pago=timezone.now(),
                cod_medio_pago="bank_account",
                gateway="ZONAPAGOS"
            )

        body = {
            "InformacionPago": {
                "flt_total_con_iva": float(liq.valor_pagar),
                "flt_valor_iva": float(getattr(liq, "valor_intereses", 0) or 0),
                "str_id_pago": str(pago.id_pago),
                "str_descripcion_pago": f"Pago liquidación {liq.nro_doc_pago}",
                "str_email": getattr(per, "email", "no-reply@fedecacao.org") or "no-reply@fedecacao.org",
                "str_id_cliente": getattr(per, "numero_documento", ""),
                "str_tipo_id": map_doc(getattr(per, "tipo_documento", "CC")),
                "str_nombre_cliente": getattr(per, "primer_nombre", "") or getattr(per, "razon_social", ""),
                "str_apellido_cliente": getattr(per, "primer_apellido", "") or "",
                "str_telefono_cliente": getattr(per, "telefono", "") or "",
                "str_opcional1": str(liq.pk)
            },
            "InformacionSeguridad": {
                "int_id_comercio": ID_COMERCIO,
                "str_usuario": USR,
                "str_clave": PWD,
                "int_modalidad": 1
            },
            "AdicionalesPago": [],
            "AdicionalesConfiguracion": []
        }
        
        try:
            resp = inicio_pago(body)
            # Esperado: int_codigo == 1 y str_url
            if int(resp.get("int_codigo", 0)) != 1:
                detalle = resp.get("str_descripcion_error") or resp.get("str_cod_error") or "Error inicio"
                raise ValidationError(detalle)

            return Response({
                "success": True,
                "redirect_url": resp.get("str_url"),
                "id_pago": pago.id_pago
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            # Si falla, eliminar el pago creado
            pago.delete()
            raise ValidationError(f"Error al iniciar pago: {str(e)}")

class VerificarPagoRESTView(generics.CreateAPIView):
    """Vista para verificar el estado de un pago"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = VerificarInputSerializer

    def create(self, request, *args, **kwargs):
        data = self.serializer_class(data=request.data)
        data.is_valid(raise_exception=True)
        id_pago = data.validated_data["id_pago"]

        body = {
            "int_id_comercio": ID_COMERCIO,
            "str_usr_comercio": USR,
            "str_pwd_Comercio": PWD,
            "str_id_pago": str(id_pago),
            "int_no_pago": -1
        }
        
        try:
            resp = verificacion_pago(body)
            if int(resp.get("int_estado", 0)) != 1:
                raise ValidationError(resp.get("str_detalle") or "Verificación sin pagos")

            pagos = parse_str_res_pago(resp.get("str_res_pago", ""))
            self._asentar(id_pago, pagos)
            return Response({"success": True, "data": pagos}, status=status.HTTP_201_CREATED)
        except Exception as e:
            raise ValidationError(f"Error al verificar pago: {str(e)}")

    def _asentar(self, id_pago, pagos):
        """Asienta los pagos verificados"""
        if not pagos:
            return
        p0 = pagos[0]
        estado = str(p0.get("int_estado_pago")).strip()
        obj = Pagos.objects.filter(id_pago=id_pago).select_for_update().first()
        if not obj:
            return
        
        obj.cod_estado_pago = estado
        obj.descripcion_gateway = p0.get("str_descripcion")
        obj.valor_pagado = _to_dec(p0.get("dbl_valor_pagado"))
        obj.fecha_estado_pago = timezone.now()
        obj.medio_pago = _medio(str(p0.get("int_id_forma_pago")))
        
        # extras comunes
        extras = p0.get("extras") or []
        if extras:
            obj.ticket_id = extras[0] if len(extras) > 0 else None
            
        if estado in ESTADOS_FINALES:
            obj.fecha_pago = timezone.now()
            _finalizar_documentos(obj)  # actualiza liquidación, facturas, PDFs
            
        obj.save()

def _medio(id_forma: str) -> str:
    """Mapea el ID de forma de pago a descripción"""
    try:
        i = int(id_forma)
    except Exception:
        return None
    return {29: "PSE", 32: "TC"}.get(i, str(i))

def _to_dec(x):
    """Convierte a Decimal de forma segura"""
    try:
        return Decimal(str(x)) if x is not None else None
    except Exception:
        return None

def _finalizar_documentos(pago: Pagos):
    """
    Finaliza los documentos cuando el pago es exitoso
    Aquí llamas tu lógica actual (la del webhook) para:
    - pasar liquidación L -> P,
    - facturas LQ -> PA,
    - generar PDF de recibo,
    - actualizar planes de pago, etc.
    Debe ser idempotente.
    """
    try:
        liq = pago.id_liquidacion_pago
        if liq:
            # Actualizar estado de liquidación
            liq.cod_estado = 'P'  # Pagado
            liq.save()
            
            # Actualizar estado de facturas
            facturas = liq.faturaunica_set.all()
            for factura in facturas:
                factura.estado_factura = 'PA'  # Pagado
                factura.save()
                
            # TODO: Aquí puedes agregar la generación de PDF y otras lógicas
            # servicios.recaudo.generar_recibo_pdf(liq, pago)
            
    except Exception as e:
        # Log del error pero no fallar
        print(f"Error al finalizar documentos: {e}")

class NotificarPagoRESTView(generics.GenericAPIView):
    """
    Callback GET de ZonaPagos tras el retorno del pagador.
    Acepta 'id_comercio' (oficial) o 'idcomercio' (compat), y 'id_pago'.
    """
    permission_classes = []  # público, pero filtramos por IP
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        ip = request.META.get("REMOTE_ADDR", "")
        if not ip_permitida(ip):
            return Response({"detail": "IP no permitida"}, status=403)

        id_comercio = request.query_params.get("id_comercio") or request.query_params.get("idcomercio")
        id_pago = request.query_params.get("id_pago")
        if not id_comercio or not id_pago:
            raise ValidationError("id_comercio y id_pago son requeridos")

        body = {
            "int_id_comercio": ID_COMERCIO,
            "str_usr_comercio": USR,
            "str_pwd_Comercio": PWD,
            "str_id_pago": str(id_pago),
            "int_no_pago": -1
        }
        
        try:
            resp = verificacion_pago(body)
            pagos = parse_str_res_pago(resp.get("str_res_pago", ""))
            # Asentar (idempotente)
            VerificarPagoRESTView()._asentar(id_pago, pagos)
            return Response({"success": True, "detail": "OK"})
        except Exception as e:
            return Response({"success": False, "detail": str(e)}, status=500) 