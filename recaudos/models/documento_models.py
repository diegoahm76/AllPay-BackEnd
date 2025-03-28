from django.db import models

class PlantillasDoc(models.Model):
    id_plantilla_doc = models.AutoField(primary_key=True, db_column='IdPlantillaDoc')
    nombre = models.CharField(max_length=100,unique=True, db_column='nombre')
    descripcion = models.CharField(max_length=255, db_column='descripcion', null=True, blank=True)
    observacion = models.CharField(max_length=255, db_column='observacion', null=True, blank=True)
    activa = models.BooleanField(default=True, db_column='activa')
    fecha_creacion = models.DateTimeField(auto_now=True, db_column='fechaCreacion')
    id_persona_crea_plantilla = models.ForeignKey('seguridad.Personas', on_delete=models.CASCADE, db_column='Id_PersonaCreaPlantilla')
    id_config_consecutivo = models.ForeignKey('recaudos.ConfiguracionConsecutivo', on_delete=models.SET_NULL, db_column='Id_ConfigConsecutivo', null=True,blank=True)
    doc_plantilla = models.FileField(upload_to='plantillas/', db_column='docPlantilla')
    class Meta:
        db_table = 'PlantillasDoc'
        
    def __str__(self):
        return self.nombre