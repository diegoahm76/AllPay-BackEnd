from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from .jobs import generar_alerta, sonda_pagos

scheduler = None

def start():
	global scheduler
	scheduler = BackgroundScheduler()

	# Tarea programada para generar alertas en horarios específicos
	scheduler.add_job(
		generar_alerta, 
		trigger=CronTrigger(hour='9,13,16,17', minute=59, second=0),
		id='alerta_job'
	)

	# Tarea programada para sonda_pagos cada 5 minutos
	scheduler.add_job(
		sonda_pagos,
		trigger=CronTrigger(hour='0-23', minute='*/5', second=0),
		id='sonda_pagos_job'
	)

	# # Tarea programada para sonda_pagos cada hora
	# scheduler.add_job(
	# 	sonda_pagos,
	# 	trigger=CronTrigger(minute=0, second=0),
	# 	id='sonda_pagos_hourly_job'
	# )

	scheduler.start()


