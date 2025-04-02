from django.urls import path
from recaudos.views import tipos_cacao_views as views


urlpatterns = [

    #Tipos de Cacao
    path('tipos-cacao/', views.TiposCacaoGetCreateView.as_view(), name='tipos-cacao-register-get'),
    path('tipos-cacao/<int:pk>/', views.UpdateDeleteTiposCacao.as_view(), name='update-delete-tipos-cacao'),
    
    #porcentaje de cobro
    path('porcentaje-cobro/', views.PorcentajesCobroGetCreateView.as_view(), name='porcentaje-cobro-register-get'),
    path('porcentaje-cobro/<int:pk>/', views.UpdateDeletePorcentajesCobro.as_view(), name='porcentajes-cobro-update-delete'),
    
    #Registro de compras de cacao

    #Registro de compras de usuarios externos
    path('get-proveedores/', views.ProveedoresListView.as_view(), name='proveedores-list'),
    path('get-recaudadores/', views.RecaudadoresListView.as_view(), name='recaudadores-list'),
    path('factura-unica-user-interno/create/', views.CreateFacturaUnicaAndDetallesInterno.as_view(), name='crear-factura-unica-interno'),
    path('factura-unica-user-externo/create/', views.CreateFacturaUnicaAndDetallesExterno.as_view(), name='crear-factura-unica-externo'),


    #Consulta de compras
    path('facturas-recaudador/<int:pk>/', views.GetFacturasByRecaudador.as_view(), name='get-facturas-recaudador'),
    path('factura-detalles/<int:id_factura_unica>/', views.GetFacturaDetalles.as_view(), name='get_factura_detalles'),


]