from io import BytesIO
from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from recaudos.models.acuerdos_pago_models import DetalleAcuerdoPago
from recaudos.models.documento_models import DocumentosGenerados
from recaudos.models.recaudos_models import FacturaUnica, CargueSicex, LiquidacionesFacturaUnica, PazYSalvo, PazYSalvoFacturas, PuertosExportacion
from recaudos.serializers.tipos_cacao_serializers import CargueSicexSerializer, FacturasCarteraSerializer, DatosRecaudadorSerializer, PazySalvoSerializer
from seguridad.models.seguridad_models import User
from seguridad.models.transversal_models import Departamento, Municipio, Personas
from django.utils.timezone import now
from django.db import transaction
import pandas as pd
from django.db.models import Max, Min, Count, Sum
from rest_framework.views import APIView
from django.forms import ValidationError
from recaudos.utils import Utils
from seguridad.utils import Util
from rest_framework.test import APIRequestFactory
from requests import Request
from rest_framework.test import APIRequestFactory
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from datetime import datetime, date
from rest_framework.pagination import PageNumberPagination
from rest_framework import generics

from seguridad.views.personas_views import CustomPagination


ALLOWED_EXCEL_EXTENSIONS = ["xlsx", "xls"]

factory = APIRequestFactory()

def obtener_url_documento(request, id_plantilla, variables):
# Simular el "request" como objeto que lleva los datos directamente
    class FakeRequest:
        def __init__(self, user, variables, id_documento=None):
            self.user = user
            self.data = {
                "id_plantilla_doc": id_plantilla,
                "variables": variables,
                "documento_generado": id_documento
            }

    fake_request = FakeRequest(request.user, variables, None)

    generador_documento = GeneradorDocumentosView()
    convertidor_documento = ConvertWordToPdfView()
    data_documento = generador_documento.borrador(fake_request)

    if data_documento:
        id_documento_generado = data_documento.data.get("id_documento_generado")
        documento_generado_word = data_documento.data.get("documento_generado")
        post_request = FakeRequest(request.user, variables, id_documento_generado)     
        respuesta = convertidor_documento.post(post_request)
        if respuesta.status_code != status.HTTP_201_CREATED:
            # Obtener la URL del archivo PDF generado
            # url_documento_pdf = respuesta.data['data'].get("id_documento_generado")
            # if url_documento_pdf:
            #     print("URL del documento PDF generado:", url_documento_pdf)
            #     return url_documento_pdf
            # else:
            #     raise ValidationError("No se pudo obtener la URL del documento PDF generado.")
            raise ValidationError("No se pudo obtener la URL del documento PDF generado.") 

        print("Documento generado:", documento_generado_word)
        print("ID Documento generado:", id_documento_generado)
        return id_documento_generado

    return "No se generó el documento"


