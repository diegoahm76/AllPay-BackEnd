from datetime import datetime
from seguridad.utils import generar_alerta_segundo_plano
from recaudos.utils import ejecutar_sonda_pagos, activarSonda

def generar_alerta():
	print("Lo e")
	generar_alerta_segundo_plano() 
	print('TAREA FINALIZADA')


def sonda_pagos():
    # Lógica para ejecutar la sonda de pagos
    print("Ejecutando sonda de pagos...")
    activar = activarSonda()
    if activar:
        print("Entra aqui sonda")
        ejecutar_sonda_pagos()
    print("Sonda de pagos finalizada.")