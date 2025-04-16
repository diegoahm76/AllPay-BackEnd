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
    path('cartera-vista/', views.CarteraView.as_view(), name='factura-unica'),
    path('factura-unica/<int:id_factura_unica>/', views.CarteraView.as_view(), name='factura-unica-detail'),
    

]