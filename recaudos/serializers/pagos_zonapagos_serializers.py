from rest_framework import serializers

class InicioPagoInputSerializer(serializers.Serializer):
    """Serializer para iniciar un pago"""
    id_liquidacion = serializers.IntegerField()
    id_persona_pago = serializers.IntegerField()

class VerificarInputSerializer(serializers.Serializer):
    """Serializer para verificar un pago"""
    id_pago = serializers.CharField() 