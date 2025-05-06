from django.urls import path
from recaudos.views import cartera_view as views


urlpatterns = [

    #SICEX
    path('sicex-cargue/validate/', views.CargueMasivoSicexValidate.as_view(), name='sicex-validate'),
    path('sicex-cargue/create/', views.CargueMasivoSicexView.as_view(), name='sicex-create'),
    path('sicex-cargue/resumen/', views.SicexResumenView.as_view(), name='sicex-resumen'),
    path('sicex-cargue/resumen/<int:consecutivo>/archivo/', views.SicexCargueDownloadView.as_view()),
    path('sicex-cargue/list/<int:consecutivo>/', views.SicexListView.as_view(), name='sicex-list'),
    path('sicex-cargue/update/<int:consecutivo>/', views.UpdateCargueMasivoSicexView.as_view(), name='sicex-update'),

    #Cartera
    path('cartera-consulta-interno/', views.CarteraInternoView.as_view(), name='cartera-consulta-interno'),
    path('cartera-consulta-externo/', views.CarteraExternoView.as_view(), name='cartera-consulta-externo'),
    path('cartera-consulta-download/<int:factura_id>/<int:user_id>/', views.CarteraDownloadView.as_view(), name='cartera-consulta-download'),

    #Paz y Salvo
    path('paz-salvo-datos-recaudador/', views.DatosRecaudadorView.as_view(), name='paz-salvo-datos-recaudador'),
    path('paz-salvo-lista/', views.PazySalvoView.as_view(), name='paz-salvo-lista'),
    path('paz-salvo-crear/', views.PazySalvoView.as_view(), name='paz-salvo-crear'),



]