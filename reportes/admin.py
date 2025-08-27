from django.contrib import admin
from .models import TRM, BolsaNY


@admin.register(TRM)
class TRMAdmin(admin.ModelAdmin):
    list_display = ('idregistro', 'fecha_registro', 'precio_trm', 'anio', 'mes', 'usuario_que_registra')
    list_filter = ('anio', 'mes', 'fecha_registro')
    search_fields = ('usuario_que_registra__username', 'usuario_que_registra__first_name', 'usuario_que_registra__last_name')
    date_hierarchy = 'fecha_registro'
    ordering = ('-fecha_registro',)
    
    fieldsets = (
        ('Información Principal', {
            'fields': ('fecha_registro', 'precio_trm')
        }),
        ('Información del Usuario', {
            'fields': ('usuario_que_registra',)
        }),
        ('Información Adicional', {
            'fields': ('anio', 'mes'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('anio', 'mes')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('usuario_que_registra')


@admin.register(BolsaNY)
class BolsaNYAdmin(admin.ModelAdmin):
    list_display = ('idregistro', 'fecha_registro', 'precio_cierre', 'anio', 'mes', 'idusuario')
    list_filter = ('anio', 'mes', 'fecha_registro')
    search_fields = ('idusuario__username', 'idusuario__first_name', 'idusuario__last_name')
    date_hierarchy = 'fecha_registro'
    ordering = ('-fecha_registro',)
    
    fieldsets = (
        ('Información Principal', {
            'fields': ('fecha_registro', 'precio_cierre')
        }),
        ('Información del Usuario', {
            'fields': ('idusuario',)
        }),
        ('Información Adicional', {
            'fields': ('anio', 'mes'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('anio', 'mes')
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('idusuario')
