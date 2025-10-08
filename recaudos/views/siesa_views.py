from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.db import IntegrityError

from recaudos.models.recaudos_models import Siesa
from recaudos.serializers.siesa_serializers import (
    SiesaSerializer,
    SiesaCreateSerializer,
    SiesaUpdateSerializer,
    SiesaListSerializer
)
from reportes.utils import CustomPagination


class SiesaListView(generics.ListAPIView):
    """
    Vista para listar registros de Siesa
    
    GET: Lista todos los registros de Siesa con paginación y filtros
    """
    queryset = Siesa.objects.all().order_by('id')
    permission_classes = [IsAuthenticated]
    serializer_class = SiesaListSerializer
    pagination_class = CustomPagination
    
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
        tipo_documento = self.request.query_params.get('tipo_documento', None)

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

        if tipo_documento:
            queryset = queryset.filter(tipo_documento__icontains=tipo_documento)

        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search)
                | Q(auxiliar__icontains=search)
                | Q(compania__icontains=search)
                | Q(centro__icontains=search)
                | Q(unidad__icontains=search)
                | Q(sucursal__icontains=search)
                | Q(tipo_documento__icontains=search)
            )

        return queryset
    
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


class SiesaCreateView(generics.CreateAPIView):
    """
    Vista para crear registros de Siesa
    
    POST: Crea un nuevo registro de Siesa
    """
    queryset = Siesa.objects.all()
    permission_classes = [IsAuthenticated]
    serializer_class = SiesaCreateSerializer
    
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
            
        except IntegrityError as e:
            # Manejar errores de integridad específicamente
            if 'duplicate key' in str(e).lower():
                return Response({
                    'success': False,
                    'detail': 'Ya existe un registro con esos datos. Por favor, verifica la información.',
                    'error_type': 'duplicate_key'
                }, status=status.HTTP_409_CONFLICT)
            else:
                return Response({
                    'success': False,
                    'detail': f'Error de integridad en la base de datos: {str(e)}'
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error interno del servidor: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaDetailView(generics.RetrieveDestroyAPIView):
    """
    Vista para obtener y eliminar un registro específico de Siesa
    
    GET: Obtiene un registro específico por ID
    DELETE: Elimina un registro específico
    """
    queryset = Siesa.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'
    serializer_class = SiesaSerializer
    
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
    
    def destroy(self, request, *args, **kwargs):
        """
        Elimina un registro de Siesa
        """
        try:
            instance = self.get_object()
            
            # Verificar si el registro está siendo usado en otras tablas
            # Aquí puedes agregar validaciones adicionales si es necesario
            
            instance.delete()
            
            return Response({
                'success': True,
                'detail': 'Eliminado correctamente'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al eliminar el registro: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaUpdateView(generics.UpdateAPIView):
    """
    Vista para actualizar un registro específico de Siesa
    
    PUT/PATCH: Actualiza un registro específico
    """
    queryset = Siesa.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'
    serializer_class = SiesaUpdateSerializer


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
            tipos_documento = Siesa.objects.values_list('tipo_documento', flat=True).distinct().order_by('tipo_documento')
            
            return Response({
                'success': True,
                'detail': 'Opciones obtenidas correctamente',
                'data': {
                    'companias': list(companias),
                    'centros': list(centros),
                    'unidades': list(unidades),
                    'sucursales': list(sucursales),
                    'tipos_documento': list(tipos_documento),
                    'total_registros': Siesa.objects.count()
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al obtener opciones: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaCompaniaDefaultView(APIView):
    """
    Devuelve la COMPAÑIA del registro Siesa con id=1.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            siesa = Siesa.objects.filter(id=1).first()
            if not siesa:
                return Response({
                    'success': False,
                    'detail': 'No se encontró el registro Siesa con id=1',
                }, status=status.HTTP_404_NOT_FOUND)

            # Respuesta mínima solicitada
            return Response({
                'success': True,
                'COMPAÑIA': siesa.compania
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al obtener la compañía: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SiesaComprobanteView(APIView):
    """
    Devuelve la estructura requerida para el comprobante:
    {
      "success": true,
      "COMPAÑIA": "02",
      "CONSECUTIVO": "4355",
      "FECHA_DOCUMENTO": "20200131",
      "TERCERO": "8999999175",
      "OBSERVACIONES": "CUOTA DE FOMENTO JULIO 2025 2DO CORTE"
    }

    Los campos CONSECUTIVO, FECHA_DOCUMENTO y OBSERVACIONES se reciben por query params.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            siesa = Siesa.objects.filter(id=1).first()
            if not siesa:
                return Response({
                    'success': False,
                    'detail': 'No se encontró el registro Siesa con id=1',
                }, status=status.HTTP_404_NOT_FOUND)

            consecutivo = request.query_params.get('consecutivo')
            fecha_documento = request.query_params.get('fecha_documento')  # admite YYYYMMDD o YYYY-MM-DD
            observaciones = request.query_params.get('observaciones')

            # Validación de requeridos
            faltantes = []
            if not consecutivo:
                faltantes.append('consecutivo')
            if not fecha_documento:
                faltantes.append('fecha_documento')
            if not observaciones:
                faltantes.append('observaciones')
            if faltantes:
                return Response({
                    'success': False,
                    'detail': f'Faltan parámetros requeridos: {", ".join(faltantes)}'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Normalizar fecha_documento a YYYYMMDD
            fecha_doc_norm = fecha_documento.replace('-', '') if '-' in fecha_documento else fecha_documento
            if len(fecha_doc_norm) != 8 or not fecha_doc_norm.isdigit():
                return Response({
                    'success': False,
                    'detail': 'fecha_documento debe estar en formato YYYYMMDD o YYYY-MM-DD'
                }, status=status.HTTP_400_BAD_REQUEST)

            return Response({
                'success': True,
                'COMPAÑIA': str(siesa.compania).lstrip('0') if siesa.compania is not None else None,
                'CONSECUTIVO': str(consecutivo),
                'FECHA_DOCUMENTO': fecha_doc_norm,
                'TERCERO': '8999999175',
                'OBSERVACIONES': observaciones
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'success': False,
                'detail': f'Error al generar comprobante: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
