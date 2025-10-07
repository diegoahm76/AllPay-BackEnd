from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Q

from recaudos.models.recaudos_models import Siesa
from recaudos.serializers.siesa_serializers import (
    SiesaSerializer,
    SiesaCreateSerializer,
    SiesaUpdateSerializer,
    SiesaListSerializer
)


class SiesaListCreateView(generics.ListCreateAPIView):
    """
    Vista para listar y crear registros de Siesa
    
    GET: Lista todos los registros de Siesa con paginación y filtros
    POST: Crea un nuevo registro de Siesa
    """
    queryset = Siesa.objects.all().order_by('id')
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """
        Filtrar registros según parámetros de búsqueda
        """
        queryset = super().get_queryset()
        
        # Filtros
        descripcion = self.request.query_params.get('descripcion', None)
        auxiliar = self.request.query_params.get('auxiliar', None)
        compania = self.request.query_params.get('compania', None)
        centro = self.request.query_params.get('centro', None)
        unidad = self.request.query_params.get('unidad', None)
        sucursal = self.request.query_params.get('sucursal', None)
        
        # Búsqueda general
        search = self.request.query_params.get('search', None)
        
        if descripcion:
            queryset = queryset.filter(descripcion__icontains=descripcion)
        
        if auxiliar:
            queryset = queryset.filter(auxiliar__icontains=auxiliar)
            
        if compania:
            queryset = queryset.filter(compania__icontains=compania)
            
        if centro:
            queryset = queryset.filter(centro__icontains=centro)
            
        if unidad:
            queryset = queryset.filter(unidad__icontains=unidad)
            
        if sucursal:
            queryset = queryset.filter(sucursal__icontains=sucursal)
        
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(auxiliar__icontains=search) |
                Q(compania__icontains=search) |
                Q(centro__icontains=search) |
                Q(unidad__icontains=search) |
                Q(sucursal__icontains=search)
            )
        
        return queryset
    
    def get_serializer_class(self):
        """
        Retorna el serializer apropiado según el método HTTP
        """
        if self.request.method == 'POST':
            return SiesaCreateSerializer
        return SiesaListSerializer
    
    def list(self, request, *args, **kwargs):
        """
        Lista registros de Siesa con información adicional
        """
        queryset = self.get_queryset()
        
        # Paginación
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'detail': 'Registros de Siesa obtenidos correctamente',
                'data': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'success': True,
            'detail': 'Registros de Siesa obtenidos correctamente',
            'data': serializer.data,
            'total': queryset.count()
        }, status=status.HTTP_200_OK)
    
    def create(self, request, *args, **kwargs):
        """
        Crea un nuevo registro de Siesa
        """
        try:
            serializer = self.get_serializer(data=request.data)
            if serializer.is_valid():
                siesa = serializer.save()
                
                return Response({
                    'success': True,
                    'detail': 'Registro de Siesa creado correctamente',
                    'data': SiesaSerializer(siesa).data
                }, status=status.HTTP_201_CREATED)
            
            return Response({
                'success': False,
                'detail': 'Error en los datos proporcionados',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error interno del servidor: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Vista para obtener, actualizar y eliminar un registro específico de Siesa
    
    GET: Obtiene un registro específico por ID
    PUT/PATCH: Actualiza un registro específico
    DELETE: Elimina un registro específico
    """
    queryset = Siesa.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'
    
    def get_serializer_class(self):
        """
        Retorna el serializer apropiado según el método HTTP
        """
        if self.request.method in ['PUT', 'PATCH']:
            return SiesaUpdateSerializer
        return SiesaSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """
        Obtiene un registro específico de Siesa
        """
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            
            return Response({
                'success': True,
                'detail': 'Registro de Siesa obtenido correctamente',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al obtener el registro: {str(e)}'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def update(self, request, *args, **kwargs):
        """
        Actualiza un registro de Siesa
        """
        try:
            partial = kwargs.pop('partial', False)
            instance = self.get_object()
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            
            if serializer.is_valid():
                siesa = serializer.save()
                
                return Response({
                    'success': True,
                    'detail': 'Registro de Siesa actualizado correctamente',
                    'data': SiesaSerializer(siesa).data
                }, status=status.HTTP_200_OK)
            
            return Response({
                'success': False,
                'detail': 'Error en los datos proporcionados',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al actualizar el registro: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def destroy(self, request, *args, **kwargs):
        """
        Elimina un registro de Siesa
        """
        try:
            instance = self.get_object()
            descripcion = instance.descripcion
            
            # Verificar si el registro está siendo usado en otras tablas
            # Aquí puedes agregar validaciones adicionales si es necesario
            
            instance.delete()
            
            return Response({
                'success': True,
                'detail': f'Registro de Siesa "{descripcion}" eliminado correctamente'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al eliminar el registro: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaBulkCreateView(APIView):
    """
    Vista para crear múltiples registros de Siesa de una vez
    
    POST: Crea múltiples registros de Siesa
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """
        Crea múltiples registros de Siesa
        
        Formato esperado:
        {
            "registros": [
                {
                    "descripcion": "CUOTA DE FOMENTO",
                    "auxiliar": "41150301",
                    "compania": "02",
                    "centro": "025",
                    "unidad": "25",
                    "sucursal": "010"
                },
                ...
            ]
        }
        """
        try:
            registros = request.data.get('registros', [])
            
            if not registros:
                return Response({
                    'success': False,
                    'detail': 'No se proporcionaron registros para crear'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            created_registros = []
            errors = []
            
            for i, registro_data in enumerate(registros):
                serializer = SiesaCreateSerializer(data=registro_data)
                if serializer.is_valid():
                    siesa = serializer.save()
                    created_registros.append(SiesaSerializer(siesa).data)
                else:
                    errors.append({
                        'registro': i + 1,
                        'data': registro_data,
                        'errors': serializer.errors
                    })
            
            if errors:
                return Response({
                    'success': False,
                    'detail': 'Algunos registros no pudieron ser creados',
                    'created': len(created_registros),
                    'errors': errors,
                    'created_data': created_registros
                }, status=status.HTTP_400_BAD_REQUEST)
            
            return Response({
                'success': True,
                'detail': f'{len(created_registros)} registros de Siesa creados correctamente',
                'data': created_registros
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error interno del servidor: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaOptionsView(APIView):
    """
    Vista para obtener opciones/información adicional sobre Siesa
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        Obtiene información de opciones para formularios
        """
        try:
            # Obtener valores únicos para campos selectivos
            companias = Siesa.objects.values_list('compania', flat=True).distinct().order_by('compania')
            centros = Siesa.objects.values_list('centro', flat=True).distinct().order_by('centro')
            unidades = Siesa.objects.values_list('unidad', flat=True).distinct().exclude(unidad__isnull=True).order_by('unidad')
            sucursales = Siesa.objects.values_list('sucursal', flat=True).distinct().order_by('sucursal')
            
            return Response({
                'success': True,
                'detail': 'Opciones obtenidas correctamente',
                'data': {
                    'companias': list(companias),
                    'centros': list(centros),
                    'unidades': list(unidades),
                    'sucursales': list(sucursales),
                    'total_registros': Siesa.objects.count()
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al obtener opciones: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
