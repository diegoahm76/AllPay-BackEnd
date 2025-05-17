from io import BytesIO
from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from recaudos.models.documento_models import DocumentosGenerados
from recaudos.models.recaudos_models import (
    FacturaUnica,
    CargueSicex,
    LiquidacionesFacturaUnica,
    PazYSalvo,
    PazYSalvoFacturas,
    PuertosExportacion,
    PorcentajesCobro,
    ConfiguracionConsecutivo
    )
from recaudos.serializers.tipos_cacao_serializers import (
    CargueSicexSerializer, 
    FacturasCarteraSerializer, 
    DatosRecaudadorSerializer, 
    FacturasCarteraTotalSerializer, 
    FacturasPagadasSerializer, 
    PazySalvoSerializer, 
    PuertosExportacionSerializer,
    PazYSalvoFacturasSerializer
)
from seguridad.models.seguridad_models import User
from seguridad.models.transversal_models import Personas
from django.utils.timezone import now
from django.db import transaction
import pandas as pd
from django.db.models import Max, Min, Count
from rest_framework.views import APIView
from django.forms import ValidationError
from recaudos.utils import Utils
from seguridad.utils import Util
from rest_framework.test import APIRequestFactory
from requests import Request
from rest_framework.test import APIRequestFactory
from recaudos.views.documentos_views import GeneradorDocumentosView, ConvertWordToPdfView
from recaudos.models.documento_models import PlantillasDoc
from datetime import datetime, date
from rest_framework.pagination import PageNumberPagination
from rest_framework import generics
from django.db import transaction


ALLOWED_EXCEL_EXTENSIONS = ["xlsx", "xls"]

factory = APIRequestFactory()

def formatear_fecha(fecha_str):
    if fecha_str is None:
        return None
    try:
        fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        return fecha.strftime("%d/%m/%Y")
    except ValueError:
        raise ValidationError("La fecha no es válida.")

def formato_peso(valor):
    if valor is None:
        valor = 0.0
    try:
        valor = float(valor)
        valor_formateado = "${:,.2f}".format(valor).replace(",", "TEMP").replace(".", ",").replace("TEMP", ".")
        return valor_formateado
    except (ValueError, TypeError):
        raise ValidationError("El valor no es un número válido.")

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
    
    print(request.user)
    print("Usuario:", request.user.id_usuario)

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
            raise ValidationError("No se pudo obtener la URL del documento PDF generado.") 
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


class CarteraDownloadView(APIView):
    serializer_class = FacturasCarteraSerializer

    def get(self, request, factura_id, user_id, *args, **kwargs):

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
        
        tasa_dian = PorcentajesCobro.objects.filter(cod_tipo_cobro='PI').first()
        fecha_actual = now().date().strftime('%Y-%m-%d')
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
        
        meses_mora = int(dias_mora / 30)
        agnos_mora = int(dias_mora / 365)

        fecha_str = data['fecha_compra'].split('T')[0] if data['fecha_compra'] else None
        fecha_compra = datetime.strptime(fecha_str, '%Y-%m-%d').date() if fecha_str else None
        dia_limite = 10
        if not fecha_compra:
            raise ValidationError("La fecha de compra no es válida.")

        mes_compra = fecha_compra.month + 1 if fecha_compra.month < 12 else 1
        anio_compra = fecha_compra.year if mes_compra > 1 else fecha_compra.year + 1
        fecha_limite = datetime(anio_compra, mes_compra, dia_limite).date()


        variables = {
            "fechadepago": formatear_fecha(str(fecha_actual)),
            "nombrerecaudador": data["razon_social_recaudador"],
            "fcompra": formatear_fecha(str(fecha_compra)),
            "tasa": str((tasa_dian.valor*100) if tasa_dian else 0),
            "agnosmora": agnos_mora,
            "valorcuota": formato_peso(str(data["cuota_fomento"])),
            "numeromesesmora": str(meses_mora),
            "ndias": str(dias_mora),
            "agno": now().year,
            "fechadevencimiento": formatear_fecha(str(fecha_limite)),
            "numerodiasmora": str(dias_mora),
            "mesenletras": mes_actual_letra,
            "numerodocumento": str(data["nro_documento_recaudador"]),
            "valorinteres": formato_peso(str(data["valor_intereses"])),
            "VALORTOTALINTERESES": formato_peso(str(data["valor_intereses"]))
        }

        # Obtener el archivo asociado a la factura
        id_plantilla = PlantillasDoc.objects.filter(nombre="CARTERA").first()


        url_documento = obtener_url_documento(request, id_plantilla.id_plantilla_doc, variables)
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

