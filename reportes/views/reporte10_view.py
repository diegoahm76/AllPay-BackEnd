import math
from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from datetime import datetime
from permissions.permissions_reportes import PermisoConsultarReporteLibroCompra, PermisoConsultarReportePrecioNacional
from recaudos.models.recaudos_models import FacturaUnica, Pagos, LiquidacionesFacturaUnica, PorcentajesCobro, FechasCierre, DetallesFacturaUnica
from recaudos.serializers.pagos_serializer import ObtenerPagosSerializer, PagosSerializer
from recaudos.models.recaudos_models import LiquidacionesFacturaUnica
from recaudos.models.documento_models import DocumentosGenerados, PlantillasDoc
from recaudos.views.cartera_view import obtener_url_documento
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from reportes import serializers
from reportes.serializers.reportes_serializers import FacturaUnicaRecaudadorSerializer, PrecioNacionalCacaoSerializer, ConsolidadoProduccionNacionalCacaoSerializer
from seguridad.utils import Util
from django.utils.dateparse import parse_date
from seguridad.models.transversal_models import Personas, Municipio, Departamento
from django.db.models import Sum, Count, Q, F, DecimalField, Case, When, IntegerField
from rest_framework.pagination import PageNumberPagination
from decimal import Decimal
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from datetime import timedelta
from reportes.views.excel_plantilla_view import ExcelPlantillaView
import openpyxl
from io import BytesIO
import uuid
import os
from django.core.files.uploadedfile import InMemoryUploadedFile
from copy import copy
from services.reportes import obtener_consolidado_facturas, obtener_facturas_pagadas_por_fecha_pago, MESES

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size' 
    max_page_size = 100  

    def get_paginated_response(self, data):
        total_pages = math.ceil(self.page.paginator.count / self.page.paginator.per_page)
        current_page = self.page.number

        return Response({
            "success": True,
            "count": self.page.paginator.count,
            "total_pages": total_pages,
            "current_page": current_page,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "data": data
        })
    
