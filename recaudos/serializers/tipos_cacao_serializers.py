from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from rest_framework import serializers
from recaudos.models.recaudos_models import TiposCacao




#TIPOS DE CACAO

class TiposCacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TiposCacao
        fields= '__all__'
        read_only_fields = ['id_tipo_cacao', 'fecha_creacion']