from django.urls import path
from recaudos.views import tipos_cacao_views as views


urlpatterns = [

    #Tipos de Cacao
    path('tipos-cacao/', views.TiposCacaoGetCreateView.as_view(), name='tipos-cacao-register-get'),
    path('tipos-cacao/<int:pk>/', views.UpdateDeleteTiposCacao.as_view(), name='update-delete-tipos-cacao'),
    

    #Fechas de cierre
    path('fechas-cierre/', views.FechasCierreGetCreateView.as_view(), name='fechas-cierre-register-get'),
    path('fechas-cierre/<int:pk>/', views.UpdateFechasCierreView.as_view(), name='update-delete-fechas-cierre'),


    #porcentaje de cobro
    path('porcentaje-cobro/', views.PorcentajesCobroGetCreateView.as_view(), name='porcentaje-cobro-register-get'),
    path('porcentaje-cobro/<int:pk>/', views.UpdateDeletePorcentajesCobro.as_view(), name='porcentajes-cobro-update-delete'),
    
    #Registro de compras de cacao
    path('get-proveedores/', views.ProveedoresListView.as_view(), name='proveedores-list'),
    path('get-recaudadores/', views.RecaudadoresListView.as_view(), name='recaudadores-list'),
    path('factura-unica-user-interno/create/', views.CreateFacturaUnicaAndDetallesInterno.as_view(), name='crear-factura-unica-interno'),
    path('factura-unica-user-externo/create/', views.CreateFacturaUnicaAndDetallesExterno.as_view(), name='crear-factura-unica-externo'),

    #Editar factura unica
    path('factura-unica-user-interno/update/<int:id_factura_unica>/', views.UpdateFacturaUnicaAndDetallesInterno.as_view(), name='update-factura-unica-interno'),
    path('factura-unica-user-externo/update/<int:id_factura_unica>/', views.UpdateFacturaUnicaAndDetallesExterno.as_view(), name='update-factura-unica-externo'),

    #Consulta de compras
    path('facturas-recaudadores/all/', views.GetAllFacturasView.as_view()),#interno
    path('facturas-recaudador/<int:pk>/', views.GetFacturasByRecaudador.as_view(), name='get-facturas-recaudador'),#interno
    path('facturas-recaudador-externo/', views.GetFacturasByRecaudadorExterno.as_view(), name='get-facturas-externo-recaudador'),#externo
    path('factura-detalles/<int:id_factura_unica>/', views.GetFacturaDetalles.as_view(), name='get_factura_detalles'),

    #Registro masivo de compras
    path('factura-unica-cargue-masivo-interno/create/', views.CargueMasivoFacturaUnicaInternoView.as_view(), name='bulk-create-factura-unica-interno'),
    path('factura-unica-cargue-masivo-externo/create/', views.CargueMasivoFacturaUnicaExternoView.as_view(), name='bulk-create-factura-unica-externo'),
    
    #SICEX
    path('sicex-cargue/validate/', views.CargueMasivoSicexValidate.as_view(), name='sicex-validate'),
    path('sicex-cargue/create/', views.CargueMasivoSicexView.as_view(), name='sicex-create'),
    path('sicex-cargue/resumen/', views.SicexResumenView.as_view(), name='sicex-resumen'),
    path('sicex-cargue/resumen/<int:consecutivo>/archivo/', views.SicexCargueDownloadView.as_view()),
    path('sicex-cargue/list/<int:consecutivo>/', views.SicexListView.as_view(), name='sicex-list'),
    path('sicex-cargue/update/<int:consecutivo>/', views.UpdateCargueMasivoSicexView.as_view(), name='sicex-update'),

]