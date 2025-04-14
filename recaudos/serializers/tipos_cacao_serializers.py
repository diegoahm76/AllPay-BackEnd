from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from rest_framework import serializers
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica, PorcentajesCobro, TiposCacao, CargueSicex
from seguridad.models.transversal_models import Municipio, Personas
from seguridad.choices.cod_tipo_comprador import cod_tipo_comprador_CHOICES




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
        codigos = obj.cod_tipo_comprador or ""
        cod_map = dict(cod_tipo_comprador_CHOICES)
        valores = codigos.split('|')
        nombres = [cod_map.get(c.strip().upper(), c.strip()) for c in valores]
        return " | ".join(nombres)
    

    


from decimal import Decimal

from decimal import Decimal

class DetallesFacturaUnicaSerializer(serializers.ModelSerializer):
    nombre_tipo_cacao = serializers.ReadOnlyField(source='id_tipo_cacao.nombre')
    valor_bruto = serializers.SerializerMethodField()
    cuota_fomento = serializers.SerializerMethodField()
    valor_neto = serializers.SerializerMethodField()
    proveedor_info = serializers.SerializerMethodField()
    recaudador_info = serializers.SerializerMethodField()

    class Meta:
        model = DetallesFacturaUnica
        fields = [
            'id_detalle_factura_unica',
            'id_factura_unica',
            'id_tipo_cacao',
            'nro_kilos',
            'valor_kilo',
            'nombre_tipo_cacao',
            'valor_bruto',
            'cuota_fomento',
            'valor_neto',
            'proveedor_info',
            'recaudador_info',  # Añadido aquí
        ]
        read_only_fields = ['id_detalle_factura_unica']

    def get_valor_bruto(self, obj):
        # Calculamos el valor bruto (nro_kilos * valor_kilo)
        return obj.nro_kilos * obj.valor_kilo

    def get_cuota_fomento(self, obj):
        # Calculamos la cuota de fomento (valor_bruto * 0.03)
        valor_bruto = obj.nro_kilos * obj.valor_kilo
        cuota_fomento = valor_bruto * Decimal('0.03') 
        return cuota_fomento

    def get_valor_neto(self, obj):
        # Calculamos el valor neto (valor_bruto - cuota_fomento)
        valor_bruto = obj.nro_kilos * obj.valor_kilo
        cuota_fomento = valor_bruto * Decimal('0.03') 
        return valor_bruto - cuota_fomento

    def get_proveedor_info(self, obj):
        # Obtener información del proveedor desde la factura relacionada
        proveedor = obj.id_factura_unica.id_persona_proveedor

        # Crear un diccionario con la información que deseas retornar
        proveedor_data = {
            "id_proveedor": proveedor.id_persona if proveedor else None,
            'nombre_completo_o_comercial': self.get_nombre_completo_o_comercial(proveedor),
            'tipo_documento': self.get_tipo_documento(proveedor),
            'numero_documento': proveedor.numero_documento if proveedor else None,
            'municipio': proveedor.cod_municipio_expedicion_id.nombre if proveedor.cod_municipio_expedicion_id else None,
            'departamento': proveedor.cod_municipio_expedicion_id.cod_departamento.nombre if proveedor.cod_municipio_expedicion_id and proveedor.cod_municipio_expedicion_id.cod_departamento else None
        }

        return proveedor_data  

    def get_nombre_completo_o_comercial(self, proveedor):
        # Retornar nombre completo si es persona natural, o nombre comercial si es jurídica
        if proveedor.tipo_persona == 'N':  # Persona natural
            return f"{proveedor.primer_nombre} {proveedor.primer_apellido}"
        else:  # Persona jurídica
            return proveedor.nombre_comercial if proveedor.nombre_comercial else proveedor.razon_social

    def get_tipo_documento(self, proveedor):
        # Obtener el tipo de documento del proveedor (solo el nombre)
        return proveedor.tipo_documento.nombre if proveedor and proveedor.tipo_documento else None

    def get_recaudador_info(self, obj):
        recaudador = obj.id_factura_unica.id_persona_recaudador

        def get_cod_tipo_comprador_display(codigos):
            cod_map = dict(cod_tipo_comprador_CHOICES)
            valores = codigos.split('|')
            nombres = [cod_map.get(c.strip().upper(), c.strip()) for c in valores]
            return " | ".join(nombres)

        recaudador_data = {
            "id_recaudador": recaudador.id_persona if recaudador else None,
            "fecha_compra": obj.id_factura_unica.fecha_compra,
            'fecha_registro': obj.id_factura_unica.fecha_creacion,
            'tipo_documento': self.get_tipo_documento(recaudador),
            'numero_documento': recaudador.numero_documento if recaudador else None,
            'nombre_completo_o_comercial': self.get_nombre_completo_o_comercial(recaudador),
            'telefono': recaudador.telefono_celular if recaudador.telefono_celular else recaudador.telefono_celular_empresa if recaudador.telefono_celular_empresa else None,
            'email': recaudador.email if recaudador.email else None,
            'direccion_notificaciones': recaudador.direccion_notificaciones if recaudador.direccion_notificaciones else None,
            'municipio': recaudador.cod_municipio_expedicion_id.nombre if recaudador.cod_municipio_expedicion_id else None,
            'departamento': recaudador.cod_municipio_expedicion_id.cod_departamento.nombre if recaudador.cod_municipio_expedicion_id and recaudador.cod_municipio_expedicion_id.cod_departamento else None,
            'tipo_comprador': get_cod_tipo_comprador_display(obj.id_factura_unica.cod_tipo_comprador),
            'nro_factura_unica': obj.id_factura_unica.nro_factura_unica,
        }

        return recaudador_data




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
    cod_municipio_expedicion_id = serializers.SerializerMethodField()
    nombre_municipio_expedicion = serializers.SerializerMethodField()
    cod_departamento_expedicion = serializers.SerializerMethodField()
    nombre_departamento_expedicion = serializers.SerializerMethodField()
    codigo_municipio_residencial_laboral = serializers.SerializerMethodField()
    nombre_municipio_residencial_laboral = serializers.SerializerMethodField()
    cod_departamento_residencial_laboral = serializers.SerializerMethodField()
    nombre_departamento_residencial_laboral = serializers.SerializerMethodField()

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
            'proveedor',
            'cod_municipio_expedicion_id',
            'nombre_municipio_expedicion',
            'cod_departamento_expedicion',
            'nombre_departamento_expedicion',
            'codigo_municipio_residencial_laboral',
            'nombre_municipio_residencial_laboral',
            'cod_departamento_residencial_laboral',
            'nombre_departamento_residencial_laboral',
        ]

    def get_nombres(self, obj):
        return f"{obj.primer_nombre} {obj.segundo_nombre}".strip() if obj.segundo_nombre else obj.primer_nombre

    def get_apellidos(self, obj):
        return f"{obj.primer_apellido} {obj.segundo_apellido}".strip() if obj.segundo_apellido else obj.primer_apellido

    def get_cod_municipio_expedicion_id(self, obj):
        return obj.cod_municipio_expedicion_id.cod_municipio if obj.cod_municipio_expedicion_id else None

    def get_nombre_municipio_expedicion(self, obj):
        return obj.cod_municipio_expedicion_id.nombre if obj.cod_municipio_expedicion_id else None

    def get_cod_departamento_expedicion(self, obj):
        if obj.cod_municipio_expedicion_id and obj.cod_municipio_expedicion_id.cod_departamento:
            return obj.cod_municipio_expedicion_id.cod_departamento.cod_departamento
        return None

    def get_nombre_departamento_expedicion(self, obj):
        if obj.cod_municipio_expedicion_id and obj.cod_municipio_expedicion_id.cod_departamento:
            return obj.cod_municipio_expedicion_id.cod_departamento.nombre
        return None

    def get_codigo_municipio_residencial_laboral(self, obj):
        municipio = obj.municipio_residencia if obj.tipo_persona == "N" else obj.cod_municipio_laboral_nal
        return municipio.cod_municipio if municipio else None

    def get_nombre_municipio_residencial_laboral(self, obj):
        municipio = obj.municipio_residencia if obj.tipo_persona == "N" else obj.cod_municipio_laboral_nal
        return municipio.nombre if municipio else None

    def get_cod_departamento_residencial_laboral(self, obj):
        municipio = obj.municipio_residencia if obj.tipo_persona == "N" else obj.cod_municipio_laboral_nal
        if municipio and municipio.cod_departamento:
            return municipio.cod_departamento.cod_departamento
        return None

    def get_nombre_departamento_residencial_laboral(self, obj):
        municipio = obj.municipio_residencia if obj.tipo_persona == "N" else obj.cod_municipio_laboral_nal
        if municipio and municipio.cod_departamento:
            return municipio.cod_departamento.nombre
        return None



class PorcentajesCobroSerializer(serializers.ModelSerializer):
    class Meta:
        model = PorcentajesCobro
        fields = '__all__'



class CargueSicexSerializer(serializers.ModelSerializer):
    class Meta:
        model = CargueSicex
        fields = '__all__'

