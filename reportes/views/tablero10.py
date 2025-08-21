from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Q, F, Case, When, Value, IntegerField, Subquery, OuterRef
from django.utils import timezone
from decimal import Decimal

from recaudos.models.recaudos_models import FacturaUnica, PorcentajesCobro, FechasCierre
from recaudos.models.acuerdos_pago_models import SolicitudAcuerdosPago, DetalleAcuerdoPago, PlanesPago
from seguridad.models.transversal_models import Personas, TipoDocumento
from reportes.utils import formato_peso, formato_numero, CustomPagination


def calcular_dias_mora_e_intereses(factura, dias_pago_interes=None, dias_pago=None, tasa_interes_dian=None):
    """
    Calcula los días de mora e intereses para una factura específica.
    Optimizado para recibir parámetros precargados y evitar consultas por iteración.
    """
    try:
        dias_pago_interes_local = dias_pago_interes
        dias_pago_local = dias_pago
        if dias_pago_interes_local is None or dias_pago_local is None:
            dias_pago_interes_local = FechasCierre.objects.filter(cod_tipo_cobro_fecha="CF").values_list('dias_pago_interes', flat=True).first()
            dias_pago_local = FechasCierre.objects.filter(cod_tipo_cobro_fecha="CF").values_list('dias_pago', flat=True).first()
        
        if dias_pago_interes_local is None or dias_pago_local is None:
            return 0, Decimal("0")
        
        mes_siguiente = factura.fecha_compra + relativedelta(months=1)
        try:
            fecha_limite_pago = mes_siguiente.replace(day=dias_pago_local)
        except ValueError:
            primer_dia_siguiente_mes = (mes_siguiente + relativedelta(months=1)).replace(day=1)
            fecha_limite_pago = primer_dia_siguiente_mes - timedelta(days=1)
        
        fecha_actual = timezone.now().date()
        fecha_limite_pago_date = fecha_limite_pago.date() if isinstance(fecha_limite_pago, datetime) else fecha_limite_pago
        dias_mora = max((fecha_actual - fecha_limite_pago_date).days, 0)
        
        intereses = Decimal("0")
        if fecha_actual > fecha_limite_pago_date:
            tasa = tasa_interes_dian
            if tasa is None:
                tasa = PorcentajesCobro.objects.filter(cod_tipo_cobro="PI").values_list('valor', flat=True).first()
            if tasa:
                intereses = (factura.cuota_fomento * tasa * dias_mora) / 365
        
        return dias_mora, intereses
    except Exception:
        return 0, Decimal("0")


