import boto3
from botocore.exceptions import ClientError
from django.conf import settings


class Utils:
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
                print(f"El archivo {key} no existe en S3.")
                return False
            else:
                # Si ocurre otro error, lo lanzamos
                raise e