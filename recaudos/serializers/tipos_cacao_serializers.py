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

class PersonaSerializer(serializers.ModelSerializer):
    # Serializador para incluir el nombre completo de la persona
    class Meta:
        model = Personas
        fields = ['primer_nombre', 'primer_apellido', 'razon_social', 'nombre_comercial']
    
    def to_representation(self, instance):
        # Devolvemos el nombre completo de la persona
        if instance.tipo_persona == 'N':  # Si es persona natural
            return f"{instance.primer_nombre} {instance.primer_apellido}"
        else:  # Si es una persona jurídica
            return instance.razon_social if instance.razon_social else instance.nombre_comercial
        
class FacturaUnicaSerializer(serializers.ModelSerializer):
    nombre_persona_recaudador = serializers.SerializerMethodField()
    nombre_persona_proveedor = serializers.SerializerMethodField()
    nro_documento_proveedor = serializers.SerializerMethodField() 
    tipo_documento_proveedor = serializers.SerializerMethodField()
    nombre_municipio_cacao = serializers.StringRelatedField(source='id_municipio_cacao.nombre')
    nombre_departamento_cacao = serializers.StringRelatedField(source='id_departamento_cacao.nombre')
    id_porcentaje_cobro = serializers.SerializerMethodField()
    valor_porcentaje_cobro = serializers.SerializerMethodField()
    cod_tipo_cobro = serializers.SerializerMethodField()
    cod_tipo_comprador = serializers.SerializerMethodField()
    nombre_cod_tipo_comprador = serializers.CharField(source='get_cod_tipo_comprador_display', default=None)
  

    class Meta:
        model = FacturaUnica
        fields = '__all__'
        read_only_fields = ['id_factura_unica', 'fecha_creacion']

    def get_nombre_persona_recaudador(self, obj):
        recaudador = obj.id_persona_recaudador
        if recaudador.tipo_persona == 'N':  # Persona natural
            return f"{recaudador.primer_nombre} {recaudador.primer_apellido}"
        else:  # Persona jurídica
            return recaudador.razon_social if recaudador.razon_social else recaudador.nombre_comercial

    def get_nombre_persona_proveedor(self, obj):
        proveedor = obj.id_persona_proveedor
        if proveedor.tipo_persona == 'N':  # Persona natural
            return f"{proveedor.primer_nombre} {proveedor.segundo_nombre} {proveedor.primer_apellido} {proveedor.segundo_apellido}"
        else:  # Persona jurídica
            return proveedor.razon_social if proveedor.razon_social else proveedor.nombre_comercial
    
    def get_nro_documento_proveedor(self, obj):
        proveedor = obj.id_persona_proveedor
        return proveedor.numero_documento if proveedor else None

    def get_tipo_documento_proveedor(self, obj):
        proveedor = obj.id_persona_proveedor
        return proveedor.tipo_documento.nombre if proveedor else None

    def get_id_porcentaje_cobro(self, obj):
        return obj.id_porcentaje_cobro.id_porcentaje_cobro 

    def get_valor_porcentaje_cobro(self, obj):
        return obj.id_porcentaje_cobro.valor 

    def get_cod_tipo_cobro(self, obj):
        return obj.id_porcentaje_cobro.get_cod_tipo_cobro_display()  
    
    def get_cod_tipo_comprador(self, obj):
        return obj.cod_tipo_comprador  
    

    


from decimal import Decimal

class DetallesFacturaUnicaSerializer(serializers.ModelSerializer):
    nombre_tipo_cacao = serializers.ReadOnlyField(source='id_tipo_cacao.nombre')
    valor_bruto = serializers.SerializerMethodField() 
    cuota_fomento = serializers.SerializerMethodField()
    valor_neto = serializers.SerializerMethodField()
    class Meta:
        model = DetallesFacturaUnica
        fields = '__all__'
        read_only_fields = ['id_detalle_factura_unica']

    def get_valor_bruto(self, obj):
        # Calculamos el valor bruto (nro_kilos * valor_kilo)
        return obj.nro_kilos * obj.valor_kilo

    def get_cuota_fomento(self, obj):
        # Calculamos la cuota de fomento (valor_bruto * 0.03)
        valor_bruto = obj.nro_kilos * obj.valor_kilo
        cuota_fomento = valor_bruto * Decimal('0.03')  # Convertimos 0.03 a Decimal
        return cuota_fomento

    def get_valor_neto(self, obj):
        # Calculamos el valor neto (valor_bruto - cuota_fomento)
        valor_bruto = obj.nro_kilos * obj.valor_kilo
        cuota_fomento = valor_bruto * Decimal('0.03')  # Convertimos 0.03 a Decimal
        return valor_bruto - cuota_fomento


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