class CargueMasivoSicexValidate(APIView):
    permission_classes = [IsAuthenticated]
        
    def validar_info_excel(self, df, tipo_cargue, fecha_inicio, fecha_fin):

        if df.empty:
            raise ValidationError("El archivo Excel está vacío.")
        
        if tipo_cargue == 'EXP':

            campos_requeridos = ['ADUANA EMBARQUE', 'AUTO EMBARQUE', 'CONTINENTE', 'DESCRIPCIÓN ARANCEL',
                                 'EMPRESA DECLARANTE/EXPORTADOR', 'EMPRESA IMPORTADOR','FECHA',
                                 'NIT', 'NO. DECLARACIÓN', 'PAÍS DESTINO', 'POSICIÓN',
                                 'TOTAL PESO NETO (KG)', 'TOTAL EN TONELADAS', 'TOTAL VALOR CIF (US$)',
                                 'TOTAL VALOR FOB (US$)', 'VÍA']
            
            for campo in campos_requeridos:
                if campo not in df.columns:
                    raise ValidationError(f"El archivo Excel debe contener la columna '{campo}'.")
                if df[campo].isnull().any():
                    raise ValidationError(f"La columna '{campo}' no puede tener valores nulos.")
            
        elif tipo_cargue == 'IMP':

            campos_requeridos = ['ADUANA', 'CIUDAD INGRESO', 'CONTINENTE ORIGEN', 'DEPTO. DESTINO',
                                 'DESCRIPCIÓN ARANCEL', 'EMPRESA DECLARANTE/IMPORTADOR', 'FECHA',
                                 'NIT', 'NO. DECLARACIÓN', 'PAÍS ORIGEN', 'POSICIÓN',
                                 'PROVEEDOR', 'TOTAL PESO BRUTO (KG)', 'TOTAL TONELADAS',
                                 'TOTAL VALOR CIF (US$)', 'TOTAL VALOR FOB (US$)', 'VÍA']
            
            for campo in campos_requeridos:
                if campo not in df.columns:
                    raise ValidationError(f"El archivo Excel debe contener la columna '{campo}'.")
                if df[campo].isnull().any():
                    raise ValidationError(f"La columna '{campo}' no puede tener valores nulos.")
                
        cant_registros = 0
        
        # Obtener cantidad de registros dentro del rango de fecha inicio y fecha fin
        if 'FECHA' in df.columns:
            df['FECHA'] = pd.to_datetime(df['FECHA'], errors='coerce')
            if fecha_inicio and fecha_fin:
                fecha_inicio = pd.to_datetime(fecha_inicio, errors='coerce')
                fecha_fin = pd.to_datetime(fecha_fin, errors='coerce')
                df = df[(df['FECHA'] >= fecha_inicio) & (df['FECHA'] <= fecha_fin)]
                cant_registros = len(df)

        if cant_registros == 0:
            raise ValidationError("No se encontraron registros dentro del rango de fechas especificado.")
        else:        
            return df, cant_registros
        
    def post(self, request):
        usuario = request.user
        tipo_cargue = request.data.get("tipo_cargue")
        archivo = request.FILES.get("archivo")
        fecha_inicio = request.data.get("fecha_inicio")
        fecha_fin = request.data.get("fecha_fin")
        tipo_cargue = tipo_cargue.upper() if tipo_cargue else None

        if not archivo:
            return Response({
                "success": False,
                "detail": "Debe adjuntar el archivo Excel."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Utils.validador_dato_tipo(tipo_cargue, "texto")
        try:
            Utils.validador_dato_tipo("texto", tipo_cargue)
            if tipo_cargue not in ['EXP', 'IMP']:
                raise ValueError("El tipo de cargue debe ser 'EXP' o 'IMP'.")
            Utils.validador_dato_tipo("fecha", fecha_inicio)
            Utils.validador_dato_tipo("fecha", fecha_fin)
        except ValueError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            Utils.validate_file(archivo, ALLOWED_EXCEL_EXTENSIONS)
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:

            df = pd.read_excel(archivo, header=0)
            df, cant_registros = self.validar_info_excel(df, tipo_cargue, fecha_inicio, fecha_fin)
        
        except Exception as e:
            return Response({
                "success": False,
                "detail": f"Error al leer el Excel: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)

        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        data = {
            "cantidad_registros": cant_registros,
            "tipo_cargue": tipo_cargue,
            "archivo": archivo.name,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin
        }

        # Si llegó hasta aquí, es porque todo va bien
        return Response({
            "success": True,
            "message": "Archivo validado correctamente",
            "data": data
        }, status=status.HTTP_200_OK)
    

class CargueMasivoSicexView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CargueSicexSerializer
        
    def get_consecutivo_sicex(self):
        try:
            return CargueSicex.objects.latest('consecutivo_sicex').consecutivo_sicex + 1
        except CargueSicex.DoesNotExist:
            return 1
        
    def create_cargue_sicex(self, archivo, tipo_cargue, consecutivo_sicex, usuario, fecha_inicio, fecha_fin):
        try:
            Utils.validate_file(archivo, ALLOWED_EXCEL_EXTENSIONS)
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            df = pd.read_excel(archivo, header=0)
            validate_info = CargueMasivoSicexValidate()
            df, cant_registros = validate_info.validar_info_excel(df, tipo_cargue, fecha_inicio, fecha_fin)
            print(cant_registros)
        except ValueError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "success": False,
                "detail": f"Error al leer el Excel: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            data = {
                "cod_tipo_cargue": tipo_cargue,
                "consecutivo_sicex": consecutivo_sicex,
                "id_persona_cargo": usuario.persona.id_persona
            }

            if tipo_cargue == 'EXP':
                # Procesar datos de exportación
                for _, fila in df.iterrows():
                    # Aquí se procesan los datos de exportación
                    data["aduana"] = fila["ADUANA EMBARQUE"]
                    data["auto_embarque"] = fila["AUTO EMBARQUE"]
                    data["continente"] = fila["CONTINENTE"]
                    data["descripcion_arancel"] = fila["DESCRIPCIÓN ARANCEL"]
                    data["empresa_declarante"] = fila["EMPRESA DECLARANTE/EXPORTADOR"]
                    data["empresa_importador"] = fila["EMPRESA IMPORTADOR"]
                    data["fecha"] = fila["FECHA"]
                    data["nit"] = fila["NIT"]
                    data["nro_declaracion"] = fila["NO. DECLARACIÓN"]
                    data["pais"] = fila["PAÍS DESTINO"]
                    data["posicion"] = fila["POSICIÓN"]
                    data["total_peso_neto"] = fila["TOTAL PESO NETO (KG)"]
                    data["total_toneladas"] = fila["TOTAL EN TONELADAS"]
                    data["total_valor_cif"] = fila["TOTAL VALOR CIF (US$)"]
                    data["total_valor_fob"] = fila["TOTAL VALOR FOB (US$)"]
                    data["via"] = fila["VÍA"]
                    data["ciudad_ingreso"] = ""
                    data["departamento_destino"] = ""
                    data["proveedor"] = "" 

                    serializer = self.serializer_class(data=data)
                    if serializer.is_valid():
                        serializer.save()
                    else:
                        raise ValidationError(serializer.errors)

            elif tipo_cargue == 'IMP':
                # Procesar datos de importación
                for _, fila in df.iterrows():
                    # Aquí se procesan los datos de importación
                    data["aduana"] = fila["ADUANA"]
                    data["ciudad_ingreso"] = fila["CIUDAD INGRESO"]
                    data["continente"] = fila["CONTINENTE ORIGEN"]
                    data["departamento_destino"] = fila["DEPTO. DESTINO"]
                    data["descripcion_arancel"] = fila["DESCRIPCIÓN ARANCEL"]
                    data["empresa_declarante"] = fila["EMPRESA DECLARANTE/IMPORTADOR"]
                    data["fecha"] = fila["FECHA"]
                    data["nit"] = fila["NIT"]
                    data["nro_declaracion"] = fila["NO. DECLARACIÓN"]
                    data["pais"] = fila["PAÍS ORIGEN"]
                    data["posicion"] = fila["POSICIÓN"]
                    data["proveedor"] = fila["PROVEEDOR"]
                    data["total_peso_neto"] = fila["TOTAL PESO BRUTO (KG)"]
                    data["total_toneladas"] = fila["TOTAL TONELADAS"]
                    data["total_valor_cif"] = fila["TOTAL VALOR CIF (US$)"]
                    data["total_valor_fob"] = fila["TOTAL VALOR FOB (US$)"]
                    data["via"] = fila["VÍA"]
                    data["auto_embarque"] = "N/A"
                    data["empresa_importador"] = ""

                    serializer = self.serializer_class(data=data)
                    if serializer.is_valid():
                        serializer.save()
                    else:
                        raise ValidationError(serializer.errors)
            
            return cant_registros
                    
        except Exception as e:
            raise ValidationError(f"Error al crear el registro: {str(e)}")

    @transaction.atomic
    def post(self, request):

        usuario = request.user
        tipo_cargue = request.data.get("tipo_cargue")
        archivo = request.FILES.get("archivo")
        fecha_inicio = request.data.get("fecha_inicio")
        fecha_fin = request.data.get("fecha_fin")
        tipo_cargue = tipo_cargue.upper() if tipo_cargue else None

        try:
            Utils.validador_dato_tipo("texto", tipo_cargue)
            if tipo_cargue not in ['EXP', 'IMP']:
                raise ValueError("El tipo de cargue debe ser 'EXP' o 'IMP'.")
            Utils.validador_dato_tipo("fecha", fecha_inicio)
            Utils.validador_dato_tipo("fecha", fecha_fin)
        except ValueError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        if not tipo_cargue:
            return Response({
                "success": False,
                "detail": "El tipo de cargue es obligatorio."
            }, status=status.HTTP_400_BAD_REQUEST)

        if not archivo:
            return Response({
                "success": False,
                "detail": "Debe adjuntar el archivo Excel."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            consecutivo_sicex = self.get_consecutivo_sicex()
            cant_registros = self.create_cargue_sicex(archivo, tipo_cargue, consecutivo_sicex, usuario, fecha_inicio, fecha_fin)  
        except Exception as e:
            # Manejo de errores
            print(f"Error al procesar el archivo: {str(e)}")
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
                
        return Response({
            "success": True,
            "detail": f"Se procesaron exitosamente {cant_registros} registros.",
        }, status=status.HTTP_201_CREATED)
    

class SicexListView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CargueSicexSerializer

    def get(self, request, consecutivo):        

        cargues_sicex = CargueSicex.objects.all()
        if consecutivo:
            cargues_sicex = cargues_sicex.filter(consecutivo_sicex=consecutivo)
        else:
            raise ValidationError("El consecutivo sicex es obligatorio.")
        
        serializer = self.serializer_class(cargues_sicex, many=True)
        if not cargues_sicex:
            return Response({
                "success": False,
                "detail": "No se encontraron registros."
            }, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            "success": True,
            "detail": "Registros encontrados.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
        

class UpdateCargueMasivoSicexView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CargueSicexSerializer

    def delete_sicex(self, consecutivo):
        try:
            cargue_sicex = CargueSicex.objects.filter(consecutivo_sicex=consecutivo)
            cargue_sicex.delete()
            return Response({
                "success": True,
                "detail": "Cargue eliminado exitosamente."
            }, status=status.HTTP_204_NO_CONTENT)
        except CargueSicex.DoesNotExist:
            return Response({
                "success": False,
                "detail": "Cargue no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, consecutivo):
        
        cargue_sicex_old = CargueSicex.objects.filter(consecutivo_sicex=consecutivo).first()
        if not cargue_sicex_old:
            return Response({
                "success": False,
                "detail": "Cargue no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)

        archivo = request.FILES.get("archivo")
        fecha_inicio = request.data.get("fecha_inicio")
        fecha_fin = request.data.get("fecha_fin")
        tipo_cargue = cargue_sicex_old.cod_tipo_cargue
        consecutivo_sicex = cargue_sicex_old.consecutivo_sicex

        self.delete_sicex(consecutivo)

        if not archivo:
            return Response({
                "success": False,
                "detail": "Debe adjuntar el archivo Excel."
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            create_cargue = CargueMasivoSicexView()
            cant_registros = create_cargue.create_cargue_sicex(archivo, tipo_cargue, consecutivo_sicex, request.user, fecha_inicio, fecha_fin)
            return Response({
                "success": True,
                "detail": f"Se procesaron exitosamente {cant_registros} registros.",
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class SicexCargueDownloadView(APIView):

    def get(self, request, consecutivo):
        cargue_sices = CargueSicex.objects.filter(consecutivo_sicex=consecutivo)
        if not cargue_sices.exists():
            raise ValidationError("No se encontraron registros para el consecutivo proporcionado.")
        
        data = []
        header = []
         
        # Crear un DataFrame de pandas a partir de los datos
        if cargue_sices[0].cod_tipo_cargue == 'EXP':
            header = ['ADUANA EMBARQUE', 'AUTO EMBARQUE', 'CONTINENTE', 'DESCRIPCIÓN ARANCEL',
                      'EMPRESA DECLARANTE/EXPORTADOR', 'EMPRESA IMPORTADOR','FECHA',
                      'NIT', 'NO. DECLARACIÓN', 'PAÍS DESTINO', 'POSICIÓN',
                      'TOTAL PESO NETO (KG)', 'TOTAL EN TONELADAS', 'TOTAL VALOR CIF (US$)',
                      'TOTAL VALOR FOB (US$)', 'VÍA']
            for cargue in cargue_sices:
                data.append([
                    cargue.aduana,
                    cargue.auto_embarque,
                    cargue.continente,
                    cargue.descripcion_arancel,
                    cargue.empresa_declarante,
                    cargue.empresa_importador,
                    cargue.fecha.strftime('%Y-%m-%d'),
                    cargue.nit,
                    cargue.nro_declaracion,
                    cargue.pais,
                    cargue.posicion,
                    cargue.total_peso_neto,
                    cargue.total_toneladas,
                    cargue.total_valor_cif,
                    cargue.total_valor_fob,
                    cargue.via
                ])
            
        elif cargue_sices[0].cod_tipo_cargue == 'IMP':
            header = ['ADUANA', 'CIUDAD INGRESO', 'CONTINENTE ORIGEN', 'DEPTO. DESTINO',
                      'DESCRIPCIÓN ARANCEL', 'EMPRESA DECLARANTE/IMPORTADOR', 'FECHA',
                      'NIT', 'NO. DECLARACIÓN', 'PAÍS ORIGEN', 'POSICIÓN',
                      'PROVEEDOR', 'TOTAL PESO BRUTO (KG)', 'TOTAL TONELADAS',
                      'TOTAL VALOR CIF (US$)', 'TOTAL VALOR FOB (US$)', 'VÍA']
            for cargue in cargue_sices:
                data.append([
                    cargue.aduana,
                    cargue.ciudad_ingreso,
                    cargue.continente,
                    cargue.departamento_destino,
                    cargue.descripcion_arancel,
                    cargue.empresa_declarante,
                    cargue.fecha.strftime('%Y-%m-%d'),
                    cargue.nit,
                    cargue.nro_declaracion,
                    cargue.pais,
                    cargue.posicion,
                    cargue.proveedor,
                    cargue.total_peso_neto,
                    cargue.total_toneladas,
                    cargue.total_valor_cif,
                    cargue.total_valor_fob,
                    cargue.via
                ])

        df = pd.DataFrame(data, columns=header)
        output = BytesIO()
        df.to_excel(output, index=False, engine='openpyxl')
        output.seek(0) 
        filename = f"resumen_sicex_{consecutivo}.xlsx"
        response = HttpResponse(output, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename={filename}'
        return response


class SicexResumenView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        # Obtener los parámetros de fecha de inicio y fin del request
        fecha_inicio = request.query_params.get('fecha_inicio_cargue')
        fecha_fin = request.query_params.get('fecha_fin_cargue')
        tipo_cargue = request.query_params.get('tipo_cargue')
        tipo_cargue = tipo_cargue.upper() if tipo_cargue else None
        cargue_sicex = CargueSicex.objects.all()

        try:
            if fecha_inicio and fecha_fin:
                Utils.validador_dato_tipo("fecha", fecha_inicio)
                Utils.validador_dato_tipo("fecha", fecha_fin)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                
                cargue_sicex = cargue_sicex.filter(fecha_cargue__range=[fecha_inicio, fecha_fin])

                if not cargue_sicex.exists():
                    return Response({
                        "success": False,
                        "detail": "No se encontraron registros dentro del rango de fechas especificado."
                    }, status=status.HTTP_404_NOT_FOUND)
            
            if tipo_cargue:
                Utils.validador_dato_tipo("texto", tipo_cargue)
                if tipo_cargue not in ['EXP', 'IMP']:
                    raise ValueError("El tipo de cargue debe ser 'EXP' o 'IMP'.")
                cargue_sicex = cargue_sicex.filter(cod_tipo_cargue=tipo_cargue)
        
        except ValueError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except ValidationError as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            resumen = (
                cargue_sicex.values('consecutivo_sicex')
                .annotate(
                    fecha_cargue=Min('fecha_cargue'),
                    tipo_cargue=Max('cod_tipo_cargue'),
                    fecha_inicial=Min('fecha'),
                    fecha_final=Max('fecha'),
                    cantidad_registros=Count('id_cargue_sicex'),
                )
                .order_by('consecutivo_sicex')
            )
            # Agregar una valor de archivo vacío a cada elemento del resumen
            for item in resumen:
                if item['tipo_cargue'] == 'EXP':
                    item['nombre_tipo_cargue'] = 'Exportación'
                elif item['tipo_cargue'] == 'IMP':
                    item['nombre_tipo_cargue'] = 'Importación'
                    
                item['archivo'] = ""

            # Agregar la URL de descarga en vez del archivo en sí
            for item in resumen:
                item['archivo'] = request.build_absolute_uri(
                    f"/api/cartera/sicex-cargue/resumen/{item['consecutivo_sicex']}/archivo/"
                )
            
            #Filtrar por fechas 

            return Response({
                "success": True,
                "detail": "Resumen de cargues SICEX",
                "data": resumen
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# class CarteraInternoView(generics.ListAPIView):
#     serializer_class = FacturasCarteraSerializer
#     permission_classes = [IsAuthenticated]
#     pagination_class = CustomPagination

#     def get_totales(self, facturas_data):
#         # Obtener los totales de las facturas
#         total_cartera = {
#             'total_kilos': 0,
#             'total_cuota_fomento': 0,
#             'total_interes': 0
#         }
#         for factura in facturas_data:
#             # Sumar los valores de cada factura al total
#             total_cartera['total_kilos'] += float(factura['total_kilos'])
#             total_cartera['total_cuota_fomento'] += float(factura['cuota_fomento'])
#             total_cartera['total_interes'] += float(factura['valor_intereses'])
        
#         print(total_cartera["total_kilos"])
#         return total_cartera

#     def get_facturas_pagadas(self):
#         try:
#             # Obtener las liquidaciones con estado "P" (Pagado)
#             liquidaciones = LiquidacionesFacturaUnica.objects.filter(cod_estado="P").values('id_liq_factura_unica')

#             # Obtener las facturas pagadas asociadas a esas liquidaciones
#             facturas_pagadas = FacturaUnica.objects.filter(id_liq_factura_unica__in=liquidaciones).values('id_factura_unica')

#             return facturas_pagadas
#         except LiquidacionesFacturaUnica.DoesNotExist:
#             return None
#         except FacturaUnica.DoesNotExist:
#             return None

#     def get(self, request):

#         # Obtener los parámetros de fecha de inicio y fin del request
#         fecha_inicio = request.query_params.get('fecha_inicio')
#         fecha_fin = request.query_params.get('fecha_fin')
#         numero_documento = request.query_params.get('numero_documento')

#         facturas_unicas = FacturaUnica.objects.filter(id_porcentaje_cobro=2).order_by('-fecha_creacion')

#         facturas_pagadas = self.get_facturas_pagadas()
        
#         if facturas_pagadas:
#             facturas_unicas = facturas_unicas.exclude(id_factura_unica__in=facturas_pagadas)

#         try:
#             if fecha_inicio and fecha_fin:
#                 Utils.validador_dato_tipo("fecha", fecha_inicio)
#                 Utils.validador_dato_tipo("fecha", fecha_fin)
#                 if fecha_inicio > fecha_fin:
#                     raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                
#                 # Filtrar facturas por rango de fechas
#                 facturas_unicas = facturas_unicas.filter(
#                     fecha_compra__gte=fecha_inicio,
#                     fecha_compra__lte=fecha_fin
#                 )

#                 if not facturas_unicas.exists():
#                     return Response({
#                         "success": False,
#                         "detail": "No se encontraron registros dentro del rango de fechas especificado."
#                     }, status=status.HTTP_404_NOT_FOUND)
                
#             if numero_documento:
#                 # Validar el número de documento
#                 Utils.validador_dato_tipo("entero", numero_documento)

#                 persona = Personas.objects.filter(numero_documento=numero_documento).first()
#                 facturas_unicas = facturas_unicas.filter(id_persona_recaudador=persona.id_persona) if persona else facturas_unicas.filter(id_persona_recaudador__isnull=True)

#                 if not facturas_unicas.exists():
#                     return Response({
#                         "success": False,
#                         "detail": "No se encontraron registros con el número de identificación especificado."
#                     }, status=status.HTTP_404_NOT_FOUND)

#         except ValueError as e:
#             return Response({
#                 "success": False,
#                 "detail": str(e)
#             }, status=status.HTTP_400_BAD_REQUEST)
#         except ValidationError as e:
#             return Response({
#                 "success": False,
#                 "detail": str(e)
#             }, status=status.HTTP_400_BAD_REQUEST)
        
#         serializer = self.serializer_class(facturas_unicas, many=True)
#         data = serializer.data

#         for item in data:
#             item['archivo'] = Util.obtener_archivos("https://aws-fedecacao-2025.s3.sa-east-1.amazonaws.com/documentos_pdf/5a376ddb-8727-460f-9c93-1bf7c87aa082.pdf")
            
#          # Configurar la paginación
#         paginator = PageNumberPagination()
#         paginator.page_size = 10  # Número de elementos por página
#         paginated_data = paginator.paginate_queryset(data, request)

#         page = self.paginate_queryset(facturas_unicas)
#         if page is not None:
#             serializer = self.get_serializer(page, many=True)
#             return self.get_paginated_response(serializer.data)

#         serializer = self.get_serializer(facturas_unicas, many=True)

#         return Response({
#             'success': True,
#             'detail': 'Se encontraron las siguientes facturas',
#             'totales': self.get_totales(serializer.data),
#             'data': serializer.data
#         }, status=status.HTTP_200_OK)


# class CarteraExternoView(APIView):
#     serializer_class = FacturasCarteraSerializer
#     permission_classes = [IsAuthenticated]

#     def get_totales(self, facturas_data):
#         # Obtener los totales de las facturas
#         total_cartera = {
#             'total_kilos': 0,
#             'total_cuota_fomento': 0,
#             'total_interes': 0
#         }
#         for factura in facturas_data:
#             # Sumar los valores de cada factura al total
#             total_cartera['total_kilos'] += float(factura['total_kilos'])
#             total_cartera['total_cuota_fomento'] += float(factura['cuota_fomento'])
#             total_cartera['total_interes'] += float(factura['valor_intereses'])
        
#         print(total_cartera["total_kilos"])
#         return total_cartera

#     def get_facturas_pagadas(self):
#         try:
#             # Obtener las liquidaciones con estado "P" (Pagado)
#             liquidaciones = LiquidacionesFacturaUnica.objects.filter(cod_estado="P").values('id_liq_factura_unica')

#             # Obtener las facturas pagadas asociadas a esas liquidaciones
#             facturas_pagadas = FacturaUnica.objects.filter(id_liq_factura_unica__in=liquidaciones).values('id_factura_unica')

#             return facturas_pagadas
#         except LiquidacionesFacturaUnica.DoesNotExist:
#             return None
#         except FacturaUnica.DoesNotExist:
#             return None

#     def get(self, request):

#         # Obtener los parámetros de fecha de inicio y fin del request
#         fecha_inicio = request.query_params.get('fecha_inicio')
#         fecha_fin = request.query_params.get('fecha_fin')
        
#         persona_id = request.user.persona.id_persona
#         persona = Personas.objects.filter(id_persona=persona_id).first()

#         facturas_unicas = FacturaUnica.objects.filter(id_persona_recaudador=persona.id_persona).filter(id_porcentaje_cobro=2).order_by('-fecha_creacion')

#         if not facturas_unicas.exists():
#             return Response({
#                 "success": False,
#                 "detail": "No se encontraron registros para el usuario."
#             }, status=status.HTTP_404_NOT_FOUND)

#         facturas_pagadas = self.get_facturas_pagadas()
        
#         if facturas_pagadas:
#             facturas_unicas = facturas_unicas.exclude(id_factura_unica__in=facturas_pagadas)
            

#         try:
#             if fecha_inicio or fecha_fin:
#                 # Validar que las fechas sean correctas
#                 for fecha in [fecha_inicio, fecha_fin]:
#                     Utils.validador_dato_tipo("fecha", fecha)

#                 # Validar rango correcto
#                 if fecha_inicio > fecha_fin:
#                     raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")

#                 # Filtrar facturas por rango de fechas
#                 facturas_unicas = facturas_unicas.filter(
#                     fecha_compra__gte=fecha_inicio,
#                     fecha_compra__lte=fecha_fin
#                 )

#                 if not facturas_unicas.exists():
#                     return Response({
#                         "success": False,
#                         "detail": "No se encontraron registros dentro del rango de fechas especificado."
#                     }, status=status.HTTP_404_NOT_FOUND)

#         except (ValueError, ValidationError) as e:
#             return Response({
#                 "success": False,
#                 "detail": str(e)
#             }, status=status.HTTP_400_BAD_REQUEST)


#         serializer = self.serializer_class(facturas_unicas, many=True)
#         if not serializer.data:
#             return Response({
#                 "success": False,
#                 "detail": "No se encontraron registros."
#             }, status=status.HTTP_404_NOT_FOUND)
        
#         data = serializer.data

#         tasa_dian = '22.89'
#         fecha_actual = now().date()
        
#         mes_actual_letra = datetime.now().strftime('%B').capitalize()
#         meses_espanol = {
#             'January': 'Enero', 'February': 'Febrero', 'March': 'Marzo', 'April': 'Abril',
#             'May': 'Mayo', 'June': 'Junio', 'July': 'Julio', 'August': 'Agosto',
#             'September': 'Septiembre', 'October': 'Octubre', 'November': 'Noviembre', 'December': 'Diciembre'
#         }
#         mes_actual_letra = meses_espanol.get(mes_actual_letra, mes_actual_letra)

#         for item in data:
#             print("Factura ID:", item['id_factura_unica'])

#             dias_mora = item['dias_mora'] if item['dias_mora'] else 0
#             meses_mora = dias_mora / 30 if dias_mora > 0 else 0
#             agnos_mora = dias_mora / 365 if dias_mora > 0 else 0

#             # Convertir la fecha de compra a un objeto datetime
#             fecha_compra_str = item['fecha_compra'].split('T')[0] if item['fecha_compra'] else None
#             fecha_compra = datetime.strptime(fecha_compra_str, '%Y-%m-%d').date() if fecha_compra_str else None
           
#             if fecha_compra is None:
#                 raise ValidationError("La fecha de compra no es válida.")
#             mes_compra = fecha_compra.month + 1 if fecha_compra.month < 12 else 1
#             anio_compra = fecha_compra.year if mes_compra > 1 else fecha_compra.year + 1
#             fecha_limite_pago = datetime(anio_compra, mes_compra, 10).date()

#             variables = {
#                 "fechadepago": str(fecha_actual),
#                 "NOMBRERECAUDADOR": item["razon_social_recaudador"],
#                 "fcompra": str(fecha_compra),
#                 "tasa": tasa_dian,
#                 "agnos": agnos_mora,
#                 "VALORTOTALINTERESES": str(item["valor_intereses"]),
#                 "valorcuota": str(item["cuota_fomento"]),
#                 "numeromesesmora": str(meses_mora),
#                 "ndias": str(dias_mora),
#                 "nfactura": str(item["nro_factura_unica"]),
#                 "fechadevencimiento": str(fecha_limite_pago),
#                 "numerodiasmora": str(dias_mora),
#                 "mesenletras": mes_actual_letra,
#                 "Ndocumento": str(item["nro_documento_recaudador"]),
#                 "valorinteres": str(item["valor_intereses"])
#             }
#             print(variables)
#             url_documento = obtener_url_documento(request, 32, variables)
#             item['archivo'] = Util.obtener_archivos(url_documento)

            
#         # Configurar la paginación
#         paginator = PageNumberPagination()
#         paginator.page_size = 10  # Número de elementos por página
#         paginated_data = paginator.paginate_queryset(data, request)

#         return paginator.get_paginated_response({
#             'success': True,
#             'detail': 'Se encontraron las siguientes facturas',
#             'totales': self.get_totales(serializer.data),
#             'data': paginated_data
#         })


class CarteraDownloadView(APIView):
    serializer_class = FacturasCarteraSerializer

    def get(self, request, factura_id, user_id, *args, **kwargs):
        print("Factura ID:", factura_id)
        print("Usuario:", user_id)

        # Validar el ID de la factura
        if not factura_id or not user_id:
            return Response({
                "success": False,
                "detail": "El ID de la factura y el ID del usuario son obligatorios."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Obtener el usuario autenticado
        user = User.objects.filter(id_usuario=user_id).first()
        if not user:
            return Response({
                "success": False,
                "detail": "Usuario no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Agregar el usuario a la solicitud
        request.user = user

        # Obtener la factura por su ID
        factura = FacturaUnica.objects.filter(id_factura_unica=factura_id).first()
        if not factura:
            return Response({
                "success": False,
                "detail": "Factura no encontrada."
            }, status=status.HTTP_404_NOT_FOUND)
        
        tasa_dian = '22.89'
        fecha_actual = now().date()
        mes_actual_letra = datetime.now().strftime('%B')
        meses_es = {
            'January': 'Enero', 'February': 'Febrero', 'March': 'Marzo', 'April': 'Abril',
            'May': 'Mayo', 'June': 'Junio', 'July': 'Julio', 'August': 'Agosto',
            'September': 'Septiembre', 'October': 'Octubre', 'November': 'Noviembre', 'December': 'Diciembre'
        }
        mes_actual_letra = meses_es.get(mes_actual_letra, mes_actual_letra)

        serializer = self.serializer_class(factura, many=False)
        data = serializer.data

 
        dias_mora = data['dias_mora'] or 0
        meses_mora = dias_mora / 30
        agnos_mora = dias_mora / 365

        fecha_str = data['fecha_compra'].split('T')[0] if data['fecha_compra'] else None
        fecha_compra = datetime.strptime(fecha_str, '%Y-%m-%d').date() if fecha_str else None
        if not fecha_compra:
            raise ValidationError("La fecha de compra no es válida.")

        mes_compra = fecha_compra.month + 1 if fecha_compra.month < 12 else 1
        anio_compra = fecha_compra.year if mes_compra > 1 else fecha_compra.year + 1
        fecha_limite = datetime(anio_compra, mes_compra, 10).date()

        variables = {
            "fechadepago": str(fecha_actual),
            "NOMBRERECAUDADOR": data["razon_social_recaudador"],
            "fcompra": str(fecha_compra),
            "tasa": tasa_dian,
            "agnos": agnos_mora,
            "VALORTOTALINTERESES": str(data["valor_intereses"]),
            "valorcuota": str(data["cuota_fomento"]),
            "numeromesesmora": str(meses_mora),
            "ndias": str(dias_mora),
            "nfactura": str(data["nro_factura_unica"]),
            "fechadevencimiento": str(fecha_limite),
            "numerodiasmora": str(dias_mora),
            "mesenletras": mes_actual_letra,
            "Ndocumento": str(data["nro_documento_recaudador"]),
            "valorinteres": str(data["valor_intereses"])
        }

        # Obtener el archivo asociado a la factura
        url_documento = obtener_url_documento(request, 32, variables)
        documento_generado = DocumentosGenerados.objects.filter(id_documento_generado=url_documento).first()
        if not documento_generado:
            return Response({
                "success": False,
                "detail": "Documento no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        archivo = Util.obtener_archivos(documento_generado.documento_generado.name)
        print(archivo)

        if not archivo:
            return Response({
                "success": False,
                "detail": "Archivo no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)

        # Devolver el archivo como respuesta

        return Response({
            "success": True,
            "detail": "Archivo encontrado.",
            "archivo": archivo
        }, status=status.HTTP_200_OK)


class BaseCarteraView:
    serializer_class = FacturasCarteraSerializer

    def get_totales(self, facturas_data):
        return {
            'total_kilos': sum(float(f['total_kilos']) for f in facturas_data),
            'total_cuota_fomento': sum(float(f['cuota_fomento']) for f in facturas_data),
            'total_interes': sum(float(f['valor_intereses']) for f in facturas_data),
        }

    def get_facturas_pagadas(self):
        liquidaciones = LiquidacionesFacturaUnica.objects.filter(cod_estado="P").values_list('id_liq_factura_unica', flat=True)
        return FacturaUnica.objects.filter(id_liq_factura_unica__in=liquidaciones).values_list('id_factura_unica', flat=True)

    def procesar_facturas(self, request, facturas_queryset):

        serializer = self.serializer_class(facturas_queryset, many=True)
        data = serializer.data

        for item in data:
            item['archivo'] = request.build_absolute_uri(
                    f"/api/cartera/cartera-consulta-download/{item['id_factura_unica']}/{request.user.id_usuario}/"
                )
            

        return data


class CarteraInternoView(generics.ListAPIView, BaseCarteraView):
    permission_classes = [IsAuthenticated]
    serializer_class = FacturasCarteraSerializer

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')
        numero_documento = request.query_params.get('numero_documento')

        facturas = FacturaUnica.objects.filter(id_porcentaje_cobro=2).order_by('-fecha_creacion')
        facturas_pagadas = self.get_facturas_pagadas()

        if facturas_pagadas:
            facturas = facturas.exclude(id_factura_unica__in=facturas_pagadas)

        try:
            if fecha_inicio and fecha_fin:
                Utils.validador_dato_tipo("fecha", fecha_inicio)
                Utils.validador_dato_tipo("fecha", fecha_fin)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")

                facturas = facturas.filter(fecha_compra__range=[fecha_inicio, fecha_fin])

            if numero_documento:
                Utils.validador_dato_tipo("entero", numero_documento)
                persona = Personas.objects.filter(numero_documento=numero_documento).first()
                facturas = facturas.filter(id_persona_recaudador=persona.id_persona) if persona else facturas.filter(id_persona_recaudador__isnull=True)

        except (ValueError, ValidationError) as e:
            return Response({"success": False, "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        if not facturas.exists():
            return Response({"success": False, "detail": "No se encontraron registros."}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(facturas, many=True)
        data = serializer.data
        for item in data:
            item['archivo'] = request.build_absolute_uri(
                    f"/api/cartera/cartera-consulta-download/{item['id_factura_unica']}/{request.user.id_usuario}/"
                )
            
         # Configurar la paginación
#         paginator = PageNumberPagination()
#         paginator.page_size = 10  # Número de elementos por página
#         paginated_data = paginator.paginate_queryset(data, request)

#         return paginator.get_paginated_response({
#             'success': True,
#             'detail': 'Se encontraron las siguientes facturas',
#             'totales': self.get_totales(serializer.data),
#             'data': paginated_data
#         })
            
        paginator = PageNumberPagination()
        paginator.page_size = 10  # Número de elementos por página
        paginated_data = paginator.paginate_queryset(data, request)

        return paginator.get_paginated_response({
            "success": True,
            "detail": "Se encontraron las siguientes facturas",
            "totales": self.get_totales(data),
            "data": paginated_data
        })
    

class CarteraExternoView(APIView, BaseCarteraView):
    permission_classes = [IsAuthenticated]
    serializer_class = FacturasCarteraSerializer

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        persona_id = request.user.persona.id_persona
        facturas = FacturaUnica.objects.filter(
            id_persona_recaudador=persona_id,
            id_porcentaje_cobro=2
        ).order_by('-fecha_creacion')

        if not facturas.exists():
            return Response({"success": False, "detail": "No se encontraron registros para el usuario."}, status=status.HTTP_404_NOT_FOUND)

        facturas_pagadas = self.get_facturas_pagadas()
        if facturas_pagadas:
            facturas = facturas.exclude(id_factura_unica__in=facturas_pagadas)

        try:
            if fecha_inicio and fecha_fin:
                for f in [fecha_inicio, fecha_fin]:
                    Utils.validador_dato_tipo("fecha", f)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                facturas = facturas.filter(fecha_compra__range=[fecha_inicio, fecha_fin])

        except (ValueError, ValidationError) as e:
            return Response({"success": False, "detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        if not facturas.exists():
            return Response({"success": False, "detail": "No se encontraron registros."}, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(facturas, many=True)
        data = serializer.data
        for item in data:
            item['archivo'] = request.build_absolute_uri(
                    f"/api/cartera/cartera-consulta-download/{item['id_factura_unica']}/{request.user.id_usuario}/"
                )
            
        paginator = PageNumberPagination()
        paginator.page_size = 10  # Número de elementos por página
        paginated_data = paginator.paginate_queryset(data, request)

        return paginator.get_paginated_response({
            "success": True,
            "detail": "Se encontraron las siguientes facturas",
            "totales": self.get_totales(data),
            "data": paginated_data
        })


class DatosRecaudadorView(APIView):
    serializer_class = DatosRecaudadorSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        persona = Personas.objects.filter(id_persona=usuario.persona.id_persona).first()
        
        if not persona:
            return Response({
                "success": False,
                "detail": "No se encontraron datos del recaudador."
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.serializer_class(persona)

        return Response({
            "success": True,
            "detail": "Datos del recaudador",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    

class PazySalvoView(APIView):
    serializer_class = PazySalvoSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        persona = Personas.objects.filter(id_persona=usuario.persona.id_persona).first()
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        paz_y_salvo = PazYSalvo.objects.filter(id_persona_genera=persona.id_persona).order_by('-fecha')

        try:
            if fecha_inicio and fecha_fin:
                Utils.validador_dato_tipo("fecha", fecha_inicio)
                Utils.validador_dato_tipo("fecha", fecha_fin)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                
                paz_y_salvo = paz_y_salvo.filter(
                    fecha_generacion__gte=fecha_inicio,
                    fecha_generacion__lte=fecha_fin
                ).order_by('-fecha')

                if not paz_y_salvo.exists():
                    return Response({
                        "success": False,
                        "detail": "No se encontraron registros dentro del rango de fechas especificado."
                    }, status=status.HTTP_404_NOT_FOUND)
                
        except (ValueError, ValidationError) as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            "success": True,
            "detail": "Paz y salvo generado correctamente.",
            "data": {
                "nombre_recaudador": persona.nombre,
                "documento_recaudador": persona.numero_documento,
                # Agrega más campos según sea necesario
            }
        }, status=status.HTTP_200_OK)
    

    def post(self, request):
        usuario = request.user
        persona = Personas.objects.filter(id_persona=usuario.persona.id_persona).first()
        
        if not persona:
            return Response({
                "success": False,
                "detail": "No se encontraron datos del recaudador."
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save(id_persona_genera=persona.id_persona)
            return Response({
                "success": True,
                "detail": "Paz y salvo generado correctamente.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "detail": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    


    