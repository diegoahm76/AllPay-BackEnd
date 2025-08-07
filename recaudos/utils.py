import boto3
from botocore.exceptions import ClientError
from django.conf import settings
from datetime import datetime
from rest_framework import status
from rest_framework.response import Response
from rest_framework import status
from django.forms import ValidationError
from num2words import num2words


# Definir tamaño máximo de archivos (10MB)
max_file_size = settings.FILE_UPLOAD_MAX_MEMORY_SIZE

# Definir extensiones permitidas
ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png"]
ALLOWED_DOCUMENT_EXTENSIONS = ["pdf", "jpg", "jpeg", "png"]
ALLOWED_EXCEL_EXTENSIONS = ["xlsx", "xls"]
# Definir extensiones permitidas

class Utils:

    def validate_file(file, allowed_extensions):    

        # Validar tamaño
        if file.size > max_file_size:
            tamaño_total = {max_file_size / (1024 * 1024)}
            raise ValidationError(f"El archivo {file.name} es demasiado grande. Tamaño máximo permitido: {tamaño_total}MB.")

        # Validar extensión
        extension = file.name.split('.')[-1].lower()
        if extension not in allowed_extensions:
            raise ValidationError(f"Formato de archivo no permitido para {file.name}. Extensiones permitidas: {', '.join(allowed_extensions)}")
        


    @staticmethod
    def generar_consecutivo(consecutivo: int) -> str:
        """
        Genera un número de consecutivo con ceros a la izquierda.
        :param consecutivo: El número de consecutivo.
        :return: El número de consecutivo formateado como una cadena.
        """
        return str(consecutivo).zfill(5)
    

    def archivo_existe_en_s3(key):
        """
        Verifica si un archivo existe en un bucket de S3.

        :param bucket_name: Nombre del bucket de S3.
        :param key: Ruta del archivo dentro del bucket (clave).
        :return: True si el archivo existe, False en caso contrario.
        """
        s3_client = boto3.client('s3')
        try:
            # Intenta obtener los metadatos del archivo
            s3_client.head_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=key)
            print(f"El archivo {key} existe en S3.")
            return True
        except ClientError as e:
            # Si el error es 404, el archivo no existe
            if e.response['Error']['Code'] == "404":
                return False
            else:
                raise e
            
    def validador_dato_tipo(tipo, dato):
        """
        Valida el tipo de dato de una variable.
        :param tipo: Tipo de dato esperado (str, int, float).
        :param dato: Dato a validar.
        :return: True si el tipo de dato es correcto, False en caso contrario.
        """

        try:
            if tipo == "fecha":
                datetime.strptime(dato, "%Y-%m-%d")
            elif tipo == "entero":
                int(dato)
            elif tipo == "decimal":
                float(dato)
            elif tipo == "booleano":
                if str(dato).lower() not in ["true", "false", "1", "0"]:
                    raise ValueError("Valor booleano inválido")
            elif tipo == "texto":
                if not isinstance(dato, str):
                    raise ValueError("No es una cadena de texto")
            else:
                raise ValueError("Tipo de dato no soportado")
        except ValueError:
            raise ValueError(f"Formato de {tipo} inválido")
        

    def convertir_numeros_a_letras(numero):
        """
        Convierte un número a su representación en texto.
        :param numero: Número a convertir.
        :return: Representación en letras del número.
        """
        
        # Convertir el número a su representación en texto
        numero_en_letras = num2words(numero, lang='es')
        return numero_en_letras
    
    def formatear_fecha(fecha_str):
        """
        Formatea una fecha en el formato 'YYYY-MM-DD' a 'DD/MM/YYYY'.
        :param fecha: Fecha en formato 'YYYY-MM-DD'.
        :return: Fecha formateada en 'DD/MM/YYYY'.
        """

        if fecha_str is None:
            return None
        try:
            fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
            return fecha.strftime("%d-%m-%Y")
        except ValueError:
            raise ValidationError("La fecha no es válida.")
        
    def mes_en_letras(mes):
        """
        Convierte un número de mes (1-12) a su representación en letras.
        :param mes: Número de mes (1-12).
        :return: Nombre del mes en letras.
        """
        if mes is None:
            return None
        
        if str(mes).count("-") > 0:
            mes = str(mes).split("-")[1]
        try:
            mes = int(mes)
        except ValueError:
            raise ValidationError("El mes debe ser un número entero.")
        if mes < 1 or mes > 12:
            raise ValidationError("El mes debe estar entre 1 y 12.")
        
        # Diccionario para mapear números de mes a nombres
        meses = {
            1: "ENERO",
            2: "FEBRERO",
            3: "MARZO",
            4: "ABRIL",
            5: "MAYO",
            6: "JUNIO",
            7: "JULIO",
            8: "AGOSTO",
            9: "SEPTIEMBRE",
            10: "OCTUBRE",
            11: "NOVIEMBRE",
            12: "DICIEMBRE"
        }
        return meses.get(mes, None)
    
    def formato_peso(valor):
        if valor is None:
            valor = 0.0
        try:
            valor = float(valor)
            valor_formateado = "${:,.0f}".format(valor).replace(",", "TEMP").replace(".", ",").replace("TEMP", ".")
            return valor_formateado
        except (ValueError, TypeError):
            raise ValidationError("El valor no es un número válido.")


