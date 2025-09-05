from rest_framework import generics, status
from rest_framework.response import Response
from django.db.models import Q
from django.db import connection

from reportes.models import ProduccionDepartamentoAnual
from seguridad.models.transversal_models import Departamento
from reportes.utils import CustomPagination


class HistoricoProduccionDepartamentoView(generics.ListAPIView):
    """
    Vista para obtener el histórico de producción por departamento
    """
    pagination_class = CustomPagination
    
    def get(self, request, *args, **kwargs):
        """
        Obtiene el histórico de producción por departamento
        Parámetros opcionales:
        - departamento: código del departamento (ej: '18', '05')
        - ano_desde: año inicial del rango
        - ano_hasta: año final del rango
        """
        try:
            # Obtener parámetros de consulta
            cod_departamento = request.query_params.get('departamento')
            ano_desde = request.query_params.get('ano_desde')
            ano_hasta = request.query_params.get('ano_hasta')
            
            # Construir la consulta
            queryset = ProduccionDepartamentoAnual.objects.select_related('departamento')
            
            # Filtrar por departamento si se especifica
            if cod_departamento:
                queryset = queryset.filter(departamento_id=cod_departamento)
            
            # Filtrar por rango de años
            if ano_desde:
                queryset = queryset.filter(ano__gte=ano_desde)
            if ano_hasta:
                queryset = queryset.filter(ano__lte=ano_hasta)
            
            # Ordenar por año y departamento
            queryset = queryset.order_by('-ano', 'departamento__nombre')
            
            # Aplicar paginación
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)
            
            # Preparar los datos para la respuesta
            data = []
            for produccion in paginated_queryset:
                data.append({
                    'codigo_departamento': produccion.departamento.cod_departamento,
                    'nombre_departamento': produccion.departamento.nombre,
                    'ano': produccion.ano,
                    'produccion': float(produccion.produccion),
                    'unidad': 'toneladas'
                })
            
            # Retornar respuesta paginada
            return paginator.get_paginated_response(data)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al consultar el histórico de producción: {str(e)}',
                'data': []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ResumenProduccionDepartamentoView(generics.GenericAPIView):
    """
    Vista para obtener resumen de producción por departamento
    """
    
    def get(self, request, *args, **kwargs):
        """
        Obtiene un resumen estadístico de la producción por departamento
        """
        try:
            # Consulta SQL para obtener estadísticas por departamento
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        d.CodDepartamento,
                        d.nombre as nombre_departamento,
                        COUNT(p.ano) as total_anos_registrados,
                        MIN(p.ano) as primer_ano,
                        MAX(p.ano) as ultimo_ano,
                        AVG(p.produccion) as produccion_promedio,
                        MIN(p.produccion) as produccion_minima,
                        MAX(p.produccion) as produccion_maxima,
                        SUM(p.produccion) as produccion_total
                    FROM DepartamentosPais d
                    LEFT JOIN ProduccionDepartamentoAnual p ON d.CodDepartamento = p.CodDepartamento
                    GROUP BY d.CodDepartamento, d.nombre
                    ORDER BY produccion_total DESC NULLS LAST, d.nombre
                """)
                
                columns = [col[0] for col in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            # Formatear los datos
            data = []
            for row in results:
                data.append({
                    'codigo_departamento': row['CodDepartamento'],
                    'nombre_departamento': row['nombre_departamento'],
                    'estadisticas': {
                        'total_anos_registrados': row['total_anos_registrados'] or 0,
                        'primer_ano': row['primer_ano'],
                        'ultimo_ano': row['ultimo_ano'],
                        'produccion_promedio': float(row['produccion_promedio']) if row['produccion_promedio'] else 0,
                        'produccion_minima': float(row['produccion_minima']) if row['produccion_minima'] else 0,
                        'produccion_maxima': float(row['produccion_maxima']) if row['produccion_maxima'] else 0,
                        'produccion_total': float(row['produccion_total']) if row['produccion_total'] else 0
                    }
                })
            
            return Response({
                'success': True,
                'message': f'Resumen estadístico de {len(data)} departamentos',
                'data': data,
                'total_departamentos': len(data)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al generar el resumen estadístico: {str(e)}',
                'data': []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TopDepartamentosProduccionView(generics.GenericAPIView):
    """
    Vista para obtener el ranking de departamentos por producción
    """
    
    def get(self, request, *args, **kwargs):
        """
        Obtiene el top de departamentos por producción en un año específico
        Parámetros:
        - ano: año a consultar (requerido)
        - limit: número máximo de departamentos a retornar (default: 10)
        """
        try:
            ano = request.query_params.get('ano')
            limit = int(request.query_params.get('limit', 10))
            
            if not ano:
                return Response({
                    'success': False,
                    'message': 'El parámetro "ano" es requerido',
                    'data': []
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Consultar producción por departamento en el año especificado
            queryset = ProduccionDepartamentoAnual.objects.select_related('departamento')\
                .filter(ano=ano)\
                .order_by('-produccion')[:limit]
            
            # Preparar los datos
            data = []
            for i, produccion in enumerate(queryset, 1):
                data.append({
                    'ranking': i,
                    'codigo_departamento': produccion.departamento.cod_departamento,
                    'nombre_departamento': produccion.departamento.nombre,
                    'ano': produccion.ano,
                    'produccion': float(produccion.produccion),
                    'unidad': 'toneladas'
                })
            
            return Response({
                'success': True,
                'message': f'Top {len(data)} departamentos por producción en {ano}',
                'data': data,
                'ano_consultado': int(ano),
                'total_departamentos': len(data)
            }, status=status.HTTP_200_OK)
            
        except ValueError:
            return Response({
                'success': False,
                'message': 'Los parámetros "ano" y "limit" deben ser números enteros',
                'data': []
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al consultar el ranking de departamentos: {str(e)}',
                'data': []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
