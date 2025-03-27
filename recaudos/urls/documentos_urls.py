from django.urls import path

from recaudos.views import documentos_views as views

urlpatterns = [
    path('plantilla_documento/create/', views.PlantillasDocCreate.as_view(),name='crear-plantilla'),
    path('plantilla_documento/delete/<str:pk>/', views.PlantillasDocDelete.as_view(),name='eliminar-plantilla'),
    path('plantilla_documento/update/<str:pk>/', views.PlantillasDocUpdateUpdate.as_view(),name='actualizar-plantilla'),
    path('plantilla_documento/get/busqueda_avanzada/', views.BusquedaAvanzadaPlantillas.as_view(),name='busqueda-plantilla'),
    path('plantilla_documento/get_id/<str:pk>/', views.PlantillasDocGetById.as_view(),name='listar-detalle-plantilla'),
    path('plantilla_documento/get_detalle_id/<str:pk>/', views.PlantillasDocGetDetalleById.as_view(),name='listar-detalle-plantilla'),
    #
    path('plantilla_documento/get/busqueda_avanzada_admin/', views.BusquedaAvanzadaPlantillasAdmin.as_view(),name='busqueda-plantilla-admin'),
    path('plantillas_documentos/get/', views.PlantillasDocGet.as_view(),name='plantillas-documentos'),
    
]
