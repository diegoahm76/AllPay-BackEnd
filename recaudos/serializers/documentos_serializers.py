from rest_framework import serializers
from docxtpl import DocxTemplate
from recaudos.models.documento_models import PlantillasDoc
from recaudos.models.recaudos_models import ConfiguracionConsecutivo
import os

from seguridad.utils import Util



class ConfiguracionConsecutivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfiguracionConsecutivo
        fields = '__all__'

class  PlantillasDocCreateSerializer(serializers.ModelSerializer):
    ruta_documento = serializers.SerializerMethodField()

    class Meta:
        model =  PlantillasDoc
        fields = '__all__'

    def get_ruta_documento(self, obj):
         return Util.obtener_archivos(obj.doc_plantilla.name) if len(obj.doc_plantilla.name) > 0 else None

class PlantillasDocBusquedaAvanzadaSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()
    class Meta:
        model = PlantillasDoc
        
        fields = ['id_plantilla_doc',
                'nombre',
                'descripcion',
                'observacion',
                'activa',
                'fecha_creacion',
                'nombre_completo',
                'id_persona_crea_plantilla','archivos_digitales']
    def get_nombre_completo(self, obj):
                nombre_completo_responsable = None
                nombre_list = [obj.id_persona_crea_plantilla.primer_nombre, obj.id_persona_crea_plantilla.segundo_nombre,
                                obj.id_persona_crea_plantilla.primer_apellido, obj.id_persona_crea_plantilla.segundo_apellido]
                nombre_completo_responsable = ' '.join(item for item in nombre_list if item is not None)
                nombre_completo_responsable = nombre_completo_responsable if nombre_completo_responsable != "" else None
                return nombre_completo_responsable
        
class  PlantillasDocBusquedaAvanzadaDetalleSerializer(serializers.ModelSerializer):
    ruta=serializers.ReadOnlyField(source='id_archivo_digital.ruta_archivo',default=None)
    extension=serializers.ReadOnlyField(source='id_archivo_digital.formato',default=None)
    class Meta:
        model =  PlantillasDoc
        fields = ['id_plantilla_doc','nombre','fecha_creacion','ruta','extension','activa']


class  PlantillasDocGetSeriallizer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField()
    class Meta:
        model =  PlantillasDoc
        fields = '__all__'

    def get_nombre_completo(self, obj):
            nombre_completo_responsable = None
            nombre_list = [obj.id_persona_crea_plantilla.primer_nombre, obj.id_persona_crea_plantilla.segundo_nombre,
                            obj.id_persona_crea_plantilla.primer_apellido, obj.id_persona_crea_plantilla.segundo_apellido]
            nombre_completo_responsable = ' '.join(item for item in nombre_list if item is not None)
            nombre_completo_responsable = nombre_completo_responsable if nombre_completo_responsable != "" else None
            return nombre_completo_responsable


class  PlantillasDocUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model =  PlantillasDoc
        fields = '__all__'




class PlantillasDocSerializer(serializers.ModelSerializer):
    doc_plantilla = serializers.SerializerMethodField()
    class Meta:
        model = PlantillasDoc
        fields = '__all__'

    def get_doc_plantilla(self, obj):
        return Util.obtener_archivos(obj.doc_plantilla.name) if len(obj.doc_plantilla.name) > 0 else None



class PlantillasDocSerializerGet(serializers.ModelSerializer):
    variables = serializers.SerializerMethodField()
    class Meta:
        model = PlantillasDoc
        fields = '__all__'
        
    def get_variables(self, obj):
        ruta_archivo = obj.id_archivo_digital.ruta_archivo.path if obj.id_archivo_digital else None
        if ruta_archivo and os.path.exists(ruta_archivo):
            doc = DocxTemplate(ruta_archivo)
            variables = doc.get_undeclared_template_variables()
            return variables
        else:
            return None