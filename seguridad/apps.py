from django.apps import AppConfig


class SeguridadConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "seguridad"

    def ready(self):
        from seguridad.jobs.updater import start
        start()
        import seguridad.signals.alertas_signal
