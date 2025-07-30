from django.urls import path

from reportes.views import reportes_views as views
from reportes.views import reporte7_view as views7
from reportes.views import reporte10_view as views10

urlpatterns = [

    #Reporte 1.1: Libro de compra 
    path('reporte-libro-compras/', views.FacturasPorRecaudadorView.as_view(), name='reporte-facturas-por-recaudador'),
    path('documento-reporte-libro-compras/', views.DescargarLibroCompraRecaudadorView.as_view(), name='documento-reporte-libro-compras'),

    #Reporte 1.2: Libro de compra consolidado 
    path('reporte-consolidado-libro-compras-cacao/', views.ReporteLibroCompraConsolidadoView.as_view(), name='reporte-consolidado-libro-compras-cacao'),
    path('documento-reporte-consolidado-libro-compras-cacao/', views.DescargarReporteLibroCompraConsolidadoView.as_view(), name='documento-reporte-consolidado-libro-compras-cacao'),

    #Reporte 2: REPORTE CONSOLIDADO PAGO CUOTA DE FOMENTO
    path('reporte-consolidado-pago-cuota-fomento/', views.ReporteConsolidadoPagoCuotaFomentoView.as_view(), name='reporte-consolidado-pago-cuota-fomento'),
    path('documento-reporte-consolidado-pago-cuota-fomento/', views.DescargarReporteConsolidadoPagoCuotaFomentoView.as_view(), name='documento-reporte-libro-compras'),

    #Reporte 3: REPORTE CONSOLIDADO DE PAGO DE CUOTA DE FOMENTO
    path('recaudo-cuota-fomento-regular/', views.RecaudoCuotaFomentoRegularView.as_view(), name='recaudo-cuota-fomento-regular'),
    path('recaudo-por-acuerdos-pago/', views.RecaudoPorAcuerdosPagoView.as_view(), name='recaudo-por-acuerdos-pago'),
    path('recaudo-por-intereses-acuerdo-pago/', views.RecaudoPorInteresesAcuerdoPagoView.as_view(), name='recaudo-por-intereses-acuerdo-pago'),
    
    #Reporte 5: Cargues SICEX
    path('reporte-sicex/', views.ReporteSicexView.as_view(), name='reporte-sicex'),
    path('reporte-sicex-descarga/', views.DescargarReporteSicexView.as_view(), name='reporte-sicex-descarga'),

    #Reporte 6: Pagos en linea
    path('reporte-pagos-en-linea/', views.ReportePagosEnLineaView.as_view(), name='reporte-pagos-en-linea'),
    path('documento-reporte-pagos-en-linea/', views.DescargarReportePagosEnLineaView.as_view(), name='documento-reporte-pagos-en-linea'),
    
    #Reporte 7: Precio nacional del cacao
    path('reporte-precio-nacional-cacao/', views7.PrecioNacionalCacaoView.as_view(), name='reporte-precio-nacional-cacao'),
    path('documento-reporte-precio-nacional-cacao/', views7.GenerarDocumentoPrecioNacionalCacaoView.as_view(), name='documento-reporte-precio-nacional-cacao'),
    #Reporte 10: CONSOLIDADO PRODUCCION NACIONAL DE CACAO
    path('reporte-consolidado-produccion-nacional-cacao/', views10.ConsolidadoProduccionNacionalCacaoView.as_view(), name='reporte-consolidado-produccion-nacional-cacao'),



    #Reporte 9: REPORTE CONSOLIDADO DE ACUERDOS DE PAGO
    path('reporte-consolidado-acuerdos-pago/', views.ReporteConsolidadoAcuerdosPagoView.as_view(), name='reporte-consolidado-acuerdos-pago'),
    path('sumatorias-reporte-consolidado-acuerdos-pago/', views.SumatoriasReporteAcuerdosPagoView.as_view(), name='sumatorias-reporte-consolidado-acuerdos-pago'),
    path('documento-reporte-consolidado-acuerdos-pago/', views.DescargarReporteConsolidadoAcuerdosPagoView.as_view(), name='documento-reporte-consolidado-acuerdos-pago'),


]
