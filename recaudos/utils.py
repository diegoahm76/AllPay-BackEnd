class Utils:
    @staticmethod
    def generar_consecutivo(consecutivo: int) -> str:
        """
        Genera un número de consecutivo con ceros a la izquierda.
        :param consecutivo: El número de consecutivo.
        :return: El número de consecutivo formateado como una cadena.
        """
        return str(consecutivo).zfill(5)