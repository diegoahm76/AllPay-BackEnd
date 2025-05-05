from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from .jobs import generar_alerta

scheduler = None

def start():
	global scheduler
	scheduler = BackgroundScheduler()
	scheduler.add_job(generar_alerta, trigger=CronTrigger(hour='9,13,16,17', minute=59, second=0))
	scheduler.start()
