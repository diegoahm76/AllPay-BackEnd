from rest_framework import serializers
from recaudos.models import Pagos

class PagosSerializer(serializers.ModelSerializer):
    class Meta:
        model = Pagos
        fields = '__all__'


class ObtenerPagosSerializer(serializers.ModelSerializer):
    numero_documento_pago = serializers.CharField(source='id_liquidacion_pago.nro_doc_pago', read_only=True)
    cod_estado_pago = serializers.CharField(source='get_cod_estado_pago_display', read_only=True)
    cod_medio_pago = serializers.CharField(source='get_cod_medio_pago_display', read_only=True)
    class Meta:
        model = Pagos
        fields = '__all__'