class TableroAcuerdosPago(APIView):
    """
    Tablero 10: Vista para mostrar información detallada de acuerdos de pago
    con filtros y totales calculados
    """
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get(self, request):
        # Obtener parámetros de filtrado
        tipo_documento = request.query_params.get('tipo_documento', None)
        numero_documento = request.query_params.get('numero_documento', None)
        correo_electronico = request.query_params.get('correo_electronico', None)
        nombres = request.query_params.get('nombres', None)
        fecha_inicio_str = request.query_params.get('fecha_inicio', None)
        fecha_fin_str = request.query_params.get('fecha_fin', None)
        
        # Validar y convertir fechas
        fecha_inicio = None
        fecha_fin = None
        
        if fecha_inicio_str and fecha_fin_str:
            try:
                fecha_inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d").date()
                fecha_fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d").date()
            except ValueError as e:
                return Response({
                    "success": False,
                    "detail": f"Formato de fecha inválido. Use YYYY-MM-DD. Error específico: {str(e)}"
                }, status=status.HTTP_400_BAD_REQUEST)
        
        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
            return Response({
                "success": False,
                "detail": "La fecha de inicio no puede ser mayor que la fecha de fin."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Construir el queryset base
        queryset = FacturaUnica.objects.select_related(
            'id_persona_recaudador',
            'id_persona_proveedor', 
            'id_municipio_cacao',
            'id_departamento_cacao'
        ).filter(
            # Solo facturas que tienen acuerdos de pago
            detalleacuerdopago__isnull=False
        ).distinct()
        
        # Anotar estado de solicitud para evitar N+1
        estado_subquery = DetalleAcuerdoPago.objects.filter(
            id_factura_unica=OuterRef('pk')
        ).values('id_Solicitud_acuerdo_pago__estado')[:1]
        queryset = queryset.annotate(estado_acuerdo=Subquery(estado_subquery))
        
        # Aplicar filtros
        if tipo_documento:
            queryset = queryset.filter(
                Q(id_persona_recaudador__id_tipo_documento__codigo=tipo_documento) |
                Q(id_persona_proveedor__id_tipo_documento__codigo=tipo_documento)
            )
        
        if numero_documento:
            queryset = queryset.filter(
                Q(id_persona_recaudador__numero_documento__icontains=numero_documento) |
                Q(id_persona_proveedor__numero_documento__icontains=numero_documento)
            )
        
        if correo_electronico:
            queryset = queryset.filter(
                Q(id_persona_recaudador__email__icontains=correo_electronico) |
                Q(id_persona_proveedor__email__icontains=correo_electronico)
            )
        
        if nombres:
            queryset = queryset.filter(
                Q(id_persona_recaudador__primer_nombre__icontains=nombres) |
                Q(id_persona_recaudador__segundo_nombre__icontains=nombres) |
                Q(id_persona_recaudador__primer_apellido__icontains=nombres) |
                Q(id_persona_recaudador__segundo_apellido__icontains=nombres) |
                Q(id_persona_proveedor__primer_nombre__icontains=nombres) |
                Q(id_persona_proveedor__segundo_nombre__icontains=nombres) |
                Q(id_persona_proveedor__primer_apellido__icontains=nombres) |
                Q(id_persona_proveedor__segundo_apellido__icontains=nombres)
            )
        
        if fecha_inicio:
            queryset = queryset.filter(fecha_compra__date__gte=fecha_inicio)
        
        if fecha_fin:
            queryset = queryset.filter(fecha_compra__date__lte=fecha_fin)
        
        if not queryset.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron registros que coincidan con los filtros aplicados."
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Precargar constantes para evitar consultas dentro del bucle
        dias_pago_interes_cfg = FechasCierre.objects.filter(cod_tipo_cobro_fecha="CF").values_list('dias_pago_interes', flat=True).first()
        dias_pago_cfg = FechasCierre.objects.filter(cod_tipo_cobro_fecha="CF").values_list('dias_pago', flat=True).first()
        tasa_interes_dian_cfg = PorcentajesCobro.objects.filter(cod_tipo_cobro="PI").values_list('valor', flat=True).first()
        
        # Construir los datos de respuesta
        datos_tabla = []
        total_kilos = 0
        total_cuota_fomento = Decimal("0")
        total_intereses = Decimal("0")
        
        # Acumuladores por estado para construir "detalles"
        acumulados_por_estado = {}
        
        # Acumuladores por recaudador para construir "deudoresPorRecaudador"
        acumulados_por_recaudador = {}
        
        # Acumuladores por departamento y municipio
        acumulados_por_departamento = {}
        acumulados_por_municipio = {}

        # Acumuladores por edad de cartera
        rangos_edad_labels = [
            "0-15 días",
            "15-30 días",
            "31-45 días",
            "46-60 días",
            "61-75 días",
            "76-90 días",
            "+91 días",
        ]
        acumulados_por_edad = {label: {"intereses_sum": Decimal("0"), "cuota_sum": Decimal("0")} for label in rangos_edad_labels}
        
        def asignar_rango_por_edad(dias_mora_val):
            # 0-15 inclusive, luego intervalos abiertos por la izquierda y cerrados por la derecha
            if dias_mora_val <= 15:
                return "0-15 días"
            if 15 < dias_mora_val <= 30:
                return "15-30 días"
            if 30 < dias_mora_val <= 45:
                return "31-45 días"
            if 45 < dias_mora_val <= 60:
                return "46-60 días"
            if 60 < dias_mora_val <= 75:
                return "61-75 días"
            if 75 < dias_mora_val <= 90:
                return "76-90 días"
            return "+91 días"
        
        # Mapa de códigos a descripciones de estado
        estado_choices_dict = dict(SolicitudAcuerdosPago._meta.get_field('estado').choices)
        
        for factura in queryset:
            # Obtener información del recaudador
            recaudador = factura.id_persona_recaudador
            recaudador_nombre = f"{recaudador.razon_social or ''}".strip() or f"{recaudador.primer_nombre or ''} {recaudador.segundo_nombre or ''} {recaudador.primer_apellido or ''} {recaudador.segundo_apellido or ''}".strip()
            
            # Obtener información del proveedor
            proveedor = factura.id_persona_proveedor
            proveedor_nombre = f"{proveedor.primer_nombre or ''} {proveedor.segundo_nombre or ''} {proveedor.primer_apellido or ''} {proveedor.segundo_apellido or ''}".strip()
            
            # Calcular días de mora e intereses usando parámetros precargados
            dias_mora, valor_intereses = calcular_dias_mora_e_intereses(
                factura,
                dias_pago_interes=dias_pago_interes_cfg,
                dias_pago=dias_pago_cfg,
                tasa_interes_dian=tasa_interes_dian_cfg,
            )
            
            # Estado del acuerdo (anotado)
            estado_code = getattr(factura, 'estado_acuerdo', None)
            estado_acuerdo = estado_choices_dict.get(estado_code, "Sin Acuerdo") if estado_code else "Sin Acuerdo"
            
            # Registro fila
            registro = {
                "no_documento_recaudador": recaudador.numero_documento,
                "razon_social": recaudador_nombre,
                "no_factura_unica": factura.nro_factura_unica,
                "nit_proveedor": proveedor.numero_documento,
                "nombre_proveedor": proveedor_nombre,
                "municipio_procedencia_cacao": factura.id_municipio_cacao.nombre if factura.id_municipio_cacao else "",
                "departamento_procedencia_cacao": factura.id_departamento_cacao.nombre if factura.id_departamento_cacao else "",
                "kilos": factura.total_kilos,
                "precio_kilo": formato_numero(factura.valor_bruto / factura.total_kilos if factura.total_kilos > 0 else 0),
                "valor_bruto": formato_peso(factura.valor_bruto),
                "valor_cuota_fomento": formato_peso(factura.cuota_fomento),
                "valor_neto": formato_peso(factura.valor_neto),
                "dias_mora": dias_mora,
                "valor_intereses": formato_peso(valor_intereses),
                "estado_acuerdo_pago": estado_acuerdo
            }
            
            datos_tabla.append(registro)
            
            # Acumular totales globales
            total_kilos += factura.total_kilos
            total_cuota_fomento += factura.cuota_fomento
            total_intereses += valor_intereses
            
            # Acumular por estado para "detalles"
            if estado_acuerdo not in acumulados_por_estado:
                acumulados_por_estado[estado_acuerdo] = {
                    "valor_intereses_sum": Decimal("0"),
                    "valor_cuota_fomento_sum": Decimal("0"),
                    "dias_mora_sum": 0,
                    "conteo": 0,
                }
            acumulados_por_estado[estado_acuerdo]["valor_intereses_sum"] += valor_intereses
            acumulados_por_estado[estado_acuerdo]["valor_cuota_fomento_sum"] += factura.cuota_fomento
            acumulados_por_estado[estado_acuerdo]["dias_mora_sum"] += int(dias_mora)
            acumulados_por_estado[estado_acuerdo]["conteo"] += 1

            # Acumular por recaudador para "deudoresPorRecaudador"
            recaudador_key = recaudador.id_persona
            if recaudador_key not in acumulados_por_recaudador:
                acumulados_por_recaudador[recaudador_key] = {
                    "nombre": recaudador_nombre,
                    "intereses_sum": Decimal("0"),
                    "cuota_sum": Decimal("0"),
                }
            acumulados_por_recaudador[recaudador_key]["intereses_sum"] += valor_intereses
            acumulados_por_recaudador[recaudador_key]["cuota_sum"] += factura.cuota_fomento

            # Acumular por departamento
            depto = factura.id_departamento_cacao
            if depto:
                depto_key = depto.pk
                if depto_key not in acumulados_por_departamento:
                    acumulados_por_departamento[depto_key] = {
                        "nombre": depto.nombre,
                        "intereses_sum": Decimal("0"),
                        "cuota_sum": Decimal("0"),
                        "deudores_set": set(),
                    }
                acumulados_por_departamento[depto_key]["intereses_sum"] += valor_intereses
                acumulados_por_departamento[depto_key]["cuota_sum"] += factura.cuota_fomento
                acumulados_por_departamento[depto_key]["deudores_set"].add(proveedor.id_persona)

            # Acumular por municipio
            muni = factura.id_municipio_cacao
            if muni:
                muni_key = muni.pk
                if muni_key not in acumulados_por_municipio:
                    acumulados_por_municipio[muni_key] = {
                        "nombre": muni.nombre,
                        "intereses_sum": Decimal("0"),
                        "cuota_sum": Decimal("0"),
                        "deudores_set": set(),
                    }
                acumulados_por_municipio[muni_key]["intereses_sum"] += valor_intereses
                acumulados_por_municipio[muni_key]["cuota_sum"] += factura.cuota_fomento
                acumulados_por_municipio[muni_key]["deudores_set"].add(proveedor.id_persona)

            # Acumular por edad de cartera
            rango = asignar_rango_por_edad(int(dias_mora))
            acumulados_por_edad[rango]["intereses_sum"] += valor_intereses
            acumulados_por_edad[rango]["cuota_sum"] += factura.cuota_fomento
        
        # Preparar totales
        totales = {
            "total_kilos": formato_numero(total_kilos),
            "total_cuota_fomento": formato_peso(total_cuota_fomento),
            "total_intereses": formato_peso(total_intereses)
        }
        
        # Construir arreglo "detalles" con valores numéricos (no formateados)
        detalles = []
        for estado, acc in acumulados_por_estado.items():
            conteo = acc["conteo"] or 1
            promedio_dias_mora = int(round(acc["dias_mora_sum"] / conteo))
            detalles.append({
                "estado": estado,
                "valorIntereses": int(round(float(acc["valor_intereses_sum"]))),
                "valorCuotaFomento": int(round(float(acc["valor_cuota_fomento_sum"]))),
                "diasMora": promedio_dias_mora
            })
        
        # Construir arreglo "deudoresPorRecaudador" con valores numéricos (no formateados)
        deudores_por_recaudador = []
        for _id, acc in acumulados_por_recaudador.items():
            deudores_por_recaudador.append({
                "recaudador": acc["nombre"],
                "intereses": int(round(float(acc["intereses_sum"]))),
                "cuotaFomento": int(round(float(acc["cuota_sum"]))),
            })

        # Construir arreglo "porDepartamento"
        por_departamento = []
        for _id, acc in acumulados_por_departamento.items():
            intereses_val = int(round(float(acc["intereses_sum"])))
            cuota_val = int(round(float(acc["cuota_sum"])))
            por_departamento.append({
                "nombre": acc["nombre"],
                "intereses": intereses_val,
                "cuotaFomento": cuota_val,
                "totalMoroso": intereses_val + cuota_val,
                "deudores": len(acc["deudores_set"]) 
            })

        # Construir arreglo "porMunicipio"
        por_municipio = []
        for _id, acc in acumulados_por_municipio.items():
            intereses_val = int(round(float(acc["intereses_sum"])))
            cuota_val = int(round(float(acc["cuota_sum"])))
            por_municipio.append({
                "nombre": acc["nombre"],
                "intereses": intereses_val,
                "cuotaFomento": cuota_val,
                "totalMoroso": intereses_val + cuota_val,
                "deudores": len(acc["deudores_set"]) 
            })

        # Construir arreglo "carteraPorEdad"
        cartera_por_edad = []
        for label in rangos_edad_labels:
            acc = acumulados_por_edad[label]
            cartera_por_edad.append({
                "rango": label,
                "cuotaFomento": int(round(float(acc["cuota_sum"]))),
                "intereses": int(round(float(acc["intereses_sum"]))),
            })
        
        # Aplicar paginación
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(datos_tabla, request)
        
        if page is not None:
            return paginator.get_paginated_response({
                "success": True,
                "detail": f"Datos del tablero de acuerdos de pago obtenidos correctamente. Total registros: {len(datos_tabla)}",
                "data": {
                    "registros": page,
                    "totales": totales,
                    "detalles": detalles,
                    "deudoresPorRecaudador": deudores_por_recaudador,
                    "porDepartamento": por_departamento,
                    "porMunicipio": por_municipio,
                    "carteraPorEdad": cartera_por_edad,
                }
            })
        
        # Si no hay paginación, devolver todos los datos
        return Response({
            "success": True,
            "detail": "Datos del tablero de acuerdos de pago obtenidos correctamente.",
            "data": {
                "registros": datos_tabla,
                "totales": totales,
                "detalles": detalles,
                "deudoresPorRecaudador": deudores_por_recaudador,
                "porDepartamento": por_departamento,
                "porMunicipio": por_municipio,
                "carteraPorEdad": cartera_por_edad,
                "total_registros": len(datos_tabla)
            }
        }, status=status.HTTP_200_OK)


class TiposDocumentoView(APIView):
    """
    Vista auxiliar para obtener los tipos de documento disponibles
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        tipos_documento = TipoDocumento.objects.all().values('codigo', 'nombre')
        return Response({
            "success": True,
            "detail": "Tipos de documento obtenidos correctamente.",
            "data": list(tipos_documento)
        }, status=status.HTTP_200_OK)
