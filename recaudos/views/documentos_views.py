from datetime import datetime
import hashlib
from io import BytesIO
import uuid
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.models.recaudos_models import ConfiguracionConsecutivo
from recaudos.serializers.documentos_serializers import DocumentosGeneradosSerializer, PlantillasDocSerializerGet, ConfiguracionConsecutivoSerializer, PlantillasDocBusquedaAvanzadaSerializer, PlantillasDocCreateSerializer, PlantillasDocGetSeriallizer, PlantillasDocSerializer, PlantillasDocUpdateSerializer
from rest_framework.exceptions import ValidationError,NotFound,PermissionDenied
import os
from django.core.files.uploadedfile import InMemoryUploadedFile
from docxtpl import DocxTemplate
from jinja2 import Environment
from rest_framework.permissions import IsAuthenticated
import json

from recaudos.utils import Utils


class ConfiguracionConsecutivoView(APIView):
    queryset = ConfiguracionConsecutivo.objects.all()
    serializer_class = ConfiguracionConsecutivoSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        if not pk:
            configuracion_consecutivo = self.queryset.all()
            if not configuracion_consecutivo:
                raise NotFound("No existen registros.")
            serializador = self.serializer_class(configuracion_consecutivo, many=True)
        else:
            configuracion_consecutivo = self.queryset.filter(id_config_consecutivo=pk).first()
            if not configuracion_consecutivo:
                raise NotFound("No existe la configuración de consecutivo.")
            serializador = self.serializer_class(configuracion_consecutivo)

        return Response({'success': True, 'detail': 'Se encontraron los siguientes registros.', 'data': serializador.data}, status=status.HTTP_200_OK)
   
    def post(self, request):
        usuario = request.user.persona.id_persona
        data_in = request.data

        configuracion = self.queryset.filter(cod_tipo_cobro=data_in['cod_tipo_cobro'], anio_consecutivo=datetime.now().year).first()
        if configuracion:
            raise ValidationError("Ya existe una configuración con el tipo de documento seleccionado para este año.")

        data_in['id_persona_configura'] = usuario
        data_in['fecha_configuracion'] = datetime.now()
        data_in['consecutivo_actual'] = data_in['consecutivo_inicial'] - 1
        data_in['anio_consecutivo'] = datetime.now().year
        try:
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            instance = serializer.save()

            return Response({'success': True, 'detail': 'Se crearon los registros correctamente', 'data': {**serializer.data}}, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def patch(self, request, pk):
        data = request.data.copy()
        instance = self.queryset.filter(id_config_consecutivo=pk).first()
        if not instance:
            raise NotFound("No existe la configuración de consecutivo.")
        
        if not instance.consecutivo_actual +1 == instance.consecutivo_inicial:
            raise PermissionDenied("No se puede modificar la configuración de consecutivo porque ya se ha utilizado.")
        
        if 'consecutivo_inicial' in data:
            data['consecutivo_actual'] = data['consecutivo_inicial'] - 1
            
        
        serializer = self.serializer_class(instance, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "success": True,
            "detail": "Se actualizó el registro correctamente",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    

    def delete(self, request, pk):
        instance = self.queryset.filter(id_config_consecutivo=pk).first()
        if not instance:
            raise NotFound("No existe la configuración de consecutivo.")
        
        if not instance.consecutivo_actual +1 == instance.consecutivo_inicial:
            raise PermissionDenied("No se puede eliminar la configuración de consecutivo porque ya se ha utilizado.")
        
        serializer = self.serializer_class(instance)
        instance.delete()

        return Response({
            "success": True,
            "detail": "Se eliminó el registro correctamente",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

class PlantillasDocView(APIView):
    queryset = PlantillasDoc.objects.all()
    serializer_class = PlantillasDocCreateSerializer
    serializer_get_class = PlantillasDocSerializer
    permission_classes = [IsAuthenticated]
    def obtener_extension_archivo(self,archivo):
        _, extension = os.path.splitext(archivo.name)
        return extension
    
    def get(self,request):
        usuario = request.user.persona

        plantillas =  PlantillasDoc.objects.filter(activa=True)
        if not plantillas:
            raise NotFound("No existen registros.")
        serializador = self.serializer_get_class(plantillas,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)

    def post(self,request):
        usuario = request.user.persona.id_persona
        data_in = request.data.copy()
        data_in['id_persona_crea_plantilla'] = usuario
        data_in['fecha_creacion'] = datetime.now()
        extensiones = ['docx','doc']
       

        if not 'doc_plantilla' in data_in:
            raise ValidationError("No se ha proporcionado ningún archivo.")
        archivo = request.data.get('doc_plantilla')
                
        if not archivo:
            raise ValidationError("No se ha proporcionado ningún archivo.")

        #Validacion para tipos de archivo:
        nombre=archivo.name
            
        nombre_sin_extension, extension = os.path.splitext(nombre)
        extension_sin_punto = extension[1:] if extension.startswith('.') else extension
        if not extension_sin_punto and extension_sin_punto not in extensiones:
            raise ValidationError("No fue posible registrar el archivo")
            
        try:
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            instance=serializer.save()


            return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def delete(self, request, pk):
        instance = self.queryset.filter(id_plantilla_doc=pk).first()
        if not instance:
            raise NotFound("No existe registro.")
        serializer = self.serializer_class(instance)
        instance.delete()

        return Response({
            "success": True,
            "detail": "Se eliminó el registro correctamente",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        instance = self.queryset.filter(id_plantilla_doc=pk).first()
        if not instance:
            raise NotFound("No existe registro.")
        
        data_in = request.data.copy()
        data_in['id_persona_modifica_plantilla'] = request.user.persona.id_persona
        data_in['fecha_modificacion'] = datetime.now()
        
        if 'doc_plantilla' in data_in:
            archivo = request.data.get('doc_plantilla')
            if not archivo:
                raise ValidationError("No se ha proporcionado ningún archivo.")
            nombre=archivo.name
            
            nombre_sin_extension, extension = os.path.splitext(nombre)
            extension_sin_punto = extension[1:] if extension.startswith('.') else extension
            extensiones = ['docx','doc']
            if not extension_sin_punto and extension_sin_punto not in extensiones:
                raise ValidationError("No fue posible registrar el archivo")
            
        serializer = self.serializer_class(instance, data=data_in, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            "success": True,
            "detail": "Se actualizó el registro correctamente",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
        
     


class BusquedaAvanzadaPlantillas(generics.ListAPIView):
    serializer_class = PlantillasDocBusquedaAvanzadaSerializer
    queryset = PlantillasDoc.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get(self,request):
        filter={}
        usuario = request.user.persona

        for key, value in request.query_params.items():

            if key == 'nombre':
                if value !='':
                    filter['nombre__icontains'] = value
            if key =='descripcion':
                if value != '':
                    filter['descripcion__icontains'] = value                    
                
        filter['activa']=True

        plantilla = self.queryset.all().filter(**filter)
        serializador = self.serializer_class(plantilla,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
        
class BusquedaAvanzadaPlantillasAdmin(generics.ListAPIView):
    #serializer_class = PlantillasDocBusquedaAvanzadaDetalleSerializer
    serializer_class = PlantillasDocBusquedaAvanzadaSerializer
    queryset = PlantillasDoc.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get(self,request):
        filter={}
        
        for key, value in request.query_params.items():

            if key == 'nombre':
                if value !='':
                    filter['nombre__icontains'] = value
            if key =='descripcion':
                if value != '':
                    filter['descripcion__icontains'] = value               
                
        
        plantilla = self.queryset.all().filter(**filter)
        serializador = self.serializer_class(plantilla,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
    

class PlantillasDocGetById(generics.ListAPIView):
    serializer_class = PlantillasDocGetSeriallizer
    queryset = PlantillasDoc.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get(self,request,pk):
        
                
        plantilla = self.queryset.all().filter(id_plantilla_doc=pk)

        if not plantilla:
            raise NotFound("No existe registro.")
        serializador = self.serializer_class(plantilla,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
        

class PlantillasDocGetDetalleById(generics.ListAPIView):
    
    serializer_class = PlantillasDocSerializer
    queryset = PlantillasDoc.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get(self,request,pk):   
        plantilla = self.queryset.all().filter(id_plantilla_doc=pk).first()

        if not plantilla:
            raise NotFound("No existe registro.")
        
        serializador = self.serializer_class(plantilla).data
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador},status=status.HTTP_200_OK)
        

class PlantillasDocGet(generics.ListAPIView):
    serializer_class = PlantillasDocSerializerGet
    permission_classes = [IsAuthenticated]
    
    def get(self,request):
        usuario = request.user.persona

        plantillas =  PlantillasDoc.objects.filter(activa=True)
        if not plantillas:
            raise NotFound("No existen registros.")
        serializador = self.serializer_class(plantillas,many=True, context={'usuario':usuario})
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
    
    

class GeneradorDocumentosView(APIView):
    serializer_class = DocumentosGeneradosSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        content_type = request.content_type
        if content_type == 'application/json':
            variable = request.data.get('variable')
            match variable:
                case 'B':
                    serializer = self.borrador(request)
                    return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
                case 'A':
                    serializer = self.actualizar_documento(request)
                    return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
                case 'C':
                    pass


        elif content_type.startswith('multipart/form-data'):
            serializer = self.cargar_documento(request)
            return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
        else:
            return Response(
                {'error': 'Tipo de contenido no soportado.'},
                status=status.HTTP_400_BAD_REQUEST
            )



    def document_to_inmemory_uploadedfile(self,doc, new_filename):
        # Guardar el documento en un búfer de memoria
        buffer = BytesIO()
        doc.save(buffer)
        
        # Crear un objeto InMemoryUploadedFile
        file = InMemoryUploadedFile(
            buffer,  # El búfer de memoria que contiene los datos
            None,    # El campo de archivo (no es relevante en este contexto)
            new_filename,  # El nombre del archivo
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # El tipo MIME del archivo
            buffer.tell(),  # El tamaño del archivo en bytes
            None     # El conjunto de caracteres (no es relevante en este contexto)
        )
        
        return file
    
    def get_consecutivo(self, configuracion_consecutivo):
        if configuracion_consecutivo:
            configuracion_consecutivo.consecutivo_actual += 1
            configuracion_consecutivo.fecha_consecutivo_actual = datetime.now()
            configuracion_consecutivo.save()
            consecutivo = configuracion_consecutivo.prefijo_consecutivo + configuracion_consecutivo.anio_consecutivo + str(configuracion_consecutivo.consecutivo_actual).zfill(configuracion_consecutivo.cantidad_digitos)
            return consecutivo, configuracion_consecutivo.fecha_consecutivo_actual
        else:
            raise ValidationError("No existe la configuración de consecutivo.")

    def generar_documento(self, plantilla, payload):
        try:
            plantilla = get_object_or_404(PlantillasDoc, id_plantilla_doc=plantilla)
            if Utils.archivo_existe_en_s3(plantilla.doc_plantilla.name):               
                doc = DocxTemplate(plantilla.doc_plantilla)
                doc.pre_processing()
                doc.render(payload)

                file_uuid = uuid.uuid4()

                extension = os.path.splitext(plantilla.doc_plantilla.name)[1]
                new_filename = f"{file_uuid}{extension}"
                archivo = self.document_to_inmemory_uploadedfile(doc, new_filename)
                return archivo
            else:
                raise ValidationError('La plantilla no tiene un archivo digital asociado.')
        except ValidationError as e:
            error_message = {'error': e.detail}
            print(error_message)
            raise ValidationError(e.detail)

    def borrador(self, request):
        usuario = request.user.persona.id_persona
        data_in = request.data.copy()
        data_in['id_persona_genera'] = usuario

        documento = self.generar_documento(data_in['id_plantilla_doc'], data_in['variables'])
        data_in['documento_generado'] = documento
        
        try:
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            instance=serializer.save()

            return serializer
        except ValidationError as e:
            raise ValidationError(e.detail)
        

    def actualizar_documento(self, request):
        usuario = request.user.persona.id_persona
        data_in = request.data.copy()

        documento = DocumentosGenerados.objects.filter(id_documento_generado=data_in['id_documento_generado']).first()
        data_in['documento_generado'] = documento

        if 'consecutivo' in data_in:    
            if documento.id_plantilla_doc.id_config_consecutivo:
                consecutivo, fecha_consecutivo = self.get_consecutivo(documento.id_plantilla_doc.id_config_consecutivo)
                data_in['variables']['consecutivo'] = consecutivo
                data_in['variables']['fecha_consecutivo'] = fecha_consecutivo
            else:
                raise ValidationError("No existe la configuración de consecutivo.")
        
        try:
            if Utils.archivo_existe_en_s3(documento.documento_generado.name):               
                doc = DocxTemplate(documento.documento_generado)
                doc.pre_processing()

                if data_in['variables']:
                    if documento.variables:
                        documento.variables.update(data_in['variables'])
                    else:
                        documento.variables = data_in['variables']

                    doc.render(data_in['variables'])
                    archivo = self.document_to_inmemory_uploadedfile(doc, documento.documento_generado.name)
                    documento.documento_generado = archivo
                    documento.save()

                serializer = self.serializer_class(documento)
                return serializer
            else:
                raise ValidationError('La plantilla no tiene un archivo digital asociado.')

        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def cargar_documento(self, request):
        usuario = request.user.persona.id_persona
        data_in = request.data.copy()
        documento = request.FILES.get('documento_generado')
        data_in['id_persona_genera'] = usuario
        data_in['documento_generado'] = documento
        data_in['cargado'] = True
        
        try:
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            instance=serializer.save()

            return serializer
        except ValidationError as e:
            raise ValidationError(e.detail)