class CarteraInternoView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = FacturasCarteraSerializer
    serializer_class_totales = FacturasCarteraTotalSerializer

    def get_totales(self, facturas_data):
        return {
            'total_kilos': sum(float(f['total_kilos']) for f in facturas_data),
            'total_cuota_fomento': sum(float(f['cuota_fomento']) for f in facturas_data),
            'total_interes': sum(float(f['valor_intereses']) for f in facturas_data),
        }
    
    def get_facturas_pagadas(self):
        liquidaciones = LiquidacionesFacturaUnica.objects.filter(cod_estado="P").values_list('id_liq_factura_unica', flat=True)
        return FacturaUnica.objects.filter(id_liq_factura_unica__in=liquidaciones).values_list('id_factura_unica', flat=True)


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
        
        serializer_totales = self.serializer_class_totales(facturas, many=True)

        paginator = PageNumberPagination()
        paginator.page_size = 10  # Número de elementos por página

        # Paginar el queryset primero
        paginated_facturas = paginator.paginate_queryset(facturas, request)

        # Serializar solo los resultados paginados
        serializer = self.serializer_class(paginated_facturas, many=True, context={'request': request})
        data = serializer.data

        return paginator.get_paginated_response({
            "success": True,
            "detail": "Se encontraron las siguientes facturas",
            "totales": self.get_totales(serializer_totales.data),  # O usa `data` si prefieres
            "data": data
        })


class CarteraExternoView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = FacturasCarteraSerializer
    serializer_class_totales = FacturasCarteraTotalSerializer

    def get_totales(self, facturas_data):
        return {
            'total_kilos': sum(float(f['total_kilos']) for f in facturas_data),
            'total_cuota_fomento': sum(float(f['cuota_fomento']) for f in facturas_data),
            'total_interes': sum(float(f['valor_intereses']) for f in facturas_data),
        }

    def get_facturas_pagadas(self):
        liquidaciones = LiquidacionesFacturaUnica.objects.filter(cod_estado="P").values_list('id_liq_factura_unica', flat=True)
        return FacturaUnica.objects.filter(id_liq_factura_unica__in=liquidaciones).values_list('id_factura_unica', flat=True)

    def get(self, request):
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        persona_id = request.user.persona.id_persona
        facturas = FacturaUnica.objects.filter(
            id_persona_recaudador=persona_id,
            id_porcentaje_cobro=2
        ).order_by('fecha_creacion')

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

        serializer_totales = self.serializer_class_totales(facturas, many=True)

        paginator = PageNumberPagination()
        paginator.page_size = 10  # Número de elementos por página

        # Paginar el queryset primero
        paginated_facturas = paginator.paginate_queryset(facturas, request)

        # Serializar solo los resultados paginados
        serializer = self.serializer_class(paginated_facturas, many=True, context={'request': request})
        data = serializer.data

        return paginator.get_paginated_response({
            "success": True,
            "detail": "Se encontraron las siguientes facturas",
            "totales": self.get_totales(serializer_totales.data),  # O usa `data` si prefieres
            "data": data
        })
    

