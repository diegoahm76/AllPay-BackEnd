from rest_framework import serializers
from recaudos.models.documento_models import PlantillasDoc, DocumentosGenerados, AsignacionDocs
from recaudos.models.recaudos_models import ConfiguracionConsecutivo, FacturaUnica
from docxtpl import DocxTemplate
from recaudos.utils import Utils
import os
from seguridad.utils import Util
from recaudos.models.recaudos_models import DetallesFacturaUnica

class FacturaUnicaRecaudadorSerializer(serializers.ModelSerializer):
    tipo_documento_proveedor = serializers.CharField(source='id_persona_proveedor.tipo_documento')
    nro_documento_proveedor = serializers.CharField(source='id_persona_proveedor.numero_documento')
    municipio_cacao_nombre = serializers.CharField(source='id_municipio_cacao.nombre')
    departamento_cacao_nombre = serializers.CharField(source='id_departamento_cacao.nombre')
    nombre_proveedor = serializers.SerializerMethodField()
    valores_kilo = serializers.SerializerMethodField()

    class Meta:
        model = FacturaUnica
        fields = [
            'id_persona_recaudador',
            'nro_factura_unica',
            'fecha_compra',
            'tipo_documento_proveedor',
            'nro_documento_proveedor',
            'nombre_proveedor',
            'municipio_cacao_nombre',
            'departamento_cacao_nombre',
            'total_kilos',
            'valor_bruto',
            'cuota_fomento',
            'valor_neto',
            'valores_kilo',
        ]

    def get_nombre_proveedor(self, obj):
        proveedor = obj.id_persona_proveedor
        if proveedor.tipo_persona == 'N':
            return f"{proveedor.primer_nombre} {proveedor.primer_apellido}"
        else:
            return proveedor.razon_social or proveedor.nombre_comercial

    def get_valores_kilo(self, obj):  # Cambia aquí
        detalles = DetallesFacturaUnica.objects.filter(id_factura_unica=obj)
        return [float(detalle.valor_kilo) for detalle in detalles]
