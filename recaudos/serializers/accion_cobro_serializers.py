from rest_framework import serializers
from recaudos.models.recaudos_models import TipoAccion, AccionCobroPersuasivo, FacturaUnica
from seguridad.models.transversal_models import Personas


class TipoAccionSerializer(serializers.ModelSerializer):
    persona_crea_nombre = serializers.SerializerMethodField()
    plantilla_nombre = serializers.ReadOnlyField(source='plantilla.nombre')
    
    class Meta:
        model = TipoAccion
        fields = '__all__'
        extra_kwargs = {
            'id_persona_crea': {'read_only': True},
            'fecha_creacion': {'read_only': True},
            'item_ya_usado': {'read_only': True}
        }
    
    def get_persona_crea_nombre(self, obj):
        if obj.id_persona_crea:
            persona = obj.id_persona_crea
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None
    
    def validate_plantilla(self, value):
        """Validar que la plantilla esté activa si se selecciona"""
        if value and not value.activa:
            raise serializers.ValidationError("La plantilla seleccionada no está activa.")
        return value
    
    def create(self, validated_data):
        # Obtener el usuario del contexto de la request
        request = self.context.get('request')
        if request and request.user:
            validated_data['id_persona_crea'] = request.user.persona
        return super().create(validated_data)


class AccionCobroPersuasivoSerializer(serializers.ModelSerializer):
    factura_numero = serializers.ReadOnlyField(source='factura.nro_factura_unica')
    factura_valor_neto = serializers.ReadOnlyField(source='factura.valor_neto')
    factura_fecha_compra = serializers.ReadOnlyField(source='factura.fecha_compra')
    factura_recaudador_nombre = serializers.SerializerMethodField()
    tipo_accion_nombre = serializers.ReadOnlyField(source='tipo_accion.nombre')
    persona_crea_nombre = serializers.SerializerMethodField()
    documento_base64 = serializers.SerializerMethodField()
    
    class Meta:
        model = AccionCobroPersuasivo
        fields = '__all__'
        extra_kwargs = {
            'id_persona_crea': {'read_only': True},
            'fecha_creacion': {'read_only': True}
        }
    
    def get_factura_recaudador_nombre(self, obj):
        if obj.factura and obj.factura.id_persona_recaudador:
            persona = obj.factura.id_persona_recaudador
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None
    
    def get_persona_crea_nombre(self, obj):
        if obj.id_persona_crea:
            persona = obj.id_persona_crea
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None
    
    def get_documento_base64(self, obj):
        if obj.documento:
            import base64
            return base64.b64encode(obj.documento).decode('utf-8')
        return None
    
    def create(self, validated_data):
        # Obtener el usuario del contexto de la request
        request = self.context.get('request')
        if request and request.user:
            validated_data['id_persona_crea'] = request.user.persona
        return super().create(validated_data)


class AccionCobroPersuasivoCreateSerializer(serializers.ModelSerializer):
    """Serializer específico para crear acciones de cobro con validaciones adicionales"""
    
    class Meta:
        model = AccionCobroPersuasivo
        exclude = ['id_persona_crea', 'fecha_creacion']
    
    def validate_factura(self, value):
        """Validar que la factura existe y esté en estado válido para acciones de cobro"""
        if not value:
            raise serializers.ValidationError("La factura es requerida.")
        
        # Verificar que la factura no esté pagada
        if value.estado_factura == 'PA':
            raise serializers.ValidationError("No se pueden crear acciones de cobro para facturas pagadas.")
        
        return value
    
    def validate_tipo_accion(self, value):
        """Validar que el tipo de acción esté activo"""
        if value and not value.activo:
            raise serializers.ValidationError("El tipo de acción seleccionado no está activo.")
        
        return value
    
    def create(self, validated_data):
        # Obtener el usuario del contexto de la request
        request = self.context.get('request')
        if request and request.user:
            validated_data['id_persona_crea'] = request.user.persona
        return super().create(validated_data)


class AccionCobroPersuasivoListSerializer(serializers.ModelSerializer):
    """Serializer optimizado para listado de acciones de cobro"""
    factura_numero = serializers.ReadOnlyField(source='factura.nro_factura_unica')
    factura_valor_neto = serializers.ReadOnlyField(source='factura.valor_neto')
    tipo_accion_nombre = serializers.ReadOnlyField(source='tipo_accion.nombre')
    factura_recaudador_nombre = serializers.SerializerMethodField()
    
    class Meta:
        model = AccionCobroPersuasivo
        fields = [
            'id_accion_cobro', 'factura_numero', 'factura_valor_neto', 
            'factura_recaudador_nombre', 'fecha_registro', 'tipo_accion_nombre',
            'descripcion_accion', 'aplicar_plantilla', 'fecha_creacion'
        ]
    
    def get_factura_recaudador_nombre(self, obj):
        if obj.factura and obj.factura.id_persona_recaudador:
            persona = obj.factura.id_persona_recaudador
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None 