class PuertosExportacionView(APIView):
    serializer_class = PuertosExportacionSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        activo = request.query_params.get('activo')
        activo = activo if activo != '' else None
        puertos = PuertosExportacion.objects.all()
        if activo:
            Utils.validador_dato_tipo("booleano", activo)
            if activo.lower() == 'true':
                puertos = puertos.filter(activo=True)
            elif activo.lower() == 'false':
                puertos = puertos.filter(activo=False)
            else:
                return Response({
                    "success": False,
                    "detail": "El parámetro 'activo' debe ser 'true' o 'false'."
                }, status=status.HTTP_400_BAD_REQUEST)
        

        if not puertos.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron puertos de exportación."
            }, status=status.HTTP_404_NOT_FOUND)
        serializer = self.serializer_class(puertos, many=True)
        return Response({
            "success": True,
            "detail": "Puertos de exportación",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    
    def post(self, request):
        data = request.data
        # Agregar persona que crea
        user_id = request.user.id_usuario 
        usuario = User.objects.filter(id_usuario=user_id).first()
        data['id_persona_crea'] = usuario.persona.id_persona
        serializer = self.serializer_class(data=data)

        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "detail": "Puerto de exportación registrado correctamente.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)
        
        return Response({
            "success": False,
            "detail": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request, pk):
        puerto = PuertosExportacion.objects.filter(id_puerto_exportacion=pk).first()
        if not puerto:
            return Response({
                "success": False,
                "detail": "Puerto no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        data = request.data
        # Agregar persona que actualiza
        user_id = request.user.id_usuario
        usuario = User.objects.filter(id_usuario=user_id).first()
        data['id_persona_crea'] = usuario.persona.id_persona
        
        serializer = self.serializer_class(puerto, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "detail": "Puerto de exportación actualizado correctamente.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
        
        return Response({
            "success": False,
            "detail": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        puerto = PuertosExportacion.objects.filter(id_puerto_exportacion=pk).first()
        if not puerto:
            return Response({
                "success": False,
                "detail": "Puerto no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        if puerto.item_ya_usado:
            return Response({
                "success": False,
                "detail": "No se puede eliminar el puerto de exportación porque ya ha sido utilizado."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        puerto.delete()
        return Response({
            "success": True,
            "detail": "Puerto de exportación eliminado correctamente."
        }, status=status.HTTP_204_NO_CONTENT)
    

class PuertosExportacionDetailView(APIView):
    serializer_class = PuertosExportacionSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        puerto = PuertosExportacion.objects.filter(id_puerto_exportacion=pk).first()
        if not puerto:
            return Response({
                "success": False,
                "detail": "Puerto no encontrado."
            }, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.serializer_class(puerto)
        return Response({
            "success": True,
            "detail": "Puerto de exportación encontrado.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)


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
    

class ConsecutivoPazySalvoView(APIView):
    serializer_class = PazySalvoSerializer
    permission_classes = [IsAuthenticated]

    def get_consecutivo_paz_y_salvo(self):
        """
        Genera el consecutivo de Paz y Salvo en formato 'NNN-YYYY'.
        """
        consecutivo = ConfiguracionConsecutivo.objects.filter(prefijo_consecutivo='PS').first()
        if not consecutivo:
            raise ValidationError("No se encontró el consecutivo de Paz y Salvo.")
        
        try:
            ultimo_num = consecutivo.consecutivo_actual
            nuevo_num = int(ultimo_num) + 1
            agno = consecutivo.anio_consecutivo
            cantidad_digitos = consecutivo.cantidad_digitos
            return f"{nuevo_num:0{cantidad_digitos}}-{agno}"
        except (ValueError, AttributeError):
            return Response({
                "success": False,
                "detail": "Error al generar el consecutivo de Paz y Salvo."
            }, status=status.HTTP_400_BAD_REQUEST)
            
    def get(self, request):
        """
        Genera el consecutivo de Paz y Salvo.
        """
        consecutivo = self.get_consecutivo_paz_y_salvo()
        return Response({
            "success": True,
            "detail": "Consecutivo generado correctamente.",
            "consecutivo": consecutivo
        }, status=status.HTTP_200_OK)
        

class PazYSalvoGenerarDocumentoView(APIView):
    serializer_class = PazySalvoSerializer
    permission_classes = [IsAuthenticated]

    def generar_paz_y_salvo(self, request):
        data = request.data
        total_kilos_paz = 0
        cuota_fomento = 0
        grupo_departamento = ""
        tipo_paz_y_salvo = data.get('tipo_paz_y_salvo')
        #Validar el tipo de Paz y Salvo
        if tipo_paz_y_salvo not in ['PP', 'PT', 'PD']:
            raise ValidationError("El tipo de Paz y Salvo no es válido.")
        
        # Validar el puerto de exportación
        puerto = PuertosExportacion.objects.filter(id_puerto_exportacion=data['id_puerto_exportacion']).first()
        if not puerto:
            raise ValidationError("El puerto de exportación no existe.")
        
        # Obtener consecutivo de Paz y Salvo
        instance_consecutivo = ConsecutivoPazySalvoView()
        consecutivo = instance_consecutivo.get_consecutivo_paz_y_salvo()
        if not consecutivo:
            raise ValidationError("No se pudo generar el consecutivo de Paz y Salvo.")
        
        facturas = data.get('facturas', [])
        if not facturas:
            raise ValidationError("No se encontraron facturas para generar el Paz y Salvo.")

        for factura in facturas:
            id_factura = factura.get('id_factura')
            kilos_reportados = factura.get('kilos_reportar')
            if id_factura and kilos_reportados:
                factura_obj = FacturaUnica.objects.filter(id_factura_unica=id_factura).first()
                if not factura_obj:
                    raise ValidationError(f"Factura con ID {id_factura} no encontrada.")
                
                total_kilos_paz += kilos_reportados
                cuota_fomento += factura_obj.cuota_fomento
                grupo_departamento = factura_obj.id_departamento_cacao.nombre if grupo_departamento == "" else " - ".join([grupo_departamento, factura_obj.id_departamento_cacao.nombre])


        mes_actual_letra = datetime.now().strftime('%B')
        meses_es = {
            'January': 'ENERO', 'February': 'FEBRERO', 'March': 'MARZO', 'April': 'ABRIL',
            'May': 'MAYO', 'June': 'JUNIO', 'July': 'JULIO', 'August': 'AGOSTO',
            'September': 'SEPTIEMBRE', 'October': 'OCTUBRE', 'November': 'NOVIEMBRE', 'December': 'DICIEMBRE'
        }
        mes_actual_letra = meses_es.get(mes_actual_letra, mes_actual_letra)
        
        
        variables = {
            "consepaz": f'EX {consecutivo}',
            "razonsocial": data["razon_social_recaudador"],
            "documento": str(data['documento_recaudador']),
            "totalvalorcuotaletras": Utils.convertir_numeros_a_letras(data["cuota_fomento"]),
            "totalvalorcuotapesos": formato_peso(str(data["cuota_fomento"])),
            "totalkilospaz": str(total_kilos_paz),
            "gruponombredepartamento": grupo_departamento,
            "nombrepuerto": str(puerto.nombre),
            "dia": str(now().day),
            "mes": mes_actual_letra,
            "agno": str(now().year),
            "qrimagen": "QR"
        }
        print(variables)

        # Obtener el archivo asociado a la factura
        id_plantilla = PlantillasDoc.objects.filter(nombre="PAZ Y SALVO PROPIO").first()

        url_documento = obtener_url_documento(request, id_plantilla.id_plantilla_doc, variables)
        documento_generado = DocumentosGenerados.objects.filter(id_documento_generado=url_documento).first()
        if not documento_generado:
            raise ValidationError("Documento no encontrado.")
        
        archivo = Util.obtener_archivos(documento_generado.documento_generado.name)
        print(archivo)

        if not archivo:
            raise ValidationError("Archivo no encontrado.")
        
        return archivo


    def post(self, request):
        # Generar el documento de Paz y Salvo
        try:
            archivo = self.generar_paz_y_salvo(request)
            if not archivo:
                return Response({
                    "success": False,
                    "detail": "Error al generar el documento de Paz y Salvo."
                }, status=status.HTTP_400_BAD_REQUEST)
            return Response({
                "success": True,
                "detail": "Documento de Paz y Salvo generado correctamente.",
                "archivo": archivo
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "success": False,
                "detail": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        
        # data_generar_paz_y_salvo["total_kilos"] = total_kilos_paz
        # data_generar_paz_y_salvo["cuota_fomento"] = cuota_fomento
        # data_generar_paz_y_salvo["grupo_departamento"] = grupo_departamento


class PazySalvoGetView(APIView):
    serializer_class = PazySalvoSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        persona = Personas.objects.filter(id_persona=usuario.persona.id_persona).first()
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        paz_y_salvo = PazYSalvo.objects.filter(id_persona_genera=persona.id_persona).order_by('-fecha_generacion')

        try:
            if fecha_inicio and fecha_fin:
                Utils.validador_dato_tipo("fecha", fecha_inicio)
                Utils.validador_dato_tipo("fecha", fecha_fin)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                
                paz_y_salvo = paz_y_salvo.filter(
                    fecha_generacion__gte=fecha_inicio,
                    fecha_generacion__lte=fecha_fin
                ).order_by('-fecha_generacion')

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
        
        serializer = self.serializer_class(paz_y_salvo, many=True)
        if not serializer.data:
            return Response({
                "success": False,
                "detail": "No se encontraron registros."
            }, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "success": True,
            "detail": "Paz y salvo generado correctamente.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    

class FacturasPagadasView(APIView):
    serializer_class = FacturasPagadasSerializer
    permission_classes = [IsAuthenticated]

    def obtener_facturas_pagadas(self, persona):
        facturas_pagadas = FacturaUnica.objects.filter(
            id_persona_recaudador=persona.id_persona,
            id_porcentaje_cobro=2
        )

        liquidaciones = LiquidacionesFacturaUnica.objects.filter(
            cod_estado="P"
        ).values_list('id_liq_factura_unica', flat=True)

        facturas_ids = facturas_pagadas.filter(
            id_liq_factura_unica__in=liquidaciones
        ).values_list('id_factura_unica', flat=True)

        return FacturaUnica.objects.filter(id_factura_unica__in=facturas_ids)

    def get(self, request):
        usuario = request.user
        # Obtener la persona asociada al usuario autenticaDO
        persona = Personas.objects.filter(id_persona=usuario.persona.id_persona).first()
        
        if not persona:
            return Response({
                "success": False,
                "detail": "No se encontraron datos del recaudador."
            }, status=status.HTTP_404_NOT_FOUND)
        
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')

        facturas_pagadas = self.obtener_facturas_pagadas(persona)

        if fecha_inicio and fecha_fin:
            try:
                Utils.validador_dato_tipo("fecha", fecha_inicio)
                Utils.validador_dato_tipo("fecha", fecha_fin)
                if fecha_inicio > fecha_fin:
                    raise ValidationError("La fecha de inicio no puede ser mayor que la fecha de fin.")
                
                facturas_pagadas = facturas_pagadas.filter(id_liq_factura_unica__fecha_pago__range=[fecha_inicio, fecha_fin])
                if not facturas_pagadas.exists():
                    return Response({
                        "success": False,
                        "detail": "No se encontraron registros dentro del rango de fechas especificado."
                    }, status=status.HTTP_404_NOT_FOUND)
                
            except (ValueError, ValidationError) as e:
                return Response({
                    "success": False,
                    "detail": str(e)
                }, status=status.HTTP_400_BAD_REQUEST)
        
        if not facturas_pagadas.exists():
            return Response({
                "success": False,
                "detail": "No se encontraron registros."
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(facturas_pagadas, many=True)

        return Response({
            "success": True,
            "detail": "Facturas pagadas",
            "data": serializer.data
        }, status=status.HTTP_200_OK)


class PazySalvoCreateView(APIView):
    serializer_class = PazySalvoSerializer
    serializer_class_detalle = PazYSalvoFacturasSerializer
    permission_classes = [IsAuthenticated]

    def get_consecutivo_paz_y_salvo(self):
        """
        Genera el consecutivo de Paz y Salvo en formato 'NNN-YYYY'.
        """
        current_year = now().year
        ultimo = PazYSalvo.objects.order_by('-nro_paz_y_salvo').first()
        
        if not ultimo or not ultimo.nro_paz_y_salvo:
            return f"001-{current_year}"
        
        try:
            ultimo_num, _ = ultimo.nro_paz_y_salvo.split('-')
            nuevo_num = int(ultimo_num) + 1
            return f"{nuevo_num:03d}-{current_year}"
        except (ValueError, AttributeError):
            # Si el formato del último consecutivo no es válido, reiniciar.
            return f"001-{current_year}"
        
    def relacionar_factura(self, id_factura, id_paz_y_salvo, kilos_reportar):
        """
        Relaciona una factura con un Paz y Salvo.
        """
        try:
            factura = FacturaUnica.objects.get(id_factura_unica=id_factura)
        except FacturaUnica.DoesNotExist:
            raise ValidationError(f"Factura con ID {id_factura} no encontrada.")
        except Exception as e:
            raise ValidationError(f"Error al buscar la factura: {str(e)}")
        
        try:
            paz_y_salvo = PazYSalvo.objects.get(id_paz_y_salvo=id_paz_y_salvo)
        except PazYSalvo.DoesNotExist:
            raise ValidationError(f"Paz y Salvo con ID {id_paz_y_salvo} no encontrado.")
        except Exception as e:
            raise ValidationError(f"Error al buscar el Paz y Salvo: {str(e)}")
        
        if not kilos_reportar:
            raise ValidationError("Los kilos a reportar son obligatorios.")
        
        try:
            Utils.validador_dato_tipo("entero", kilos_reportar)
        except ValueError:
            raise ValidationError("Los kilos a reportar deben ser un número entero.")
        
        # Obtener kilos reportados de la factura
        paz_y_salvo_registrados = PazYSalvoFacturas.objects.filter(
            id_factura_unica=factura.id_factura_unica
        )
        kilos_factura_pendientes = factura.total_kilos - sum(
            detalle.kilos_reportados for detalle in paz_y_salvo_registrados
        )

        if kilos_reportar > kilos_factura_pendientes:
            raise ValidationError(f"Los kilos a reportar no deben superar los {kilos_factura_pendientes} kilos restantes de la factura.")
       
        try:
            detalle = self.serializer_class_detalle(data={
                'id_factura_unica': factura.id_factura_unica,
                'id_paz_y_salvo': paz_y_salvo.id_paz_y_salvo,
                'kilos_reportados': kilos_reportar,
            })
            if detalle.is_valid():
                detalle.save()
            else:
                raise ValidationError(f"Error al relacionar la factura: {detalle.errors}")
        except Exception as e:
            raise ValidationError(f"Error al relacionar la factura: {str(e)}")
        
    @transaction.atomic
    def crear_paz_y_salvo(self, request):
        usuario = request.user
        persona = getattr(usuario, 'persona', None)

        if not persona:
            return Response({
                "success": False,
                "detail": "No se encontraron datos del recaudador."
            }, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['id_persona_genera'] = persona.id_persona
        data['nro_paz_y_salvo'] = self.get_consecutivo_paz_y_salvo()

        serializer = self.serializer_class(data=data)
        if serializer.is_valid():
            serializer.save()
            id_paz_y_salvo = serializer.data['id_paz_y_salvo']
            facturas = request.data.get('facturas', [])

            # Marcar puerto como usado
            puerto = PuertosExportacion.objects.filter(id_puerto_exportacion=data['id_puerto_exportacion']).first()
            if puerto:
                puerto.item_ya_usado = True
                puerto.save()

            # Relacionar facturas
            for factura in facturas:
                id_factura = factura.get('id_factura')
                kilos_reportados = factura.get('kilos_reportar')
                if id_factura and kilos_reportados:
                    try:
                        self.relacionar_factura(id_factura, id_paz_y_salvo, kilos_reportados)
                    except ValidationError as e:
                        # Deshacer cambios si hay un error
                        transaction.set_rollback(True)
                        return Response({
                            "success": False,
                            "detail": e.message
                        }, status=status.HTTP_400_BAD_REQUEST)

            return Response({
                "success": True,
                "detail": "Paz y salvo generado correctamente.",
                "data": serializer.data
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "detail": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        return self.crear_paz_y_salvo(request)
