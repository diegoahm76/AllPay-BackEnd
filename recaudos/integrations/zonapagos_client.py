import requests
from django.conf import settings

BASE = settings.ZPAGOS["BASE"]

def inicio_pago(body: dict) -> dict:
    """Inicia un pago en ZonaPagos"""
    url = f"{BASE}/InicioPago"
    r = requests.post(url, json=body, timeout=30)
    r.raise_for_status()
    return r.json()

def verificacion_pago(body: dict) -> dict:
    """Verifica el estado de un pago en ZonaPagos"""
    url = f"{BASE}/VerificaciónPago"
    r = requests.post(url, json=body, timeout=30)
    r.raise_for_status()
    return r.json() 