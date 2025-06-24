from rest_framework import serializers
from recaudos.models import Pagos
from django.db.models import Sum

class PagosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pagos
        fields = '__all__'


class ObtenerPagosSerializer(serializers.ModelSerializer):
    numero_documento_pago = serializers.CharField(source='id_liquidacion_pago.nro_doc_pago', read_only=True)
    cod_estado_pago = serializers.CharField(source='get_cod_estado_pago_display', read_only=True)
    cod_medio_pago = serializers.CharField(source='get_cod_medio_pago_display', read_only=True)
    banco = serializers.SerializerMethodField()
    valor_cuota_fomento = serializers.SerializerMethodField()
    valor_intereses = serializers.SerializerMethodField()
    valor_pagado = serializers.SerializerMethodField()
    
    class Meta:
        model = Pagos
        fields = '__all__'
    
    def get_banco(self, obj):
        """
        Mapea el bank_code al nombre del banco correspondiente.
        Si no hay bank_code, retorna un valor por defecto basado en el medio de pago.
        """
        # Debug temporalmente
        print(f"DEBUG - bank_code: {getattr(obj, 'bank_code', 'NO_EXISTE')}")
        
        # Diccionario de mapeo de códigos de banco
        BANK_CODES = {
            "1815": "ALIANZA FIDUCIARIA",
            "1558": "BAN100",
            "15580": "BAN100QA",
            "1059": "BANCAMIA",
            "1040": "BANCO AGRARIO",
            "1081": "BANCO AGRARIO DESARROLLO",
            "1080": "BANCO AGRARIO QA DEFECTOS",
            "1032": "BANCO CAJA SOCIAL DESARROLLO",
            "1052": "BANCO COMERCIAL AVVILLAS S.A.",
            "1061": "BANCO COOMEVA S.A. - BANCOOMEVA",
            "1066": "BANCO COOPERATIVO COOPCENTRAL",
            "1051": "BANCO DAVIVIENDA",
            "1001": "BANCO DE BOGOTA DESARROLLO 2013",
            "1023": "BANCO DE OCCIDENTE",
            "1062": "BANCO FALABELLA",
            "1063": "BANCO FINANDINA S.A BIC",
            "1012": "BANCO GNB SUDAMERIS",
            "1071": "BANCO J.P. MORGAN COLOMBIA S.A.",
            "1047": "BANCO MUNDO MUJER S.A.",
            "1060": "BANCO PICHINCHA S.A.",
            "1002": "BANCO POPULAR",
            "1065": "BANCO SANTANDER COLOMBIA",
            "1069": "BANCO SERFINANZA",
            "1303": "BANCO UNION",
            "1022": "BANCO UNION COLOMBIANO",
            "1005": "BANCO UNION COLOMBIANO FD2",
            "1007": "BANCOLOMBIA QA",
            "1077": "BANKA",
            "1013": "BBVA COLOMBIA S.A.",
            "1513": "BBVA DESARROLLO",
            "1808": "BOLD CF",
            "1009": "CITIBANK COLOMBIA S.A.",
            "1812": "COINK SA",
            "1370": "COLTEFINANCIERA",
            "1292": "CONFIAR COOPERATIVA FINANCIERA",
            "1291": "COOFINEP COOPERATIVA FINANCIERA",
            "1289": "COOPERATIVA FINANCIERA COTRAFA",
            "1283": "COOPERATIVA FINANCIERA DE ANTIOQUIA CFA",
            "1816": "CREZCAMOS S.A. COMPAÑÍA DE FINANCIAMIENTO",
            "1097": "DALE",
            "1551": "DAVIPLATA",
            "1802": "DING TECNIPAGOS S.A.",
            "1121": "FINANCIERA JURISCOOP S.A. COMPAÑIA DE FINANCIAMIENTO",
            "1814": "GLOBAL 66",
            "1637": "IRIS",
            "1006": "ITAU",
            "1286": "JFK COOPERATIVA FINANCIERA",
            "1070": "LULO BANK",
            "1801": "MOVII S.A",
            "1508": "NEQUI CERTIFICACION",
            "1809": "NU",
            "1803": "POWWI",
            "121212": "Prueba Steve",
            "1811": "RAPPIPAY",
            "1813": "SANTANDER CONSUMER COLOMBIA",
            "1019": "SCOTIABANK COLPATRIA DESARROLLO",
            "1078": "SCOTIABANK COLPATRIA UAT",
            "1804": "Ualá"
        }
        
        # Si existe bank_code, usar el mapeo
        if hasattr(obj, 'bank_code') and obj.bank_code:
            return BANK_CODES.get(str(obj.bank_code), f"BANCO DESCONOCIDO (Código: {obj.bank_code})")
        
        # Fallback: si el medio de pago es bancario pero no hay bank_code
        medio_pago_display = obj.get_cod_medio_pago_display() if hasattr(obj, 'get_cod_medio_pago_display') else str(obj.cod_medio_pago)
        
        if medio_pago_display and "Pago por cuenta bancaria" in medio_pago_display:
            return "BANCO NO ESPECIFICADO"
                
        return None
    
    def get_valor_cuota_fomento(self, obj):
        """
        Obtiene la suma total de cuota_fomento de todas las facturas relacionadas con la liquidación del pago
        """
        if obj.id_liquidacion_pago:
            from recaudos.models import FacturaUnica
            cuota_fomento_total = FacturaUnica.objects.filter(
                id_liq_factura_unica=obj.id_liquidacion_pago
            ).aggregate(total=Sum('cuota_fomento'))['total']
            return cuota_fomento_total or 0
        return 0
    
    def get_valor_intereses(self, obj):
        """
        Obtiene el valor de intereses de la liquidación asociada al pago
        """
        if obj.id_liquidacion_pago and obj.id_liquidacion_pago.valor_intereses:
            return obj.id_liquidacion_pago.valor_intereses
        return 0
    
    def get_valor_pagado(self, obj):
        """
        Retorna el valor pagado, o si es null, calcula el valor basado en la liquidación
        """
        if obj.valor_pagado is not None:
            return obj.valor_pagado
        
        # Si valor_pagado es null, intentar obtenerlo de la liquidación
        if obj.id_liquidacion_pago and obj.id_liquidacion_pago.valor_pagar:
            return obj.id_liquidacion_pago.valor_pagar
        
        return None
