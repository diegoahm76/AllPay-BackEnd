
from rest_framework import serializers
from seguridad.models.alertas_models import AlertasBandejaAlertaPersona, AlertasGeneradas, AlertasProgramadas, BandejaAlertaPersona, ConfiguracionClaseAlerta, FechaClaseAlerta, PersonasAAlertar
from rest_framework.validators import UniqueValidator, UniqueTogetherValidator

class BandejaAlertaPersonaGetSerializer(serializers.ModelSerializer):
     
     class Meta:
          model=BandejaAlertaPersona
          fields= '__all__'


class AlertasGeneradasSerializer(serializers.ModelSerializer):
    class Meta:
        model=AlertasGeneradas
        fields= '__all__'



class AlertasBandejaAlertaPersonaSerializer(serializers.ModelSerializer):
        alerta = AlertasGeneradasSerializer(many=False, read_only=True)
        class Meta:
            model=AlertasBandejaAlertaPersona
            fields= '__all__'


class ConfiguracionClaseAlertaGetSerializer(serializers.ModelSerializer):
        nombre_subsistema=serializers.ReadOnlyField(source='id_modulo_generador.subsistema', default=None)
        cod_categoria_clase_alerta_display = serializers.CharField(source='get_cod_categoria_clase_alerta_display', read_only=True)
        nivel_prioridad_display = serializers.CharField(source='get_nivel_prioridad_display', read_only=True)
        class Meta:
            model=ConfiguracionClaseAlerta
            fields='__all__'


class AlertasProgramadasUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AlertasProgramadas
        fields = '__all__'