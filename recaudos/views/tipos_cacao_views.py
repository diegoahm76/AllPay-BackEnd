import json
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from recaudos.models.recaudos_models import FacturaUnica, TiposCacao
from recaudos.serializers.tipos_cacao_serializers import FacturaUnicaSerializer, TiposCacaoSerializer
from seguridad.utils import Util


class TiposCacaoGetCreateView(generics.CreateAPIView):
    serializer_class = TiposCacaoSerializer
    permission_classes = [IsAuthenticated]
    
    #Obtener tipo de cacao
    def get(self, request):
        queryset = TiposCacao.objects.all()

        if queryset.exists():  
            serializer = self.serializer_class(queryset, many=True)
            return Response({
                'success': True,
                'detail': 'Se encontraron los siguientes tipos de cacao',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'detail': 'No se encontraron tipos de cacao',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

    #Crear tipo de cacao
    def post(self, request, *args, **kwargs):
        tipo_cacao_data = request.data.copy()

        # Verificar que el usuario tiene una persona asociada
        if not hasattr(request.user, 'persona') or request.user.persona is None:
            return Response({'success': False, 'detail': 'El usuario no tiene una persona asociada'}, status=status.HTTP_400_BAD_REQUEST)

        # Asignar la persona logueada automáticamente
        tipo_cacao_data['id_persona_crea'] = request.user.persona.id_persona

        # Validar si el tipo de cacao ya existe (sin distinguir mayúsculas/minúsculas)
        if TiposCacao.objects.filter(nombre__iexact=tipo_cacao_data['nombre']).exists():
            return Response({'success': False, 'detail': 'El tipo de cacao ya existe'}, status=status.HTTP_400_BAD_REQUEST)

        # Guardar el tipo de cacao
        serializer = self.serializer_class(data=tipo_cacao_data)
        serializer.is_valid(raise_exception=True)
        tipo_cacao = serializer.save()

        # Actualizar estado de `item_ya_usado` si es necesario
        if tipo_cacao_data.get('item_ya_usado'):
            TiposCacao.objects.filter(id_tipo_cacao=tipo_cacao.id_tipo_cacao).update(item_ya_usado=True)

        # # Auditoría (Descomentarlo si es necesario)
        # usuario = request.user.id_usuario
        # descripcion = {
        #     "Mensaje": "Se crea un nuevo tipo de cacao",
        #     "Nombre": str(tipo_cacao.nombre),
        #     "Activo": tipo_cacao.activo
        # }
        # direccion = Util.get_client_ip(request)
        # valores_actualizados = {
        #     "create": {
        #         "Nuevo": {
        #             "Nombre": str(tipo_cacao.nombre),
        #             "Activo": tipo_cacao.activo
        #         }
        #     }
        # }

        # auditoria_data = {
        #     "id_usuario": usuario,
        #     "id_modulo": 2,  # pediente
        #     "cod_permiso": "CR",
        #     "subsistema": 'RECA',  # pediente
        #     "dirip": direccion,
        #     "descripcion": json.dumps(descripcion),
        #     "valores_actualizados": json.dumps(valores_actualizados)
        # }
        # Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Tipo de cacao creado correctamente',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)
    

class UpdateDeleteTiposCacao(generics.GenericAPIView):
    serializer_class = TiposCacaoSerializer
    permission_classes = [IsAuthenticated]

    #Eliminar tipo de cacao
    def delete(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao)

        tipo_cacao.delete()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao eliminado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    

    #Actualizar tipo de cacao
    def put(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    


#Registro de compras de cacao

class FacturaUnicaGetCreateView(generics.CreateAPIView):
    serializer_class = FacturaUnicaSerializer
    permission_classes = [IsAuthenticated]

    # Obtener lista de facturas
    def get(self, request):
        queryset = FacturaUnica.objects.all()

        if queryset.exists():  
            serializer = self.serializer_class(queryset, many=True)
            return Response({
                'success': True,
                'detail': 'Facturas encontradas',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'detail': 'No se encontraron facturas',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

    # Crear nueva factura
    def post(self, request, *args, **kwargs):
        factura_data = request.data.copy()

        # Validar que el usuario tiene una persona asociada
        if not hasattr(request.user, 'persona') or request.user.persona is None:
            return Response({'success': False, 'detail': 'El usuario no tiene una persona asociada'}, status=status.HTTP_400_BAD_REQUEST)

        # Asignar la persona logueada automáticamente
        factura_data['id_persona_crea'] = request.user.persona.id_persona

        # Validar si ya existe una factura con el mismo número
        if FacturaUnica.objects.filter(nro_factura_unica=factura_data['nro_factura_unica']).exists():
            return Response({'success': False, 'detail': 'El número de factura ya existe'}, status=status.HTTP_400_BAD_REQUEST)

        # Guardar la factura
        serializer = self.serializer_class(data=factura_data)
        serializer.is_valid(raise_exception=True)
        factura = serializer.save()

        return Response({
            'success': True,
            'detail': 'Factura creada correctamente',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)