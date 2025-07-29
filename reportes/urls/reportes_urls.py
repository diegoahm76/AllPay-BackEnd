from django.urls import path

from reportes.views import reportes_views as views

urlpatterns = [

    #Reporte 1: Libro de compra 
    path('reporte-libro-compras/', views.FacturasPorRecaudadorView.as_view(), name='reporte-facturas-por-recaudador'),
    path('documento-reporte-libro-compras/', views.GenerarLibroCompraCacaoRecaudadorView.as_view(), name='documento-reporte-libro-compras'),

    #Reporte 2: REPORTE CONSOLIDADO PAGO CUOTA DE FOMENTO
    path('reporte-consolidado-pago-cuota-fomento/', views.ReporteConsolidadoPagoCuotaFomentoView.as_view(), name='reporte-consolidado-pago-cuota-fomento'),

    #Reporte 3: REPORTE CONSOLIDADO DE PAGO DE CUOTA DE FOMENTO
    path('reporte-consolidado-pago-cuota-fomento-detalle/', views.ReporteConsolidadoPagoCuotaFomentoDetalleView.as_view(), name='reporte-consolidado-pago-cuota-fomento-detalle'),

    #Reporte 5: Cargues SICEX
    path('reporte-sicex/', views.ReporteSicexView.as_view(), name='reporte-sicex'),
    path('reporte-sicex-descarga/', views.ReporteDescargaSicexView.as_view(), name='reporte-sicex-descarga'),



    #Reporte 9: REPORTE CONSOLIDADO DE ACUERDOS DE PAGO
    path('reporte-consolidado-acuerdos-pago/', views.ReporteConsolidadoAcuerdosPagoView.as_view(), name='reporte-consolidado-acuerdos-pago'),
    path('sumatorias-reporte-consolidado-acuerdos-pago/', views.SumatoriasReporteAcuerdosPagoView.as_view(), name='sumatorias-reporte-consolidado-acuerdos-pago'),


]
