from django.urls import path

from reportes.views import reportes_views as views

urlpatterns = [

    #Reporte 1: Libro de compra 
    path('reporte-libro-compras/', views.FacturasPorRecaudadorView.as_view(), name='reporte-facturas-por-recaudador'),
]
