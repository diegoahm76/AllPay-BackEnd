from django.conf import settings
import ipaddress

# Mapear tipo de documento interno -> ZP (ejemplo)
DOC_MAP = {
    "CC": "CC", "CE": "CE", "NIT": "NIT", "TI": "TI", "PPN": "PPN",
}

def map_doc(tipo: str) -> str:
    """Mapea el tipo de documento interno al formato de ZonaPagos"""
    return DOC_MAP.get((tipo or "").upper(), "CC")

def ip_permitida(ip: str) -> bool:
    """Valida si la IP está en la lista de IPs permitidas"""
    redes = settings.ZPAGOS.get("IPS_PERMITIDAS") or []
    if not redes:
        return True
    ip_obj = ipaddress.ip_address(ip)
    for r in redes:
        try:
            if ip_obj in ipaddress.ip_network(r, strict=False):
                return True
        except Exception:
            continue
    return False

# Estados finales
ESTADOS_FINALES = {"1", "1000", "1001", "4000", "4003"}
ESTADOS_PEND = {"999", "4001"} 