from django.db import models
from django.conf import settings


class TRM(models.Model):
    idregistro = models.AutoField(primary_key=True)
    fecha_registro = models.DateField()
    precio_trm = models.DecimalField(max_digits=10, decimal_places=2)
    anio = models.IntegerField()
    mes = models.IntegerField()
    usuario_que_registra = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE,
        verbose_name="Usuario que registra"
    )

    class Meta:
        db_table = 'trm'
        verbose_name = 'TRM'
        verbose_name_plural = 'TRMs'
        ordering = ['-fecha_registro']

    def __str__(self):
        return f"TRM {self.precio_trm} - {self.fecha_registro}"

    def save(self, *args, **kwargs):
        # Auto-calcular año y mes si no están definidos
        if not self.anio and self.fecha_registro:
            self.anio = self.fecha_registro.year
        if not self.mes and self.fecha_registro:
            self.mes = self.fecha_registro.month
        super().save(*args, **kwargs)


class BolsaNY(models.Model):
    idregistro = models.AutoField(primary_key=True)
    idusuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='bolsa_ny_registros',
        verbose_name="Usuario que registra"
    )
    fecha_registro = models.DateField()
    anio = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    precio_cierre = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'bolsa_ny'
        verbose_name = 'Bolsa NY'
        verbose_name_plural = 'Bolsas NY'
        ordering = ['-fecha_registro']

    def __str__(self):
        return f"Bolsa NY {self.precio_cierre} - {self.fecha_registro}"

    def save(self, *args, **kwargs):
        # Auto-calcular año y mes si no están definidos
        if self.fecha_registro:
            self.anio = self.fecha_registro.year
            self.mes = self.fecha_registro.month
        super().save(*args, **kwargs)
