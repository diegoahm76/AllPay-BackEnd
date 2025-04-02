from datetime import datetime
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response
from recaudos.models.documento_models import PlantillasDoc
from recaudos.models.recaudos_models import ConfiguracionConsecutivo
from recaudos.serializers.documentos_serializers import PlantillasDocSerializerGet, ConfiguracionConsecutivoSerializer, PlantillasDocBusquedaAvanzadaSerializer, PlantillasDocCreateSerializer, PlantillasDocGetSeriallizer, PlantillasDocSerializer, PlantillasDocUpdateSerializer
from rest_framework.exceptions import ValidationError,NotFound,PermissionDenied
import os
from rest_framework.permissions import IsAuthenticated
import json


class ConfiguracionConsecutivoView(APIView):
    queryset = ConfiguracionConsecutivo.objects.all()
    serializer_class = ConfiguracionConsecutivoSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        configuracion_consecutivo = self.queryset.all()
        if not configuracion_consecutivo:
            raise NotFound("No existen registros.")
        serializador = self.serializer_class(configuracion_consecutivo, many=True)

        return Response({'success': True, 'detail': 'Se encontraron los siguientes registros.', 'data': serializador.data}, status=status.HTTP_200_OK)
    
    def get(self, request, pk):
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
        instance = self.queryset.filter(id_config_consecutivo=pk).first()
        if not instance:
            raise NotFound("No existe la configuración de consecutivo.")
        
        if not instance.consecutivo_actual +1 == instance.consecutivo_inicial:
            raise PermissionDenied("No se puede modificar la configuración de consecutivo porque ya se ha utilizado.")
        
        serializer = self.serializer_class(instance, data=request.data, partial=True)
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

        data = [unidad for unidad in serializador.data if unidad['accesos_unidades_organizacionales'] and unidad['variables'] != None]
        
        return Response({'success':True,'detail':'Se encontraron los siguientes registros.','data':data},status=status.HTTP_200_OK)
    
    




class GeneradorDocumentosView(APIView):
    serializer_class = PlantillasDocSerializerGet
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user.persona

        plantillas = PlantillasDoc.objects.filter(activa=True)
        if not plantillas:
            raise NotFound("No existen registros.")
        serializador = self.serializer_class(plantillas, many=True, context={'usuario': usuario})

        data = [unidad for unidad in serializador.data if unidad['accesos_unidades_organizacionales'] and unidad['variables'] != None]

        return Response({'success': True, 'detail': 'Se encontraron los siguientes registros.', 'data': data}, status=status.HTTP_200_OK)



