from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from recaudos.models.recaudos_models import Pagos
from recaudos.integrations.zonapagos_client import verificacion_pago
from recaudos.integrations.zonapagos_parser import parse_str_res_pago
from recaudos.views.pagos_zonapagos_views import VerificarPagoRESTView
from recaudos.integrations.zonapagos_utils import ESTADOS_PEND

class Command(BaseCommand):
    help = "Sonda pagos pendientes ZonaPagos"

    def handle(self, *args, **opts):
        hace_7 = timezone.now() - timedelta(minutes=7)
        qs = Pagos.objects.filter(
            cod_estado_pago__in=ESTADOS_PEND, 
            fecha_estado_pago__lte=hace_7,
            cod_pago_realizado__startswith="ZONAPAGOS-"
        )
        
        ID_COMERCIO = settings.ZPAGOS["ID_COMERCIO"]
        USR = settings.ZPAGOS["USUARIO"]
        PWD = settings.ZPAGOS["CLAVE"]
        asentar = VerificarPagoRESTView()._asentar

        self.stdout.write(f"Sondeando {qs.count()} pagos pendientes...")

        for p in qs:
            try:
                body = {
                    "int_id_comercio": ID_COMERCIO,
                    "str_usr_comercio": USR,
                    "str_pwd_Comercio": PWD,
                    "str_id_pago": str(p.id_pago),
                    "int_no_pago": -1
                }
                resp = verificacion_pago(body)
                raw = resp.get("str_res_pago", "")
                pagos = parse_str_res_pago(raw)
                # Guardar raw
                try:
                    p.raw_respuesta = raw
                    p.save(update_fields=["raw_respuesta"])
                except Exception:
                    pass
                asentar(p.id_pago, pagos)
                self.stdout.write(f"Pago {p.id_pago} actualizado")
            except Exception as e:
                self.stdout.write(f"Error en pago {p.id_pago}: {e}")

        self.stdout.write(self.style.SUCCESS("Sondeo completado")) 