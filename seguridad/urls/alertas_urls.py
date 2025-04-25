from django.urls import path
from seguridad.views import alertas_views as views

urlpatterns = [
    path('get-bandeja-by-persona/', views.BandejaAlertaPersonaGetByPersona.as_view(),name='mostrar-bandeja-alertas-por-persona-id'),
    path('get-alertas-by-bandeja/<int:id_bandeja>/', views.AlertasBandejaAlertaPersonaGetByBandeja.as_view(),name='mostrar-alertas-por-bandeja-id'),
    path('configuracion-clase-alerta/', views.ConfiguracionClaseAlerta.as_view(),name='mostrar-configuracion-clase-alerta'),
    path('configuracion-clase-alerta/<str:pk>/', views.ConfiguracionClaseAlerta.as_view(),name='actualizar-configuracion-clase-alerta'),
]