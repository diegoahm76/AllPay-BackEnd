from datetime import datetime, date
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Avg, Q
from django.db.models.functions import TruncMonth
from decimal import Decimal
from reportes.utils import mes_en_letras
from reportes.models import TRM, BolsaNY
from recaudos.models.recaudos_models import FacturaUnica
from recaudos.choices.cod_estado_factura_choices import cod_estado_factura_CHOICES


class TableroComparativoPreciosNalNy(APIView):
    """
    Tablero comparativo de precios nacionales vs Nueva York
    Endpoint: GET /apii/reportes/tablero-precio-promedio/
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            # Validar y obtener fechas
            fechas = self.validar_fechas(request)
            if isinstance(fechas, Response):
                return fechas
            
            fecha_inicio_1, fecha_fin_1, fecha_inicio_2, fecha_fin_2, comparar_periodo_anterior = fechas
            
            # Obtener datos para ambos periodos
            datos_periodo_1 = self.obtener_datos_periodo(fecha_inicio_1, fecha_fin_1)
            datos_periodo_2 = self.obtener_datos_periodo(fecha_inicio_2, fecha_fin_2) if fecha_inicio_2 else None
            
            # Generar filas mensuales
            filas = self.generar_filas_mensuales(datos_periodo_1, datos_periodo_2, comparar_periodo_anterior)
            
            # Calcular resumen por año
            resumen = self.calcular_resumen_anual(datos_periodo_1, datos_periodo_2, comparar_periodo_anterior)
            
            # Preparar respuesta
            anio_izq = fecha_inicio_1.year
            anio_der = fecha_inicio_2.year if fecha_inicio_2 else None
            
            response_data = {
                "success": True,
                "detail": f"Datos del tablero de precios NAL vs N.Y. obtenidos correctamente. Total meses: {len(filas)}",
                "texto_encima_grafica": [
                    "FILTRO POR AÑOS",
                    "Se calcula con las facturas únicas nacionales pagadas.",
                    "Se debe promediar para cada mes según el año seleccionado.",
                    "TRM: manejar tabla (fecha, valor TRM). Registro diario y cargue masivo.",
                    "Bolsa N.Y.: manejar tabla (fecha, precio de cierre). Registro diario y cargue masivo.",
                    "USD/TON N.Y.: proviene de la tabla histórica de valores de la Bolsa de N.Y."
                ],
                "data": {
                    "filtros": {
                        "anio_izq": anio_izq,
                        "anio_der": anio_der,
                        "fecha_inicio_1": fecha_inicio_1.strftime("%Y-%m-%d"),
                        "fecha_fin_1": fecha_fin_1.strftime("%Y-%m-%d"),
                        "fecha_inicio_2": fecha_inicio_2.strftime("%Y-%m-%d") if fecha_inicio_2 else None,
                        "fecha_fin_2": fecha_fin_2.strftime("%Y-%m-%d") if fecha_fin_2 else None,
                        "comparar_periodo_anterior": comparar_periodo_anterior
                    },
                    "resumen": resumen,
                    "filas": filas
                }
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                "success": False,
                "detail": f"Error al generar el tablero: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def validar_fechas(self, request):
        """Valida y obtiene las fechas de los parámetros de la request"""
        try:
            # Fechas del periodo 1 (obligatorias)
            fecha_inicio_1_str = request.query_params.get('fecha_inicio_1')
            fecha_fin_1_str = request.query_params.get('fecha_fin_1')
            
            if not fecha_inicio_1_str or not fecha_fin_1_str:
                return Response({
                    "success": False,
                    "detail": "Los parámetros fecha_inicio_1 y fecha_fin_1 son obligatorios"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            fecha_inicio_1 = datetime.strptime(fecha_inicio_1_str, '%Y-%m-%d').date()
            fecha_fin_1 = datetime.strptime(fecha_fin_1_str, '%Y-%m-%d').date()
            
            if fecha_inicio_1 > fecha_fin_1:
                return Response({
                    "success": False,
                    "detail": "La fecha de inicio debe ser menor o igual a la fecha de fin"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Fechas del periodo 2 (opcionales)
            fecha_inicio_2 = None
            fecha_fin_2 = None
            comparar_periodo_anterior = request.query_params.get('comparar_periodo_anterior', 'false').lower() == 'true'
            
            if comparar_periodo_anterior:
                # Si se activa comparar_periodo_anterior, derivar periodo 2
                rango_dias = (fecha_fin_1 - fecha_inicio_1).days
                fecha_inicio_2 = fecha_inicio_1.replace(year=fecha_inicio_1.year - 1)
                fecha_fin_2 = fecha_fin_1.replace(year=fecha_fin_1.year - 1)
            else:
                # Fechas explícitas del periodo 2
                fecha_inicio_2_str = request.query_params.get('fecha_inicio_2')
                fecha_fin_2_str = request.query_params.get('fecha_fin_2')
                
                if fecha_inicio_2_str and fecha_fin_2_str:
                    fecha_inicio_2 = datetime.strptime(fecha_inicio_2_str, '%Y-%m-%d').date()
                    fecha_fin_2 = datetime.strptime(fecha_fin_2_str, '%Y-%m-%d').date()
                    
                    if fecha_inicio_2 > fecha_fin_2:
                        return Response({
                            "success": False,
                            "detail": "La fecha de inicio del periodo 2 debe ser menor o igual a la fecha de fin"
                        }, status=status.HTTP_400_BAD_REQUEST)
            
            return fecha_inicio_1, fecha_fin_1, fecha_inicio_2, fecha_fin_2, comparar_periodo_anterior
            
        except ValueError as e:
            return Response({
                "success": False,
                "detail": f"Formato de fecha inválido. Use YYYY-MM-DD: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)

    def obtener_datos_periodo(self, fecha_inicio, fecha_fin):
        """Obtiene todos los datos necesarios para un periodo específico"""
        # Facturas nacionales pagadas
        facturas = FacturaUnica.objects.filter(
            fecha_compra__range=(fecha_inicio, fecha_fin),
            estado_factura='PA'  # Estado pagada
        ).select_related('id_persona_proveedor')
        
        # TRM diario
        trm_diario = TRM.objects.filter(
            fecha_registro__range=(fecha_inicio, fecha_fin)
        ).order_by('fecha_registro')
        
        # Bolsa NY diario
        bolsa_ny_diario = BolsaNY.objects.filter(
            fecha_registro__range=(fecha_inicio, fecha_fin)
        ).order_by('fecha_registro')
        
        return {
            'facturas': facturas,
            'trm_diario': trm_diario,
            'bolsa_ny_diario': bolsa_ny_diario,
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin
        }

    def generar_filas_mensuales(self, datos_periodo_1, datos_periodo_2, comparar_periodo_anterior):
        """Genera las filas mensuales con datos de ambos periodos"""
        filas = []
        
        # Generar filas para todos los meses (1-12)
        for mes in range(1, 13):
            # Datos del periodo 1 (izquierda)
            datos_izq = self.calcular_datos_mes(datos_periodo_1, mes)
            
            # Datos del periodo 2 (derecha)
            datos_der = None
            if datos_periodo_2:
                datos_der = self.calcular_datos_mes(datos_periodo_2, mes)
            else:
                # Si no hay periodo 2, crear datos vacíos
                datos_der = {
                    'nal_cop': 0,
                    'usd_ton_nal': 0.0,
                    'usd_ton_ny': 0.0,
                    'trm_prom_cop': 0.0
                }
            
            # Calcular diferencia porcentual solo si hay datos en ambos periodos
            dif_porcentaje = None
            if datos_periodo_2 and datos_izq['usd_ton_nal'] > 0 and datos_der['usd_ton_ny'] > 0:
                try:
                    dif_porcentaje = ((datos_izq['usd_ton_nal'] - datos_der['usd_ton_ny']) / datos_der['usd_ton_ny']) * 100
                    dif_porcentaje = round(dif_porcentaje, 1)
                except (ZeroDivisionError, TypeError):
                    dif_porcentaje = None
            
            # Agregar diferencia porcentual al periodo izquierdo
            if dif_porcentaje is not None:
                datos_izq['dif_porcentaje'] = dif_porcentaje
            
            fila = {
                "mes": mes,
                "label": mes_en_letras(mes)[:3].upper(),
                "anio_izq": datos_izq,
                "anio_der": datos_der
            }
            
            filas.append(fila)
        
        return filas

    def calcular_datos_mes(self, datos_periodo, mes):
        """Calcula los datos para un mes específico de un periodo"""
        fecha_inicio = datos_periodo['fecha_inicio']
        fecha_fin = datos_periodo['fecha_fin']
        
        # Filtrar facturas del mes
        facturas_mes = datos_periodo['facturas'].filter(
            fecha_compra__month=mes,
            fecha_compra__year__range=(fecha_inicio.year, fecha_fin.year)
        )
        
        # Calcular totales de facturas
        total_valor_neto = facturas_mes.aggregate(
            total=Sum('valor_neto')
        )['total'] or Decimal('0')
        
        total_kilos = facturas_mes.aggregate(
            total=Sum('total_kilos')
        )['total'] or Decimal('0')
        
        # TRM promedio del mes
        trm_mes = datos_periodo['trm_diario'].filter(
            fecha_registro__month=mes,
            fecha_registro__year__range=(fecha_inicio.year, fecha_fin.year)
        )
        trm_prom_cop = trm_mes.aggregate(
            promedio=Avg('precio_trm')
        )['promedio'] or Decimal('0')
        
        # Bolsa NY promedio del mes
        bolsa_ny_mes = datos_periodo['bolsa_ny_diario'].filter(
            fecha_registro__month=mes,
            fecha_registro__year__range=(fecha_inicio.year, fecha_fin.year)
        )
        usd_ton_ny = bolsa_ny_mes.aggregate(
            promedio=Avg('precio_cierre')
        )['promedio'] or Decimal('0')
        
        # Calcular precio nacional en USD/TON
        usd_ton_nal = Decimal('0')
        if total_kilos > 0 and trm_prom_cop > 0:
            # Convertir de kg a ton (dividir por 1000)
            # precio_nal_cop_kg = total_valor_neto / total_kilos
            # usd_ton_nal = (precio_nal_cop_kg / trm_prom_cop) * 1000
            precio_nal_cop_kg = total_valor_neto / total_kilos
            usd_ton_nal = (precio_nal_cop_kg / trm_prom_cop) * 1000
        
        return {
            'nal_cop': int(total_valor_neto),
            'usd_ton_nal': round(float(usd_ton_nal), 3),
            'usd_ton_ny': round(float(usd_ton_ny), 3),
            'trm_prom_cop': round(float(trm_prom_cop), 1)
        }

    def calcular_resumen_anual(self, datos_periodo_1, datos_periodo_2, comparar_periodo_anterior):
        """Calcula el resumen anual para ambos periodos"""
        resumen = {}
        
        # Resumen del periodo 1
        anio_1 = datos_periodo_1['fecha_inicio'].year
        resumen[str(anio_1)] = self.calcular_resumen_periodo(datos_periodo_1)
        
        # Resumen del periodo 2 (si existe)
        if datos_periodo_2:
            anio_2 = datos_periodo_2['fecha_inicio'].year
            resumen[str(anio_2)] = self.calcular_resumen_periodo(datos_periodo_2)
        
        return resumen

    def calcular_resumen_periodo(self, datos_periodo):
        """Calcula el resumen para un periodo específico"""
        facturas = datos_periodo['facturas']
        trm_diario = datos_periodo['trm_diario']
        bolsa_ny_diario = datos_periodo['bolsa_ny_diario']
        
        # Total nacional en COP
        total_nal_cop = facturas.aggregate(
            total=Sum('valor_neto')
        )['total'] or Decimal('0')
        
        # Promedio TRM
        prom_trm_cop = trm_diario.aggregate(
            promedio=Avg('precio_trm')
        )['promedio'] or Decimal('0')
        
        # Promedio Bolsa NY
        prom_usd_ton_ny = bolsa_ny_diario.aggregate(
            promedio=Avg('precio_cierre')
        )['promedio'] or Decimal('0')
        
        # Promedio USD/TON nacional
        prom_usd_ton_nal = Decimal('0')
        if prom_trm_cop > 0:
            # Calcular promedio ponderado de precios nacionales
            total_kilos = facturas.aggregate(
                total=Sum('total_kilos')
            )['total'] or Decimal('0')
            
            if total_kilos > 0:
                precio_promedio_cop_kg = total_nal_cop / total_kilos
                prom_usd_ton_nal = (precio_promedio_cop_kg / prom_trm_cop) * 1000
        
        return {
            "total_nal_cop": int(total_nal_cop),
            "prom_usd_ton_nal": round(float(prom_usd_ton_nal), 3),
            "prom_usd_ton_ny": round(float(prom_usd_ton_ny), 3),
            "prom_trm_cop": round(float(prom_trm_cop), 1)
        }
