from datetime import datetime
from rest_framework import generics
from seguridad.serializers.alertas_serializers import BandejaAlertaPersonaGetSerializer, AlertasBandejaAlertaPersonaSerializer, ConfiguracionClaseAlertaGetSerializer
from seguridad.models.alertas_models import AlertasProgramadas, BandejaAlertaPersona, AlertasBandejaAlertaPersona, ConfiguracionClaseAlerta
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError, NotFound, PermissionDenied
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from seguridad.utils import Util

class BandejaAlertaPersonaGetByPersona(generics.ListAPIView):
    serializer_class = BandejaAlertaPersonaGetSerializer
    permission_classes = [IsAuthenticated]
    
    def get(self,request):
        id_persona = request.user.persona.id_persona
        bandeja = BandejaAlertaPersona.objects.filter(id_persona=id_persona).first()

        if not bandeja:
            raise NotFound("La persona no tiene bandeja de alertas porfavor comunicarse con un administrador.")
        
        serializer = self.serializer_class(bandeja)
        return Response({'success':True,'detail':"Se encontron los siguientes  registros.",'data':serializer.data},status=status.HTTP_200_OK)


class AlertasBandejaAlertaPersonaGetByBandeja(generics.ListAPIView):
    serializer_class = AlertasBandejaAlertaPersonaSerializer
    permission_classes = [IsAuthenticated]
    
    def get(self,request, id_bandeja):        
        leidos = request.query_params.get('leidos', None)
        alertas = AlertasBandejaAlertaPersona.objects.filter(id_bandeja_alerta_persona=id_bandeja)

        if leidos:
            alertas = alertas.filter(leido=leidos)

        serializer = self.serializer_class(alertas, many=True)
        return Response({'success':True,'detail':"Se encontron los siguientes  registros.",'data':serializer.data},status=status.HTTP_200_OK)
    

class ConfiguracionClaseAlerta(generics.GenericAPIView):
    serializer_class = ConfiguracionClaseAlertaGetSerializer
    permission_classes = [IsAuthenticated]
    
    def get(self, request): 
        alerta = ConfiguracionClaseAlerta.objects.all()
        if not alerta:
            raise NotFound("No se encontraron configuraciones de clase de alerta.")
        
        serializer = self.serializer_class(alerta,many=True)
        return Response({'success':True,'detail':"Se encontron los siguientes  registros.",'data':serializer.data},status=status.HTTP_200_OK)
    
    def put(self, request, pk):
        instance = ConfiguracionClaseAlerta.objects.filter(cod_clase_alerta=pk).first()
        data_in=request.data
        # Verificar si la instancia existe
        if not instance:
            return Response({'detail': 'La configuración de clase de alerta no existe.'}, status=status.HTTP_404_NOT_FOUND)
        cant_dias_previas = instance.cant_dias_previas
        frecuencia_previas = instance.frecuencia_previas
        cant_dias_post = instance.cant_dias_post
        frecuencia_post = instance.frecuencia_post

        if 'cant_dias_previas' in data_in and data_in['cant_dias_previas']:
            cant_dias_previas = data_in['cant_dias_previas']

        if 'frecuencia_previas' in data_in and data_in['frecuencia_previas']:
            frecuencia_previas = data_in['frecuencia_previas']

        if 'cant_dias_post' in data_in and data_in['cant_dias_post']:
            cant_dias_post = data_in['cant_dias_post']

        if 'frecuencia_post' in data_in and data_in['frecuencia_post']:
            frecuencia_post = data_in['frecuencia_post']

        if frecuencia_previas and cant_dias_previas and frecuencia_previas >= cant_dias_previas:
            raise ValidationError("La frecuencia previa debe ser menor que la cantidad de días previos")

        if frecuencia_post and cant_dias_post and frecuencia_post >= cant_dias_post:
            raise ValidationError("La frecuencia posterior debe ser menor que la cantidad de días posteriores")

        try:                
            serializer = self.serializer_class(instance, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            instance=serializer.save()

            cambios={       
                "requiere_envio_email": instance.envios_email,
                "nivel_prioridad": instance.nivel_prioridad,
                "activa": instance.activa
            }
                
            alertas_programadas=AlertasProgramadas.objects.filter(cod_clase_alerta=instance.cod_clase_alerta)
            print(instance.cod_clase_alerta)
           
            for alerta_programada in alertas_programadas:
                print(alerta_programada.id_alerta_programada)
                response_alerta_programada = Util.actualizar_alerta_programada(cambios, alerta_programada.id_alerta_programada)
                if not response_alerta_programada:
                    return response_alerta_programada
                print(response_alerta_programada.data)

        except ValidationError as e:       
            raise ValidationError(e.detail)


        return Response({'success': True, 'detail': 'Se actualizó la configuración de clase de alerta correctamente.', 'data': serializer.data}, status=status.HTTP_200_OK)

