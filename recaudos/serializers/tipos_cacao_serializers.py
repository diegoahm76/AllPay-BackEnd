from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from rest_framework import serializers
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica, TiposCacao
from seguridad.models.transversal_models import Municipio, Personas




#Tipos de cacao

class TiposCacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TiposCacao
        fields= '__all__'
        read_only_fields = ['id_tipo_cacao', 'fecha_creacion']


#Registro de compras de cacao
class FacturaUnicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacturaUnica
        fields = '__all__'
        read_only_fields = ['id_factura_unica', 'fecha_creacion']

class DetallesFacturaUnicaSerializer(serializers.ModelSerializer):
    id_tipo_cacao_nombre = serializers.ReadOnlyField(source='id_tipo_cacao.nombre')

    class Meta:
        model = DetallesFacturaUnica
        fields = '__all__'
        read_only_fields = ['id_detalle_factura_unica']

class PersonaProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Personas
        fields = ['id_persona', 'razon_social', 'numero_documento']

class MunicipioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Municipio
        fields = '__all__'