class ConsolidadoProduccionNacionalCacaoView(APIView):
    """
    Vista para el Reporte 10: Consolidado Producción Nacional de Cacao
    
    CAMBIO IMPORTANTE: Ahora funciona con facturas PAGADAS basándose en la fecha de pago
    según el parámetro de cuota de fomento (del 11 al 10 del siguiente mes).
    
    NUEVAS CARACTERÍSTICAS:
    - Campo de toneladas agregado para cada mes
    - Validación por fecha de pago en lugar de fecha de compra
    - Totales de toneladas por mes en la parte inferior
    - Solo considera facturas que han sido efectivamente pagadas
    - Incluye total_toneladas_anual por ubicación
    
    ORDEN DE CAMPOS POR MES:
    - Kilos (ej: mayo_total_kilos)
    - Toneladas (ej: mayo_total_toneladas) 
    - Cuota Fomento (ej: mayo_total_cuota_fomento)
    """
    permission_classes = [IsAuthenticated]  # Usar el mismo permiso por ahora
    pagination_class = CustomPagination

    def get(self, request):
        """
        Obtiene el consolidado de producción nacional de cacao
        
        CAMBIO IMPORTANTE: Ahora funciona con facturas PAGADAS basándose en la fecha de pago
        según el parámetro de cuota de fomento (del 11 al 10 del siguiente mes).
        
        NUEVO: Incluye campo de toneladas para cada mes y total anual por ubicación.
        
        Parámetros:
        - fecha_inicio: Fecha de inicio del período de pagos (YYYY-MM-DD)
        - fecha_final: Fecha final del período de pagos (YYYY-MM-DD)
        - municipio: ID del municipio (opcional)
        - departamento: ID del departamento (opcional)
        
        Retorna:
        - Consolidado por ubicación con kilos, cuotas y toneladas por mes
        - Totales nacionales por mes incluyendo toneladas
        - Total de toneladas anual por ubicación
        """
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_final = request.query_params.get('fecha_final')
        municipio_id = request.query_params.get('municipio')
        departamento_id = request.query_params.get('departamento')

        # Validar parámetros requeridos
        if not fecha_inicio or not fecha_final:
            return Response({
                "success": False,
                'detail': 'Los parámetros fecha_inicio y fecha_final son obligatorios'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar formato de fechas
        try:
            fecha_inicio = parse_date(fecha_inicio)
            if not fecha_inicio:
                raise ValueError
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_inicio'. Use YYYY-MM-DD."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha_final = parse_date(fecha_final)
            if not fecha_final:
                raise ValueError
        except Exception:
            return Response({
                "success": False,
                "detail": "Formato inválido para 'fecha_final'. Use YYYY-MM-DD."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar rango de fechas
        if fecha_inicio > fecha_final:
            return Response({
                "success": False,
                'detail': 'La fecha de inicio no puede ser mayor que la fecha final.'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Construir filtros dinámicamente
        # CAMBIO IMPORTANTE: Ahora se valida por fecha de pago, no por fecha de compra
        # Las fechas de pago van del 11 al 10 del siguiente mes según el parámetro de cuota de fomento
        
        # Agregar filtros opcionales por ID
        municipio = None
        departamento = None
        
        if municipio_id:
            try:
                municipio = Municipio.objects.get(cod_municipio=municipio_id)
            except Municipio.DoesNotExist:
                return Response({
                    "success": False,
                    'detail': 'El municipio especificado no existe.'
                }, status=status.HTTP_404_NOT_FOUND)

        if departamento_id:
            try:
                departamento = Departamento.objects.get(cod_departamento=departamento_id)
            except Departamento.DoesNotExist:
                return Response({
                    "success": False,
                    'detail': 'El departamento especificado no existe.'
                }, status=status.HTTP_404_NOT_FOUND)

        # Obtener facturas PAGADAS con los filtros aplicados
        print(f"🔍 [DEBUG] Iniciando consulta de facturas PAGADAS por fecha de pago:")
        print(f"📅 [DEBUG] Rango de fechas de pago: {fecha_inicio} a {fecha_final}")
        print(f"📍 [DEBUG] Municipio: {municipio.nombre if municipio else 'TODOS'}")
        print(f"📍 [DEBUG] Departamento: {departamento.nombre if departamento else 'TODOS'}")
        
        # Usar la nueva función que obtiene facturas pagadas por fecha de pago
        facturas_qs = obtener_facturas_pagadas_por_fecha_pago(
            fecha_inicio, 
            fecha_final, 
            municipio.id_municipio if municipio else None,
            departamento.id_departamento if departamento else None
        )
        
        print(f"📊 [DEBUG] Se encontraron {facturas_qs.count()} facturas PAGADAS para consolidado")

        if not facturas_qs.exists():
            return Response({
                "success": False,
                'detail': 'No se encontraron facturas PAGADAS para los parámetros dados.'
            }, status=status.HTTP_404_NOT_FOUND)

        # 👉 una única llamada al service layer optimizado
        print("⚙️ [DEBUG] Iniciando cálculo optimizado con service layer...")
        datos_consolidado, totales_por_mes = obtener_consolidado_facturas(facturas_qs)
        print(f"✅ [DEBUG] Cálculo completado. {len(datos_consolidado)} ubicaciones procesadas")

        # DRF pagination
        print("📄 [DEBUG] Aplicando paginación al consolidado...")
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(datos_consolidado, request)
        
        serializer = ConsolidadoProduccionNacionalCacaoSerializer(
            page if page is not None else datos_consolidado,
            many=True
        )
        
        payload = {
            "success": True,
            "count": len(datos_consolidado),
            "data": {
                "consolidado": serializer.data,
                "totales_por_mes": totales_por_mes
            }
        }
        
        return (
            paginator.get_paginated_response(payload)
            if page is not None else Response(payload)
        )

    def generar_tabla_estatica(self, datos_consolidado, totales_por_mes):
        """Genera una tabla estática con todos los datos sin usar bucles Jinja2"""
        def formato_miles(valor):
            return f"{valor:,.0f}".replace(",", ".")
        
        def formato_pesos(valor):
            return f"$ {valor:,.0f}".replace(",", ".")
        
        # Crear filas de la tabla
        filas_tabla = []
        for i, ubicacion in enumerate(datos_consolidado, 1):
            fila = {
                'No': i,
                'departamento': ubicacion['departamento'],
                'municipio': ubicacion['municipio'],
                'enero_kilos': formato_miles(ubicacion['enero_total_kilos']),
                'enero_cuota': formato_pesos(ubicacion['enero_total_cuota_fomento']),
                'febrero_kilos': formato_miles(ubicacion['febrero_total_kilos']),
                'febrero_cuota': formato_pesos(ubicacion['febrero_total_cuota_fomento']),
                'marzo_kilos': formato_miles(ubicacion['marzo_total_kilos']),
                'marzo_cuota': formato_pesos(ubicacion['marzo_total_cuota_fomento']),
                'abril_kilos': formato_miles(ubicacion['abril_total_kilos']),
                'abril_cuota': formato_pesos(ubicacion['abril_total_cuota_fomento']),
                'mayo_kilos': formato_miles(ubicacion['mayo_total_kilos']),
                'mayo_cuota': formato_pesos(ubicacion['mayo_total_cuota_fomento']),
                'junio_kilos': formato_miles(ubicacion['junio_total_kilos']),
                'julio_kilos': formato_miles(ubicacion['julio_total_kilos']),
                'julio_cuota': formato_pesos(ubicacion['julio_total_cuota_fomento']),
                'agosto_kilos': formato_miles(ubicacion['agosto_total_kilos']),
                'septiembre_kilos': formato_miles(ubicacion['septiembre_total_kilos']),
                'septiembre_cuota': formato_pesos(ubicacion['septiembre_total_cuota_fomento']),
                'octubre_kilos': formato_miles(ubicacion['octubre_total_kilos']),
                'octubre_cuota': formato_pesos(ubicacion['octubre_total_cuota_fomento']),
                'noviembre_kilos': formato_miles(ubicacion['noviembre_total_kilos']),
                'noviembre_cuota': formato_pesos(ubicacion['noviembre_total_cuota_fomento']),
                'diciembre_kilos': formato_miles(ubicacion['diciembre_total_kilos']),
                'diciembre_cuota': formato_pesos(ubicacion['diciembre_total_cuota_fomento']),
                'total_kilos': formato_miles(
                    ubicacion['enero_total_kilos'] + ubicacion['febrero_total_kilos'] + 
                    ubicacion['marzo_total_kilos'] + ubicacion['abril_total_kilos'] + 
                    ubicacion['mayo_total_kilos'] + ubicacion['junio_total_kilos'] + 
                    ubicacion['julio_total_kilos'] + ubicacion['agosto_total_kilos'] + 
                    ubicacion['septiembre_total_kilos'] + ubicacion['octubre_total_kilos'] + 
                    ubicacion['noviembre_total_kilos'] + ubicacion['diciembre_total_kilos']
                ),
                'total_cuota': formato_pesos(
                    ubicacion['enero_total_cuota_fomento'] + ubicacion['febrero_total_cuota_fomento'] + 
                    ubicacion['marzo_total_cuota_fomento'] + ubicacion['abril_total_cuota_fomento'] + 
                    ubicacion['mayo_total_cuota_fomento'] + ubicacion['junio_total_cuota_fomento'] + 
                    ubicacion['julio_total_cuota_fomento'] + ubicacion['agosto_total_cuota_fomento'] + 
                    ubicacion['septiembre_total_cuota_fomento'] + ubicacion['octubre_total_cuota_fomento'] + 
                    ubicacion['noviembre_total_cuota_fomento'] + ubicacion['diciembre_total_cuota_fomento']
                )
            }
            filas_tabla.append(fila)
        
        return filas_tabla

    def generar_contenido_tabla_sin_bucles(self, tabla_filas):
        """Genera contenido de tabla sin usar bucles Jinja2"""
        contenido_tabla = []
        
        for i, fila in enumerate(tabla_filas, 1):
            linea = f"{fila['No']}\t{fila['departamento']}\t{fila['municipio']}\t"
            linea += f"{fila['enero_kilos']}\t{fila['enero_cuota']}\t"
            linea += f"{fila['febrero_kilos']}\t{fila['febrero_cuota']}\t"
            linea += f"{fila['marzo_kilos']}\t{fila['marzo_cuota']}\t"
            linea += f"{fila['abril_kilos']}\t{fila['abril_cuota']}\t"
            linea += f"{fila['mayo_kilos']}\t{fila['mayo_cuota']}\t"
            linea += f"{fila['junio_kilos']}\t{fila['junio_cuota']}\t"
            linea += f"{fila['julio_kilos']}\t{fila['julio_cuota']}\t"
            linea += f"{fila['agosto_kilos']}\t{fila['agosto_cuota']}\t"
            linea += f"{fila['septiembre_kilos']}\t{fila['septiembre_cuota']}\t"
            linea += f"{fila['octubre_kilos']}\t{fila['octubre_cuota']}\t"
            linea += f"{fila['noviembre_kilos']}\t{fila['noviembre_cuota']}\t"
            linea += f"{fila['diciembre_kilos']}\t{fila['diciembre_cuota']}\t"
            linea += f"{fila['total_kilos']}\t{fila['total_cuota']}"
            contenido_tabla.append(linea)
        
        return "\n".join(contenido_tabla)


class GenerarDocumentoConsolidadoProduccionNacionalCacaoView(APIView):
    """
    Vista para generar el documento Excel del Reporte 10: Consolidado Producción Nacional de Cacao
    
    CAMBIO IMPORTANTE: El documento ahora incluye:
    - Facturas PAGADAS basándose en fecha de pago (del 11 al 10 del siguiente mes)
    - Campo de toneladas para cada mes
    - Totales de toneladas por mes en la parte inferior
    - Validación por fecha de pago según parámetro de cuota de fomento
    - Incluye total_toneladas_anual por ubicación
    
    ORDEN DE CAMPOS POR MES:
    - Kilos (ej: mayo_total_kilos)
    - Toneladas (ej: mayo_total_toneladas) 
    - Cuota Fomento (ej: mayo_total_cuota_fomento)
    
    Variables disponibles en la plantilla:
    - enettoneladas, febttoneladas, marttoneladas, etc. (toneladas por mes)
    - totaltoneladas (total general de toneladas)
    - total_toneladas_enero, total_toneladas_febrero, etc. (totales por mes)
    - total_toneladas_anual por ubicación
    """
    permission_classes = [IsAuthenticated]
    
    def corregir_bucle_jinja_en_excel(self, workbook):
        """Corrige el bucle Jinja2 dividido en múltiples celdas"""
        print("🔧 [DEBUG] Iniciando corrección del bucle Jinja2...")
        
        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            print(f"📄 [DEBUG] Procesando hoja: {sheet_name}")
            
            # Buscar celdas que contengan partes del bucle
            inicio_bucle = None
            fin_bucle = None
            
            # Primero encontrar todas las celdas con partes del bucle
            for row in worksheet.iter_rows():
                for cell in row:
                    if cell.value and isinstance(cell.value, str):
                        if '{% for i in items %}' in cell.value:
                            inicio_bucle = cell
                            print(f"🔍 [DEBUG] Encontrado inicio de bucle en celda: {cell.coordinate}")
                        elif '{% endfor %}' in cell.value:
                            fin_bucle = cell
                            print(f"🔍 [DEBUG] Encontrado fin de bucle en celda: {cell.coordinate}")
            
            # Si encontramos ambas partes del bucle
            if inicio_bucle and fin_bucle:
                print(f"🔧 [DEBUG] Combinando contenido de {inicio_bucle.coordinate} y {fin_bucle.coordinate}")
                
                # Combinar el contenido en la celda del inicio
                contenido_inicio = inicio_bucle.value.replace('{% for i in items %}', '')
                contenido_fin = fin_bucle.value.replace('{% endfor %}', '')
                contenido_completo = contenido_inicio + contenido_fin
                
                inicio_bucle.value = contenido_completo
                fin_bucle.value = ''  # Limpiar la celda del endfor
                
                print("✅ [DEBUG] Bucle Jinja2 corregido exitosamente")
                return workbook
        
        print("⚠️ [WARNING] No se encontró bucle Jinja2 para corregir")
        return workbook
    
    def verificar_y_mover_bucle(self, workbook):
        """Verifica si el bucle está en la ubicación correcta y lo mueve si es necesario"""
        print("🔍 [DEBUG] Verificando ubicación del bucle...")
        
        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            print(f"📄 [DEBUG] Analizando hoja: {sheet_name}")
            
            # Buscar la celda donde debería estar el bucle (fila de datos)
            celda_datos = None
            celda_bucle = None
            
            for row in worksheet.iter_rows():
                for cell in row:
                    if cell.value and isinstance(cell.value, str):
                        # Debug: mostrar todas las celdas con contenido Jinja2
                        if '{{' in cell.value or '{%' in cell.value:
                            print(f"🔍 [DEBUG] Celda {cell.coordinate}: {cell.value[:100]}...")
                        
                        # Buscar celda con datos de tabla (contiene variables como {{ i.No }})
                        if '{{ i.No }}' in cell.value or '{{ i.departamento }}' in cell.value:
                            celda_datos = cell
                            print(f"📊 [DEBUG] Encontrada celda de datos en: {cell.coordinate}")
                        
                        # Buscar celda con bucle
                        if '{% for i in items %}' in cell.value:
                            celda_bucle = cell
                            print(f"🔄 [DEBUG] Encontrada celda de bucle en: {cell.coordinate}")
                            print(f"📝 [DEBUG] Contenido del bucle: {cell.value}")
            
            # Si el bucle no está en la celda de datos, moverlo
            if celda_datos and celda_bucle and celda_datos != celda_bucle:
                print(f"🔄 [DEBUG] Moviendo bucle de {celda_bucle.coordinate} a {celda_datos.coordinate}")
                
                # Mover el contenido del bucle a la celda de datos
                contenido_bucle = celda_bucle.value
                contenido_datos = celda_datos.value
                
                # Combinar el contenido
                contenido_completo = contenido_bucle + contenido_datos
                celda_datos.value = contenido_completo
                celda_bucle.value = ''  # Limpiar la celda original del bucle
                
                print("✅ [DEBUG] Bucle movido exitosamente")
                return workbook
            elif celda_bucle and not celda_datos:
                print(f"⚠️ [WARNING] Bucle encontrado en {celda_bucle.coordinate} pero no se encontró celda de datos")
                print(f"📝 [DEBUG] Contenido del bucle: {celda_bucle.value}")
            elif not celda_bucle:
                print("⚠️ [WARNING] No se encontró bucle en la plantilla")
        
        print("⚠️ [WARNING] No se encontró celda de datos para mover el bucle")
        return workbook
    
    def verificar_bucle_funcionando(self, workbook):
        """Verifica si el bucle está funcionando correctamente después de la corrección"""
        print("🔍 [DEBUG] Verificando funcionamiento del bucle...")
        
        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            
            for row in worksheet.iter_rows():
                for cell in row:
                    if cell.value and isinstance(cell.value, str):
                        # Verificar si el bucle está completo en una celda
                        if '{% for i in items %}' in cell.value and '{% endfor %}' in cell.value:
                            print(f"✅ [DEBUG] Bucle completo encontrado en: {cell.coordinate}")
                            print(f"📝 [DEBUG] Contenido completo: {cell.value}")
                            
                            # Verificar si contiene variables de datos
                            if '{{ i.' in cell.value:
                                print(f"✅ [DEBUG] Bucle contiene variables de datos")
                                return True
                            else:
                                print(f"⚠️ [WARNING] Bucle no contiene variables de datos")
                                return False
        
        print("⚠️ [WARNING] No se encontró bucle completo")
        return False
    
    def duplicar_filas_datos(self, worksheet, items):
        """Duplica la fila de plantilla para cada item en la hoja actual."""
        print("🔄 [DEBUG] Iniciando duplicación de filas de datos...")
        
        # Buscar y eliminar la fila de totales que aparece antes del bucle
        fila_totales_eliminar = None
        for row_num in range(1, worksheet.max_row + 1):
            celda_departamento = worksheet.cell(row=row_num, column=4).value  # Columna D
            celda_municipio = worksheet.cell(row=row_num, column=5).value     # Columna E
            if celda_departamento == 'TODOS' and celda_municipio == 'TODOS':
                fila_totales_eliminar = row_num
                print(f"🗑️ [DEBUG] Encontrada fila de totales en fila {fila_totales_eliminar} - será eliminada")
                break
        
        # Eliminar la fila de totales si existe
        if fila_totales_eliminar:
            worksheet.delete_rows(fila_totales_eliminar)
            print(f"🗑️ [DEBUG] Fila de totales {fila_totales_eliminar} eliminada")
        
        # Buscar la fila plantilla (fila 14 según la recomendación)
        fila_plantilla = 14
        print(f"📋 [DEBUG] Usando fila {fila_plantilla} como plantilla")
        
        # Mapeo de columnas a variables (basado en las variables encontradas en la plantilla)
        # Los datos empiezan en la columna C (columna 3)
        mapeo_columnas = {
            3: 'No',           # Columna C
            4: 'departamento',  # Columna D
            5: 'municipio',     # Columna E
            6: 'enetkilo',      # Columna F - Enero kilos
            7: 'enetcuota',     # Columna G - Enero cuota
            8: 'enettoneladas', # Columna H - Enero toneladas
            9: 'febtkilo',      # Columna I - Febrero kilos
            10: 'febtcuota',    # Columna J - Febrero cuota
            11: 'febttoneladas', # Columna K - Febrero toneladas
            12: 'martkilo',     # Columna L - Marzo kilos
            13: 'martcuota',    # Columna M - Marzo cuota
            14: 'marttoneladas', # Columna N - Marzo toneladas
            15: 'abrtkilo',     # Columna O - Abril kilos
            16: 'abrtcuota',    # Columna P - Abril cuota
            17: 'abrttoneladas', # Columna Q - Abril toneladas
            18: 'maytkilo',     # Columna R - Mayo kilos
            19: 'maytcuota',    # Columna S - Mayo cuota
            20: 'mayttoneladas', # Columna T - Mayo toneladas
            21: 'juntkilo',     # Columna U - Junio kilos
            22: 'juntcuota',    # Columna V - Junio cuota
            23: 'junttoneladas', # Columna W - Junio toneladas
            24: 'jultkilo',     # Columna X - Julio kilos
            25: 'jultcuota',    # Columna Y - Julio cuota
            26: 'julttoneladas', # Columna Z - Julio toneladas
            27: 'agotkilo',     # Columna AA - Agosto kilos
            28: 'agotcuota',    # Columna AB - Agosto cuota
            29: 'agottoneladas', # Columna AC - Agosto toneladas
            30: 'septkilo',     # Columna AD - Septiembre kilos
            31: 'septcuota',    # Columna AE - Septiembre cuota
            32: 'septtoneladas', # Columna AF - Septiembre toneladas
            33: 'octtkilo',     # Columna AG - Octubre kilos
            34: 'octtcuota',    # Columna AH - Octubre cuota
            35: 'octttoneladas', # Columna AI - Octubre toneladas
            36: 'novtkilo',     # Columna AJ - Noviembre kilos
            37: 'novtcuota',    # Columna AK - Noviembre cuota
            38: 'novttoneladas', # Columna AL - Noviembre toneladas
            39: 'dictkilo',     # Columna AM - Diciembre kilos
            40: 'dictcuota',    # Columna AN - Diciembre cuota
            41: 'dicttoneladas', # Columna AO - Diciembre toneladas
            42: 'totalkilos',   # Columna AP - Total kilos
            43: 'totalcuotas',  # Columna AQ - Total cuotas
            44: 'totaltoneladas' # Columna AR - Total toneladas
        }
        
        # Primero: duplicar la fila para cada item (datos individuales)
        for idx, item in enumerate(items):
            fila_nueva = fila_plantilla + idx
            
            # Insertar nueva fila
            worksheet.insert_rows(fila_nueva)
            
            # Copiar formato y contenido de la fila plantilla
            for col in range(1, worksheet.max_column + 1):
                celda_origen = worksheet.cell(row=fila_plantilla, column=col)
                celda_destino = worksheet.cell(row=fila_nueva, column=col)
                
                # Copiar valor
                celda_destino.value = celda_origen.value
                
                # Copiar formato si existe
                if celda_origen.font:
                    celda_destino.font = copy(celda_origen.font)
                if celda_origen.number_format:
                    celda_destino.number_format = celda_origen.number_format
                if celda_origen.alignment:
                    celda_destino.alignment = copy(celda_origen.alignment)
                if celda_origen.border:
                    celda_destino.border = copy(celda_origen.border)
            
            # Manejar celdas combinadas - descombinar si es necesario
            print(f"🔧 [DEBUG] Verificando celdas combinadas en fila {fila_nueva}...")
            for merged_range in list(worksheet.merged_cells.ranges):
                if merged_range.min_row <= fila_nueva <= merged_range.max_row:
                    print(f"⚠️ [DEBUG] Encontrada celda combinada en rango {merged_range} que afecta fila {fila_nueva}")
                    # Descombinar la celda si afecta a nuestra nueva fila
                    worksheet.unmerge_cells(str(merged_range))
                    print(f"🔧 [DEBUG] Celda combinada descombinada: {merged_range}")
            
            # Rellenar datos del item
            print(f"📝 [DEBUG] Rellenando fila {fila_nueva} con datos:")
            for col, variable in mapeo_columnas.items():
                if variable in item:
                    celda = worksheet.cell(row=fila_nueva, column=col)
                    celda.value = item[variable]
                    print(f"  📊 Columna {col} ({variable}): {item[variable]}")
            
            print(f"✅ [DEBUG] Fila {fila_nueva} creada para item {idx + 1} - {item.get('departamento', 'N/A')}/{item.get('municipio', 'N/A')}")
        
        print(f"✅ [DEBUG] Duplicación completada. Total de filas creadas: {len(items)} (solo datos individuales)")
    
    def post(self, request):
        """Generar documento Excel del consolidado de producción nacional de cacao"""
        try:
            # Obtener parámetros del request
            fecha_inicio = request.data.get('fecha_inicio')
            fecha_final = request.data.get('fecha_final')
            municipio_id = request.data.get('municipio')
            departamento_id = request.data.get('departamento')
            
            # Validar parámetros requeridos
            if not fecha_inicio or not fecha_final:
                return Response({
                    "success": False,
                    'detail': 'Los parámetros fecha_inicio y fecha_final son obligatorios'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Validar formato de fechas
            try:
                fecha_inicio = parse_date(fecha_inicio)
                if not fecha_inicio:
                    raise ValueError
            except Exception:
                return Response({
                    "success": False,
                    "detail": "Formato inválido para 'fecha_inicio'. Use YYYY-MM-DD."
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                fecha_final = parse_date(fecha_final)
                if not fecha_final:
                    raise ValueError
            except Exception:
                return Response({
                    "success": False,
                    "detail": "Formato inválido para 'fecha_final'. Use YYYY-MM-DD."
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Validar rango de fechas
            if fecha_inicio > fecha_final:
                return Response({
                    "success": False,
                    'detail': 'La fecha de inicio no puede ser mayor que la fecha final.'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Construir filtros dinámicamente
            # CAMBIO IMPORTANTE: Ahora se valida por fecha de pago, no por fecha de compra
            # Las fechas de pago van del 11 al 10 del siguiente mes según el parámetro de cuota de fomento
            
            # Agregar filtros opcionales por ID
            municipio = None
            departamento = None
            
            if municipio_id:
                try:
                    municipio = Municipio.objects.get(cod_municipio=municipio_id)
                except Municipio.DoesNotExist:
                    return Response({
                        "success": False,
                        'detail': 'El municipio especificado no existe.'
                    }, status=status.HTTP_404_NOT_FOUND)
            
            if departamento_id:
                try:
                    departamento = Departamento.objects.get(cod_departamento=departamento_id)
                except Departamento.DoesNotExist:
                    return Response({
                        "success": False,
                        'detail': 'El departamento especificado no existe.'
                    }, status=status.HTTP_404_NOT_FOUND)
            
            # Obtener facturas PAGADAS con los filtros aplicados
            print(f"🔍 [DEBUG] Iniciando consulta de facturas PAGADAS por fecha de pago:")
            print(f"📅 [DEBUG] Rango de fechas de pago: {fecha_inicio} a {fecha_final}")
            print(f"📍 [DEBUG] Municipio: {municipio.nombre if municipio else 'TODOS'}")
            print(f"📍 [DEBUG] Departamento: {departamento.nombre if departamento else 'TODOS'}")
            
            # Usar la nueva función que obtiene facturas pagadas por fecha de pago
            facturas_qs = obtener_facturas_pagadas_por_fecha_pago(
                fecha_inicio, 
                fecha_final, 
                municipio.id_municipio if municipio else None,
                departamento.id_departamento if departamento else None
            )
            
            print(f"📊 [DEBUG] Se encontraron {facturas_qs.count()} facturas PAGADAS para consolidado")
            
            if not facturas_qs.exists():
                return Response({
                    "success": False,
                    'detail': 'No se encontraron facturas PAGADAS para los parámetros dados.'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # ✅ SIN duplicar trabajo - usar el service layer optimizado
            print("⚙️ [DEBUG] Iniciando cálculo optimizado con service layer...")
            datos_consolidado, totales_por_mes = obtener_consolidado_facturas(facturas_qs)
            print(f"✅ [DEBUG] Cálculo completado. {len(datos_consolidado)} ubicaciones procesadas")
            
            # Verificar que existe la plantilla "REPORTE 10"
            plantilla = PlantillasDoc.objects.filter(nombre="REPORTE 10").first()
            if not plantilla:
                return Response({
                    "success": False,
                    "detail": "No se encontró la plantilla 'REPORTE 10'."
                }, status=status.HTTP_404_NOT_FOUND)
            
            print(f"📄 [DEBUG] Plantilla encontrada - ID: {plantilla.id_plantilla_doc}, Nombre: {plantilla.nombre}")
            print(f"📄 [DEBUG] Archivo de plantilla: {plantilla.doc_plantilla.name}")
            
            # Definir funciones de formato antes de usarlas
            def formato_miles(valor):
                return f"{valor:,.0f}".replace(",", ".")
            
            def formato_pesos(valor):
                return f"$ {valor:,.0f}".replace(",", ".")
            
            # Preparar los datos para la plantilla
            # Formatear los valores de cada ubicación en el listado (items)
            items = []
            
            # Ordenar los datos por departamento y municipio alfabéticamente
            datos_consolidado_ordenados = sorted(
                datos_consolidado, 
                key=lambda x: (x['departamento'], x['municipio'])
            )
            
            print(f"📋 [DEBUG] Datos ordenados alfabéticamente:")
            for i, ubicacion in enumerate(datos_consolidado_ordenados, 1):
                print(f"  {i}. {ubicacion['departamento']}/{ubicacion['municipio']}")
            
            for ubicacion in datos_consolidado_ordenados:
                # Calcular totales por ubicación
                total_kilos_ubicacion = (
                    ubicacion['enero_total_kilos'] + ubicacion['febrero_total_kilos'] + 
                    ubicacion['marzo_total_kilos'] + ubicacion['abril_total_kilos'] + 
                    ubicacion['mayo_total_kilos'] + ubicacion['junio_total_kilos'] + 
                    ubicacion['julio_total_kilos'] + ubicacion['agosto_total_kilos'] + 
                    ubicacion['septiembre_total_kilos'] + ubicacion['octubre_total_kilos'] + 
                    ubicacion['noviembre_total_kilos'] + ubicacion['diciembre_total_kilos']
                )
                
                total_cuota_ubicacion = (
                    ubicacion['enero_total_cuota_fomento'] + ubicacion['febrero_total_cuota_fomento'] + 
                    ubicacion['marzo_total_cuota_fomento'] + ubicacion['abril_total_cuota_fomento'] + 
                    ubicacion['mayo_total_cuota_fomento'] + ubicacion['junio_total_cuota_fomento'] + 
                    ubicacion['julio_total_cuota_fomento'] + ubicacion['agosto_total_cuota_fomento'] + 
                    ubicacion['septiembre_total_cuota_fomento'] + ubicacion['octubre_total_cuota_fomento'] + 
                    ubicacion['noviembre_total_cuota_fomento'] + ubicacion['diciembre_total_cuota_fomento']
                )
                
                # Crear item para el bucle Jinja2
                items.append({
                    'No': len(items) + 1,  # Número secuencial
                    'departamento': ubicacion['departamento'],
                    'municipio': ubicacion['municipio'],
                    # Variables específicas que espera la plantilla - Kilos
                    'enetkilo': formato_miles(ubicacion['enero_total_kilos']),
                    'enetcuota': formato_pesos(ubicacion['enero_total_cuota_fomento']),
                    'febtkilo': formato_miles(ubicacion['febrero_total_kilos']),
                    'febtcuota': formato_pesos(ubicacion['febrero_total_cuota_fomento']),
                    'martkilo': formato_miles(ubicacion['marzo_total_kilos']),
                    'martcuota': formato_pesos(ubicacion['marzo_total_cuota_fomento']),
                    'abrtkilo': formato_miles(ubicacion['abril_total_kilos']),
                    'abrtcuota': formato_pesos(ubicacion['abril_total_cuota_fomento']),
                    'maytkilo': formato_miles(ubicacion['mayo_total_kilos']),
                    'maytcuota': formato_pesos(ubicacion['mayo_total_cuota_fomento']),
                    'juntkilo': formato_miles(ubicacion['junio_total_kilos']),
                    'juntcuota': formato_pesos(ubicacion['junio_total_cuota_fomento']),
                    'jultkilo': formato_miles(ubicacion['julio_total_kilos']),
                    'jultcuota': formato_pesos(ubicacion['julio_total_cuota_fomento']),
                    'agotkilo': formato_miles(ubicacion['agosto_total_kilos']),
                    'agotcuota': formato_pesos(ubicacion['agosto_total_cuota_fomento']),
                    'septkilo': formato_miles(ubicacion['septiembre_total_kilos']),
                    'septcuota': formato_pesos(ubicacion['septiembre_total_cuota_fomento']),
                    'octtkilo': formato_miles(ubicacion['octubre_total_kilos']),
                    'octtcuota': formato_pesos(ubicacion['octubre_total_cuota_fomento']),
                    'novtkilo': formato_miles(ubicacion['noviembre_total_kilos']),
                    'novtcuota': formato_pesos(ubicacion['noviembre_total_cuota_fomento']),
                    'dictkilo': formato_miles(ubicacion['diciembre_total_kilos']),
                    'dictcuota': formato_pesos(ubicacion['diciembre_total_cuota_fomento']),
                    # NUEVO: Campo de toneladas para cada mes
                    'enettoneladas': formato_miles(ubicacion['enero_total_toneladas']),
                    'febttoneladas': formato_miles(ubicacion['febrero_total_toneladas']),
                    'marttoneladas': formato_miles(ubicacion['marzo_total_toneladas']),
                    'abrttoneladas': formato_miles(ubicacion['abril_total_toneladas']),
                    'mayttoneladas': formato_miles(ubicacion['mayo_total_toneladas']),
                    'junttoneladas': formato_miles(ubicacion['junio_total_toneladas']),
                    'julttoneladas': formato_miles(ubicacion['julio_total_toneladas']),
                    'agottoneladas': formato_miles(ubicacion['agosto_total_toneladas']),
                    'septtoneladas': formato_miles(ubicacion['septiembre_total_toneladas']),
                    'octttoneladas': formato_miles(ubicacion['octubre_total_toneladas']),
                    'novttoneladas': formato_miles(ubicacion['noviembre_total_toneladas']),
                    'dicttoneladas': formato_miles(ubicacion['diciembre_total_toneladas']),
                    # Totales
                    'totalkilos': formato_miles(total_kilos_ubicacion),
                    'totalcuotas': formato_pesos(total_cuota_ubicacion),
                    'totaltoneladas': formato_miles(round(total_kilos_ubicacion / 1000, 3))
                })
            
            # Definir fecha_actual antes de usarla
            fecha_actual = timezone.now()
            
            # Calcular totales generales
            total_kilos_general = sum(
                ubicacion['enero_total_kilos'] + ubicacion['febrero_total_kilos'] + 
                ubicacion['marzo_total_kilos'] + ubicacion['abril_total_kilos'] + 
                ubicacion['mayo_total_kilos'] + ubicacion['junio_total_kilos'] + 
                ubicacion['julio_total_kilos'] + ubicacion['agosto_total_kilos'] + 
                ubicacion['septiembre_total_kilos'] + ubicacion['octubre_total_kilos'] + 
                ubicacion['noviembre_total_kilos'] + ubicacion['diciembre_total_kilos']
                for ubicacion in datos_consolidado
            )
            
            total_cuotas_general = sum(
                ubicacion['enero_total_cuota_fomento'] + ubicacion['febrero_total_cuota_fomento'] + 
                ubicacion['marzo_total_cuota_fomento'] + ubicacion['abril_total_cuota_fomento'] + 
                ubicacion['mayo_total_cuota_fomento'] + ubicacion['junio_total_cuota_fomento'] + 
                ubicacion['julio_total_cuota_fomento'] + ubicacion['agosto_total_cuota_fomento'] + 
                ubicacion['septiembre_total_cuota_fomento'] + ubicacion['octubre_total_cuota_fomento'] + 
                ubicacion['noviembre_total_cuota_fomento'] + ubicacion['diciembre_total_cuota_fomento']
                for ubicacion in datos_consolidado
            )
            
            # Preparar variables para la plantilla
            variables = {
                'items': items,  # Lista de diccionarios por ubicación
                'i': {
                    'fechainicio': fecha_inicio.strftime('%d/%m/%Y'),
                    'fechafinal': fecha_final.strftime('%d/%m/%Y'),
                    'departamento': departamento.nombre if departamento_id else 'TODOS',
                    'municipio': municipio.nombre if municipio_id else 'TODOS',
                    'No': len(datos_consolidado),
                    
                    # Totales por mes - Kilos
                    'total_kilo_enero': formato_miles(totales_por_mes['enero']['total_kilos']),
                    'total_kilo_febrero': formato_miles(totales_por_mes['febrero']['total_kilos']),
                    'total_kilo_marzo': formato_miles(totales_por_mes['marzo']['total_kilos']),
                    'total_kilo_abril': formato_miles(totales_por_mes['abril']['total_kilos']),
                    'total_kilo_mayo': formato_miles(totales_por_mes['mayo']['total_kilos']),
                    'total_kilo_junio': formato_miles(totales_por_mes['junio']['total_kilos']),
                    'total_kilo_julio': formato_miles(totales_por_mes['julio']['total_kilos']),
                    'total_kilo_agosto': formato_miles(totales_por_mes['agosto']['total_kilos']),
                    'total_kilo_septiembre': formato_miles(totales_por_mes['septiembre']['total_kilos']),
                    'total_kilo_octubre': formato_miles(totales_por_mes['octubre']['total_kilos']),
                    'total_kilo_noviembre': formato_miles(totales_por_mes['noviembre']['total_kilos']),
                    'total_kilo_diciembre': formato_miles(totales_por_mes['diciembre']['total_kilos']),
                    
                    # NUEVO: Totales por mes - Toneladas
                    'total_toneladas_enero': formato_miles(totales_por_mes['enero']['total_toneladas']),
                    'total_toneladas_febrero': formato_miles(totales_por_mes['febrero']['total_toneladas']),
                    'total_toneladas_marzo': formato_miles(totales_por_mes['marzo']['total_toneladas']),
                    'total_toneladas_abril': formato_miles(totales_por_mes['abril']['total_toneladas']),
                    'total_toneladas_mayo': formato_miles(totales_por_mes['mayo']['total_toneladas']),
                    'total_toneladas_junio': formato_miles(totales_por_mes['junio']['total_toneladas']),
                    'total_toneladas_julio': formato_miles(totales_por_mes['julio']['total_toneladas']),
                    'total_toneladas_agosto': formato_miles(totales_por_mes['agosto']['total_toneladas']),
                    'total_toneladas_septiembre': formato_miles(totales_por_mes['septiembre']['total_toneladas']),
                    'total_toneladas_octubre': formato_miles(totales_por_mes['octubre']['total_toneladas']),
                    'total_toneladas_noviembre': formato_miles(totales_por_mes['noviembre']['total_toneladas']),
                    'total_toneladas_diciembre': formato_miles(totales_por_mes['diciembre']['total_toneladas']),
                    
                    # Totales por mes - Cuotas de fomento
                    'vcuota_enero': formato_pesos(totales_por_mes['enero']['total_cuota_fomento']),
                    'vcuota_febrero': formato_pesos(totales_por_mes['febrero']['total_cuota_fomento']),
                    'vcuota_marzo': formato_pesos(totales_por_mes['marzo']['total_cuota_fomento']),
                    'vcuota_abril': formato_pesos(totales_por_mes['abril']['total_cuota_fomento']),
                    'vcuota_mayo': formato_pesos(totales_por_mes['mayo']['total_cuota_fomento']),
                    'vcuota_junio': formato_pesos(totales_por_mes['junio']['total_cuota_fomento']),
                    'vcuota_julio': formato_pesos(totales_por_mes['julio']['total_cuota_fomento']),
                    'vcuota_agosto': formato_pesos(totales_por_mes['agosto']['total_cuota_fomento']),
                    'vcuota_septiembre': formato_pesos(totales_por_mes['septiembre']['total_cuota_fomento']),
                    'vcuota_octubre': formato_pesos(totales_por_mes['octubre']['total_cuota_fomento']),
                    'vcuota_noviembre': formato_pesos(totales_por_mes['noviembre']['total_cuota_fomento']),
                    'vcuota_diciembre': formato_pesos(totales_por_mes['diciembre']['total_cuota_fomento']),
                    
                    # Variables con nombres específicos de la plantilla
                    'totalkilos': formato_miles(total_kilos_general),
                    'valortotalkilos': formato_pesos(total_kilos_general),
                    'totalcuotas': formato_pesos(total_cuotas_general),
                    'valortotalcuotas': formato_pesos(total_cuotas_general),
                    # NUEVO: Total general de toneladas
                    'totaltoneladas': formato_miles(round(total_kilos_general / 1000, 3)),
                    'valortotaltoneladas': formato_miles(round(total_kilos_general / 1000, 3)),
                    
                    # Variables por mes con nombres específicos
                    'enetkilo': formato_miles(totales_por_mes['enero']['total_kilos']),
                    'enetcutoa': formato_pesos(totales_por_mes['enero']['total_cuota_fomento']),
                    'febtkilo': formato_miles(totales_por_mes['febrero']['total_kilos']),
                    'febtcuota': formato_pesos(totales_por_mes['febrero']['total_cuota_fomento']),
                    'martkilo': formato_miles(totales_por_mes['marzo']['total_kilos']),
                    'martcuota': formato_pesos(totales_por_mes['marzo']['total_cuota_fomento']),
                    'abrtkilo': formato_miles(totales_por_mes['abril']['total_kilos']),
                    'abrtcuota': formato_pesos(totales_por_mes['abril']['total_cuota_fomento']),
                    'maytkilo': formato_miles(totales_por_mes['mayo']['total_kilos']),
                    'maytcuota': formato_pesos(totales_por_mes['mayo']['total_cuota_fomento']),
                    'juntkilo': formato_miles(totales_por_mes['junio']['total_kilos']),
                    'juntcuota': formato_pesos(totales_por_mes['junio']['total_cuota_fomento']),
                    'jultkilo': formato_miles(totales_por_mes['julio']['total_kilos']),
                    'jultcuota': formato_pesos(totales_por_mes['julio']['total_cuota_fomento']),
                    'agotkilo': formato_miles(totales_por_mes['agosto']['total_kilos']),
                    'agotcuota': formato_pesos(totales_por_mes['agosto']['total_cuota_fomento']),
                    'septkilo': formato_miles(totales_por_mes['septiembre']['total_kilos']),
                    'septcuota': formato_pesos(totales_por_mes['septiembre']['total_cuota_fomento']),
                    'octtkilo': formato_miles(totales_por_mes['octubre']['total_kilos']),
                    'octtcuota': formato_pesos(totales_por_mes['octubre']['total_cuota_fomento']),
                    'novtkilo': formato_miles(totales_por_mes['noviembre']['total_kilos']),
                    'novtcuota': formato_pesos(totales_por_mes['noviembre']['total_cuota_fomento']),
                    'dictkilo': formato_miles(totales_por_mes['diciembre']['total_kilos']),
                    'dictcuota': formato_pesos(totales_por_mes['diciembre']['total_cuota_fomento'])
                },
                # Variables adicionales
                'fecha_generacion': fecha_actual.strftime('%d/%m/%Y'),
                'total_ubicaciones': len(datos_consolidado),
                'usuario_genera': f"{request.user.primer_nombre} {request.user.primer_apellido}" if hasattr(request.user, 'primer_nombre') else str(request.user)
            }
            
            print(f"📋 [DEBUG] Variables preparadas para la plantilla:")
            print(f"  - Total items: {len(items)}")
            print(f"  - Fecha inicio: {variables['i']['fechainicio']}")
            print(f"  - Fecha final: {variables['i']['fechafinal']}")
            print(f"  - Total ubicaciones: {variables['total_ubicaciones']}")
            
            # Generar el documento Excel usando la vista de Excel
            try:
                print(f"🔄 [DEBUG] Intentando generar documento Excel con plantilla ID {plantilla.id_plantilla_doc}")
                excel_view = ExcelPlantillaView()
                
                # Cargar el workbook y procesar con duplicación de filas
                workbook = openpyxl.load_workbook(plantilla.doc_plantilla)
                print(f"📄 [DEBUG] Workbook cargado exitosamente")
                print(f"📄 [DEBUG] Hojas disponibles: {workbook.sheetnames}")
                
                # Procesar cada hoja
                for sheet_name in workbook.sheetnames:
                    worksheet = workbook[sheet_name]
                    print(f"📄 [DEBUG] Procesando hoja: {sheet_name}")
                    print(f"📄 [DEBUG] Dimensiones de la hoja: {worksheet.max_row} filas x {worksheet.max_column} columnas")
                    
                    # Primero procesar variables generales (sin items)
                    variables_generales = {k: v for k, v in variables.items() if k != 'items'}
                    excel_view = ExcelPlantillaView()
                    excel_view.procesar_hoja_excel(worksheet, variables_generales)
                    
                    # Luego duplicar la fila plantilla para cada item
                    self.duplicar_filas_datos(worksheet, items)
                
                # Guardar el archivo procesado en memoria
                output = BytesIO()
                workbook.save(output)
                output.seek(0)
                
                # Crear un archivo InMemoryUploadedFile
                file_uuid = uuid.uuid4()
                extension = os.path.splitext(plantilla.doc_plantilla.name)[1]
                new_filename = f"{file_uuid}{extension}"
                
                archivo = InMemoryUploadedFile(
                    output,
                    'documento_generado',
                    new_filename,
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    output.getbuffer().nbytes,
                    None
                )
                
                documento_generado = archivo
                
                # Guardar en la base de datos
                data_in = {
                    'id_plantilla_doc': plantilla.id_plantilla_doc,  # Usar el ID en lugar del objeto
                    'id_persona_genera': request.user.persona.id_persona,
                    'variables': variables,
                    'documento_generado': documento_generado,
                    'finalizado': True
                }
                
                from recaudos.serializers.documentos_serializers import DocumentosGeneradosSerializer
                serializer = DocumentosGeneradosSerializer(data=data_in)
                serializer.is_valid(raise_exception=True)
                documento_guardado = serializer.save()
                
                # Obtener URL del documento
                url_documento = Util.obtener_archivos(documento_guardado.documento_generado.name)
                
                if url_documento:
                    return Response({
                        "success": True,
                        "detail": "Documento Excel generado exitosamente.",
                        "data": {
                            "id_documento": documento_guardado.id_documento_generado,
                            "url_documento": url_documento,
                            "fecha_generacion": documento_guardado.fecha_consecutivo,
                            "total_ubicaciones": len(datos_consolidado),
                            "periodo": f"{fecha_inicio.strftime('%d/%m/%Y')} - {fecha_final.strftime('%d/%m/%Y')}"
                        }
                    }, status=status.HTTP_201_CREATED)
                else:
                    return Response({
                        "success": False,
                        "detail": "No se pudo obtener la URL del documento generado."
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
            except Exception as e:
                print(f"❌ [ERROR] Error generando documento Excel: {str(e)}")
                return Response({
                    "success": False,
                    "detail": f"Error al generar el documento: {str(e)}"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            print(f"❌ [ERROR] Error general en generación de documento: {str(e)}")
            return Response({
                "success": False,
                "detail": f"Error interno del servidor: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)