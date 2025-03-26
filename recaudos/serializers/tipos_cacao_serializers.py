from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from rest_framework import serializers
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica, PorcentajesCobro, TiposCacao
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


class PersonaProveedorSerializer(serializers.ModelSerializer):
    nombres = serializers.SerializerMethodField()
    apellidos = serializers.SerializerMethodField()

    class Meta:
        model = Personas
        fields = [
            'id_persona', 
            'tipo_documento', 
            'numero_documento', 
            'nombres', 
            'apellidos',
            'razon_social',
            'tipo_persona',
            'email',
            'direccion_notificaciones',
            'proveedor'
        ]

    def get_nombres(self, obj):
        """Concatenar primer y segundo nombre"""
        return f"{obj.primer_nombre} {obj.segundo_nombre}".strip() if obj.segundo_nombre else obj.primer_nombre

    def get_apellidos(self, obj):
        """Concatenar primer y segundo apellido"""
        return f"{obj.primer_apellido} {obj.segundo_apellido}".strip() if obj.segundo_apellido else obj.primer_apellido
    

class PorcentajesCobroSerializer(serializers.ModelSerializer):
    class Meta:
        model = PorcentajesCobro
        fields = '__all__'

