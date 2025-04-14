import base64
from datetime import datetime
from docx.shared import Mm
import hashlib
from io import BytesIO
import subprocess
import tempfile
import uuid
import boto3
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from recaudos.models.documento_models import AsignacionDocs, DocumentosGenerados, PlantillasDoc
from recaudos.models.recaudos_models import ConfiguracionConsecutivo
from recaudos.serializers.documentos_serializers import AsignacionDocsCreateSerializer, AsignacionDocsSerializer, DocumentosGeneradosSerializer, PlantillasDocSerializerGet, ConfiguracionConsecutivoSerializer, PlantillasDocBusquedaAvanzadaSerializer, PlantillasDocCreateSerializer, PlantillasDocGetSeriallizer, PlantillasDocSerializer, PlantillasDocUpdateSerializer
from rest_framework.exceptions import ValidationError,NotFound,PermissionDenied
import os
from django.core.files.uploadedfile import InMemoryUploadedFile
from docxtpl import DocxTemplate, InlineImage
from jinja2 import Environment
from rest_framework.permissions import IsAuthenticated
import json

from recaudos.utils import Utils
from seguridad.models.transversal_models import Personas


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
            serializer.save()

            return Response({'success': True, 'detail': 'Se crearon los registros correctamente', 'data': {**serializer.data}}, status=status.HTTP_201_CREATED)
        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def patch(self, request, pk):
        data = request.data.copy()
        instance = self.queryset.filter(id_config_consecutivo=pk).first()
        if not instance:
            raise NotFound("No existe la configuración de consecutivo.")
        
        if instance.consecutivo_actual +1 != instance.consecutivo_inicial:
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
        
        if instance.consecutivo_actual +1 != instance.consecutivo_inicial:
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
       

        if 'doc_plantilla' not in data_in:
            raise ValidationError("No se ha proporcionado ningún archivo.")
        archivo = request.data.get('doc_plantilla')
                
        if not archivo:
            raise ValidationError("No se ha proporcionado ningún archivo.")

        #Validacion para tipos de archivo:
        nombre=archivo.name
            
        _, extension = os.path.splitext(nombre)
        extension_sin_punto = extension[1:] if extension.startswith('.') else extension
        if not extension_sin_punto and extension_sin_punto not in extensiones:
            raise ValidationError("Solo se pueden agregar archivos word con extensión .docx o .doc")
            
        try:
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            serializer.save()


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
            
            _, extension = os.path.splitext(nombre)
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
        filters={}

        for key, value in request.query_params.items():
            if value !='':
                if key == 'nombre':
                        filters['nombre__icontains'] = value
                if key =='descripcion':
                        filters['descripcion__icontains'] = value                    
                
        filters['activa']=True

        plantilla = self.queryset.all().filter(**filters)
        serializador = self.serializer_class(plantilla,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
        
class BusquedaAvanzadaPlantillasAdmin(generics.ListAPIView):
    serializer_class = PlantillasDocBusquedaAvanzadaSerializer
    queryset = PlantillasDoc.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get(self,request):
        filters={}
        
        for key, value in request.query_params.items():

            if value !='':
                if key == 'nombre':
                        filters['nombre__icontains'] = value
                if key =='descripcion':
                        filters['descripcion__icontains'] = value               
                
        
        plantilla = self.queryset.all().filter(**filters)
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
        plantillas =  PlantillasDoc.objects.filter(activa=True)
        if not plantillas:
            raise NotFound("No existen registros.")
        serializador = self.serializer_class(plantillas,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
    


class ConvertWordToPdfView(APIView):
    def post(self, request):
        documento_generado = request.data.get('documento_generado')
        documento = DocumentosGenerados.objects.filter(id_documento_generado=documento_generado).first()
        s3_word_path = documento.documento_generado.name
        # Command to convert Word to PDF using LibreOffice
        #Para Windows
        #ruta_output = r'{}{}{}{}{}{}{}{}{}'.format(MEDIA_ROOT, os.sep, 'home', os.sep, 'BIA', os.sep, 'Otros', os.sep, 'Documentos')

        temp_dir = tempfile.mkdtemp()
        local_word_path = os.path.join(temp_dir, f"documento_{uuid.uuid4()}.docx")
        local_pdf_path = os.path.join(temp_dir, f"documento_{uuid.uuid4()}.pdf")
        
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        
        try:
            # 1. Descargar archivo de S3
            s3_client.download_file(
                settings.AWS_STORAGE_BUCKET_NAME,
                s3_word_path,
                local_word_path
            )
            
            # 2. Convertir a PDF
            #command = ['libreoffice', '--headless', '--convert-to', 'pdf:writer_pdf_Export', '--outdir', temp_dir, local_word_path]
            command = ['C:\Program Files\LibreOffice\program\soffice.bin', '--headless', '--convert-to', 'pdf:writer_pdf_Export', '--outdir', temp_dir, local_word_path]
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            if result.returncode != 0:
                raise Exception(f'Error al convertir Word a PDF: {result.stderr.decode("utf-8")}')
            
            # Obtener ruta al PDF generado (LibreOffice mantiene el nombre base del archivo)
            pdf_filename = os.path.splitext(os.path.basename(local_word_path))[0] + '.pdf'
            local_pdf_path = os.path.join(temp_dir, pdf_filename)
            
            # 3. Subir PDF a S3
            s3_pdf_path = f"documentos_pdf/{uuid.uuid4()}.pdf"
            s3_client.upload_file(
                local_pdf_path,
                settings.AWS_STORAGE_BUCKET_NAME,
                s3_pdf_path
            )
            
            # 4. Actualizar referencia en la base de datos
            #documento = DocumentosGenerados.objects.filter(id_documento_generado=documento_generado).first()
            documento.documento_generado = s3_pdf_path
            documento.save()
            
            return s3_pdf_path
        
        except Exception as e:
            raise ValidationError(f'Error en el proceso de conversión: {str(e)}')
        
        finally:
            # Limpiar archivos temporales
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
    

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

    def convert_word_to_pdf(self, s3_word_path, documento_generado):
        # Command to convert Word to PDF using LibreOffice
        #Para Windows
        #ruta_output = r'{}{}{}{}{}{}{}{}{}'.format(MEDIA_ROOT, os.sep, 'home', os.sep, 'BIA', os.sep, 'Otros', os.sep, 'Documentos')

        temp_dir = tempfile.mkdtemp()
        local_word_path = os.path.join(temp_dir, f"documento_{uuid.uuid4()}.docx")
        local_pdf_path = os.path.join(temp_dir, f"documento_{uuid.uuid4()}.pdf")
        
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME
        )
        
        try:
            # 1. Descargar archivo de S3
            s3_client.download_file(
                settings.AWS_STORAGE_BUCKET_NAME,
                s3_word_path,
                local_word_path
            )
            
            # 2. Convertir a PDF
            command = ['libreoffice', '--headless', '--convert-to', 'pdf', '--outdir', temp_dir, local_word_path]
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            if result.returncode != 0:
                raise Exception(f'Error al convertir Word a PDF: {result.stderr.decode("utf-8")}')
            
            # Obtener ruta al PDF generado (LibreOffice mantiene el nombre base del archivo)
            pdf_filename = os.path.splitext(os.path.basename(local_word_path))[0] + '.pdf'
            local_pdf_path = os.path.join(temp_dir, pdf_filename)
            
            # 3. Subir PDF a S3
            s3_pdf_path = f"documentos_pdf/{uuid.uuid4()}.pdf"
            s3_client.upload_file(
                local_pdf_path,
                settings.AWS_STORAGE_BUCKET_NAME,
                s3_pdf_path
            )
            
            # 4. Actualizar referencia en la base de datos
            documento = DocumentosGenerados.objects.filter(id_documento_generado=documento_generado).first()
            documento.documento_generado = s3_pdf_path
            documento.save()
            
            return s3_pdf_path
        
        except Exception as e:
            raise ValidationError(f'Error en el proceso de conversión: {str(e)}')
        
        finally:
            # Limpiar archivos temporales
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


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
            consecutivo = configuracion_consecutivo.prefijo_consecutivo + str(configuracion_consecutivo.anio_consecutivo) + str(configuracion_consecutivo.consecutivo_actual).zfill(configuracion_consecutivo.cantidad_digitos)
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
            serializer.save()

            return serializer
        except ValidationError as e:
            raise ValidationError(e.detail)
        

    def actualizar_documento(self, request, persona_firma=None):
        data_in = request.data.copy()

        documento = DocumentosGenerados.objects.filter(id_documento_generado=data_in['id_documento_generado']).first()
        data_in['documento_generado'] = documento

        if 'consecutivo' in data_in:    
            if documento.id_plantilla_doc.id_config_consecutivo:
                consecutivo, fecha_consecutivo = self.get_consecutivo(documento.id_plantilla_doc.id_config_consecutivo)
                data_in['variables']['consecutivo'] = consecutivo
                data_in['variables']['fecha_consecutivo'] = fecha_consecutivo.strftime('%Y-%m-%d %H:%M:%S')
                documento.consecutivo = consecutivo
            else:
                raise ValidationError("No existe la configuración de consecutivo.")
        
        try:
            if Utils.archivo_existe_en_s3(documento.documento_generado.name):               
                doc = DocxTemplate(documento.documento_generado)
                doc.pre_processing()

                if data_in['variables']:
                    if persona_firma:
                        print("esta la firma")
                        firma = data_in['variables'].get(persona_firma)
                        img_decoded = base64.b64decode(firma)
                        image = BytesIO(img_decoded)
                        data_in['variables'][persona_firma] = InlineImage(doc, image, width=Mm(20))

                        doc.render(data_in['variables'])
                        archivo = self.document_to_inmemory_uploadedfile(doc, documento.documento_generado.name)
                        documento.documento_generado = archivo
                    else:
                        print("no esta la firma")
                        if documento.variables:
                            documento.variables.update(data_in['variables'])
                        else:
                            documento.variables = data_in['variables']

                    print(type(documento.variables))
                print(type(data_in['variables'].get(persona_firma)))
                documento.variables = {}

                documento.save()
                print(type(documento.variables.get(persona_firma)))
                serializer = self.serializer_class(documento)
                print(type(documento.variables.get(persona_firma))) 
                #print(serializer.data)
                print("sdsadasd")
                return serializer
            else:
                raise ValidationError('La plantilla no tiene un archivo digital asociado.')

        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def cargar_documento(self, request):
        usuario = request.user.persona.id_persona
        data_in = request.data.copy()
        documento_enviado = request.FILES.get('documento_generado')

        if 'id_documento_generado' in data_in:
            documento = DocumentosGenerados.objects.filter(id_documento_generado=data_in['id_documento_generado']).first()
            if not documento:
                raise NotFound("No existe el documento generado.")
            
            documento.documento_generado.delete()
            documento.documento_generado = documento_enviado
            documento.cargado = True
            documento.save()
            serializer = self.serializer_class(documento) 
            return serializer

        else:
            data_in['id_persona_genera'] = usuario
            data_in['documento_generado'] = documento_enviado
            data_in['cargado'] = True
        
            serializer = self.serializer_class(data=data_in)
            serializer.is_valid(raise_exception=True)
            serializer.save()

            return serializer





class AsignacionDocsView(generics.GenericAPIView):
    serializer_class = AsignacionDocsSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data_in = request.data.copy()
        usuario = request.user.persona.id_persona
        data_in['id_persona_asigna'] = usuario
        data_in['fecha_asignacion'] = datetime.now()

        asignacion_doc = AsignacionDocs.objects.filter(id_documento_generado=data_in['id_documento_generado'], id_persona_asignada=data_in['id_persona_asignada']).first()
        if asignacion_doc:
            raise ValidationError("Ya existe una asignación para este documento y esta persona.")
        
        try:
            serializer = AsignacionDocsCreateSerializer(data=data_in)
            serializer.is_valid(raise_exception=True)
            serializer.save()

            return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
        except ValidationError as e:
            raise ValidationError(e.detail)
        
    def get(self, request):
        usuario = request.user.persona.id_persona
        asignacion = AsignacionDocs.objects.filter(id_persona_asignada=usuario).all()
        if not asignacion:
            raise NotFound("No existen registros.")
        serializador = self.serializer_class(asignacion,many=True)
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':serializador.data},status=status.HTTP_200_OK)
    
    def delete(self, request, pk):
        instance = AsignacionDocs.objects.filter(id_asignacion_doc=pk).first()
        if not instance:
            raise NotFound("No existe registro.")
        
        if instance.cod_estado_asignacion:
            raise PermissionDenied("No se puede eliminar la asignación porque ya tiene un estado definido.")
        
        serializer = self.serializer_class(instance)
        instance.delete()

        return Response({
            "success": True,
            "detail": "Se eliminó el registro correctamente",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    


class AceptarRechazarAsignacionView(generics.GenericAPIView):
    serializer_class = AsignacionDocsSerializer
    permission_classes = [IsAuthenticated]

    def put(self, request):
        data_in = request.data.copy()
        data_in['fecha_eleccion_estado'] = datetime.now()

        asignacion_doc = AsignacionDocs.objects.filter(id_asignacion_doc=data_in['id_asignacion_doc']).first()
        if not asignacion_doc:
            raise NotFound("No existe la asignación.")
        
        if asignacion_doc.cod_estado_asignacion:
            raise PermissionDenied("No se puede modificar la asignación porque ya tiene un estado definido.")
        
        try:
            serializer = self.serializer_class(asignacion_doc, data=data_in, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()

            return Response({'success':True,'detail':'Se crearon los registros correctamente','data':{**serializer.data}},status=status.HTTP_201_CREATED)
        except ValidationError as e:
            raise ValidationError(e.detail)