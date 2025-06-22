from rest_framework import serializers
from recaudos.models.recaudos_models import CobroPersuasivo, PersuasivoFacturas, FacturaUnica
from seguridad.models.transversal_models import Personas


class CobroPersuasivoSerializer(serializers.ModelSerializer):
    persona_crea_nombre = serializers.SerializerMethodField()
    facturas_asociadas = serializers.SerializerMethodField()
    
    class Meta:
        model = CobroPersuasivo
        fields = '__all__'
        extra_kwargs = {
            'id_persona_crea': {'read_only': True},
            'fecha_creacion': {'read_only': True}
        }
    
    def get_persona_crea_nombre(self, obj):
        if obj.id_persona_crea:
            persona = obj.id_persona_crea
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None
    
    def get_facturas_asociadas(self, obj):
        """Obtener las facturas asociadas a este cobro persuasivo"""
        persuasivo_facturas = PersuasivoFacturas.objects.filter(cobro_persuasivo=obj)
        return [{
            'id_factura': pf.factura.id_factura_unica,
            'nro_factura': pf.factura.nro_factura_unica,
            'valor_neto': pf.factura.valor_neto,
            'fecha_compra': pf.factura.fecha_compra,
            'recaudador': pf.factura.id_persona_recaudador.razon_social if pf.factura.id_persona_recaudador.razon_social 
                         else f"{pf.factura.id_persona_recaudador.primer_nombre} {pf.factura.id_persona_recaudador.primer_apellido}"
        } for pf in persuasivo_facturas]
    
    def create(self, validated_data):
        # Obtener el usuario del contexto de la request
        request = self.context.get('request')
        if request and request.user:
            validated_data['id_persona_crea'] = request.user.persona
        return super().create(validated_data)


class PersuasivoFacturasSerializer(serializers.ModelSerializer):
    factura_numero = serializers.ReadOnlyField(source='factura.nro_factura_unica')
    factura_valor_neto = serializers.ReadOnlyField(source='factura.valor_neto')
    factura_fecha_compra = serializers.ReadOnlyField(source='factura.fecha_compra')
    factura_recaudador_nombre = serializers.SerializerMethodField()
    cobro_persuasivo_descripcion = serializers.ReadOnlyField(source='cobro_persuasivo.descripcion')
    
    class Meta:
        model = PersuasivoFacturas
        fields = '__all__'
    
    def get_factura_recaudador_nombre(self, obj):
        if obj.factura and obj.factura.id_persona_recaudador:
            persona = obj.factura.id_persona_recaudador
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None
    

class CobroPersuasivoCreateSerializer(serializers.ModelSerializer):
    """Serializer específico para crear cobros persuasivos con validaciones adicionales"""
    facturas = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        help_text="Lista de IDs de facturas a asociar"
    )
    
    class Meta:
        model = CobroPersuasivo
        exclude = ['id_persona_crea', 'fecha_creacion']
    
    def validate_facturas(self, value):
        """Validar que las facturas existan y estén en estado válido para acciones de cobro"""
        if not value:
            raise serializers.ValidationError("Debe seleccionar al menos una factura.")
        
        facturas = FacturaUnica.objects.filter(id_factura_unica__in=value)
        
        if len(facturas) != len(value):
            raise serializers.ValidationError("Una o más facturas no existen.")
        
        # Verificar que las facturas no estén pagadas
        facturas_pagadas = facturas.filter(estado_factura='PA')
        if facturas_pagadas.exists():
            numeros_pagadas = list(facturas_pagadas.values_list('nro_factura_unica', flat=True))
            raise serializers.ValidationError(
                f"No se pueden crear acciones de cobro para facturas pagadas: {', '.join(map(str, numeros_pagadas))}"
            )
        
        return value
    
    def create(self, validated_data):
        facturas_ids = validated_data.pop('facturas')
        
        # Obtener el usuario del contexto de la request
        request = self.context.get('request')
        if request and request.user:
            validated_data['id_persona_crea'] = request.user.persona
        
        # Crear el cobro persuasivo
        cobro_persuasivo = super().create(validated_data)

        # Crear las relaciones con las facturas
        for factura_id in facturas_ids:
            PersuasivoFacturas.objects.create(
                cobro_persuasivo=cobro_persuasivo,
                factura_id=factura_id
            )
        
        return cobro_persuasivo


class CobroPersuasivoListSerializer(serializers.ModelSerializer):
    """Serializer optimizado para listado de cobros persuasivos"""
    persona_crea_nombre = serializers.SerializerMethodField()
    cantidad_facturas = serializers.SerializerMethodField()
    facturas_numeros = serializers.SerializerMethodField()
    
    class Meta:
        model = CobroPersuasivo
        fields = [
            'id_cobro_persuasivo', 'cod_accion_registrada', 'descripcion', 
            'consecutivo', 'fecha_creacion', 'persona_crea_nombre',
            'cantidad_facturas', 'facturas_numeros'
        ]
    
    def get_persona_crea_nombre(self, obj):
        if obj.id_persona_crea:
            persona = obj.id_persona_crea
            if persona.tipo_persona == 'N':  # Persona Natural
                return f"{persona.primer_nombre} {persona.primer_apellido}"
            else:  # Persona Jurídica
                return persona.razon_social
        return None 
    
    def get_cantidad_facturas(self, obj):
        return PersuasivoFacturas.objects.filter(cobro_persuasivo=obj).count()
    
    def get_facturas_numeros(self, obj):
        persuasivo_facturas = PersuasivoFacturas.objects.filter(cobro_persuasivo=obj).select_related('factura')
        return [pf.factura.nro_factura_unica for pf in persuasivo_facturas] 