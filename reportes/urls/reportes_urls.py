from django.urls import path

from reportes.views import reportes_views as views
from reportes.views import reporte1_view as views1
from reportes.views import reporte2_view as views2
from reportes.views import reporte5_view as views5
from reportes.views import reporte6_view as views6
from reportes.views import reporte7_view as views7
from reportes.views import reporte10_view as views10
from reportes.views import tablero1_view as tviews1
from reportes.views import tablero2_view as tviews2
from reportes.views import tablero3_view as tviews3
from reportes.views import tablero4_view as tviews4
from reportes.views import tablero5_view as tviews5
from reportes.views import tablero7_view as tviews7

from reportes.views import tablero10 as tviews10

urlpatterns = [

    #Reporte 1.1: Libro de compra 
    path('reporte-libro-compras/', views1.FacturasPorRecaudadorView.as_view(), name='reporte-facturas-por-recaudador'),
    path('documento-reporte-libro-compras/', views1.DescargarLibroCompraRecaudadorView.as_view(), name='documento-reporte-libro-compras'),

    #Reporte 1.2: Libro de compra consolidado 
    path('reporte-consolidado-libro-compras-cacao/', views1.ReporteLibroCompraConsolidadoView.as_view(), name='reporte-consolidado-libro-compras-cacao'),
    path('documento-reporte-consolidado-libro-compras-cacao/', views1.DescargarReporteLibroCompraConsolidadoView.as_view(), name='documento-reporte-consolidado-libro-compras-cacao'),

    #Reporte 2: REPORTE CONSOLIDADO PAGO CUOTA DE FOMENTO
    path('reporte-consolidado-pago-cuota-fomento/', views2.ReporteConsolidadoPagoCuotaFomentoView.as_view(), name='reporte-consolidado-pago-cuota-fomento'),
    path('documento-reporte-consolidado-pago-cuota-fomento/', views2.DescargarReporteConsolidadoPagoCuotaFomentoView.as_view(), name='documento-reporte-libro-compras'),

    #Reporte 3: REPORTE CONSOLIDADO DE PAGO DE CUOTA DE FOMENTO
    path('recaudo-cuota-fomento-regular/', views.RecaudoCuotaFomentoRegularView.as_view(), name='recaudo-cuota-fomento-regular'),
    path('recaudo-por-acuerdos-pago/', views.RecaudoPorAcuerdosPagoView.as_view(), name='recaudo-por-acuerdos-pago'),
    path('recaudo-por-intereses-acuerdo-pago/', views.RecaudoPorInteresesAcuerdoPagoView.as_view(), name='recaudo-por-intereses-acuerdo-pago'),
    path('documento-recaudo-cuota-fomento-regular/', views.DescargarRecaudoCuotaFomentoRegularView.as_view(), name='documento-recaudo-cuota-fomento-regular'),
    path('documento-recaudo-por-acuerdos-pago/', views.DescargarRecaudoPorAcuerdosPagoView.as_view(), name='documento-recaudo-por-acuerdos-pago'),
    path('documento-recaudo-por-intereses-acuerdo-pago/', views.DescargarRecaudoPorInteresesAcuerdoPagoView.as_view(), name='documento-recaudo-por-intereses-acuerdo-pago'),
    
    #Reporte 5: Cargues SICEX
    path('reporte-sicex/', views5.ReporteSicexView.as_view(), name='reporte-sicex'),
    path('documento-reporte-sicex/', views5.DescargarReporteSicexView.as_view(), name='documento-reporte-sicex'),

    #Reporte 6: Pagos en linea
    path('reporte-pagos-en-linea/', views6.ReportePagosEnLineaView.as_view(), name='reporte-pagos-en-linea'),
    path('documento-reporte-pagos-en-linea/', views6.DescargarReportePagosEnLineaView.as_view(), name='documento-reporte-pagos-en-linea'),
    
    #Reporte 7: Precio nacional del cacao
    path('reporte-precio-nacional-cacao/', views7.PrecioNacionalCacaoView.as_view(), name='reporte-precio-nacional-cacao'),
    path('documento-reporte-precio-nacional-cacao/', views7.GenerarDocumentoPrecioNacionalCacaoView.as_view(), name='documento-reporte-precio-nacional-cacao'),

    #Reporte 9: REPORTE CONSOLIDADO DE ACUERDOS DE PAGO
    path('reporte-consolidado-acuerdos-pago/', views.ReporteConsolidadoAcuerdosPagoView.as_view(), name='reporte-consolidado-acuerdos-pago'),
    path('sumatorias-reporte-consolidado-acuerdos-pago/', views.SumatoriasReporteAcuerdosPagoView.as_view(), name='sumatorias-reporte-consolidado-acuerdos-pago'),
    path('documento-reporte-consolidado-acuerdos-pago/', views.DescargarReporteConsolidadoAcuerdosPagoView.as_view(), name='documento-reporte-consolidado-acuerdos-pago'),

    #Reporte 10: CONSOLIDADO PRODUCCION NACIONAL DE CACAO
    path('reporte-consolidado-produccion-nacional-cacao/', views10.ConsolidadoProduccionNacionalCacaoView.as_view(), name='reporte-consolidado-produccion-nacional-cacao'),
    path('documento-reporte-consolidado-produccion-nacional-cacao/', views10.GenerarDocumentoConsolidadoProduccionNacionalCacaoView.as_view(), name='documento-reporte-consolidado-produccion-nacional-cacao'),

    # Tablero de control 
    path('select/aduanas-embarque/', tviews1.AduanaEmbarqueview.as_view(), name='aduanas-embarque'),
    path('select/posiciones/', tviews1.Posicionview.as_view(), name='posiciones'),
    path('select/continentes/', tviews1.ContinenteView.as_view(), name='continentes'),
    path('select/vias/', tviews1.ViaView.as_view(), name='vias'),
    path('tablero-control-sicex/', tviews1.TableroControlSicex.as_view(), name='tablero-control-sicex'),
    path('tablero-control-sicex-mes/', tviews2.TableroControlSicexMes.as_view(), name='tablero-control-sicex-mes'),
    path('tablero-control-sicex-pos/', tviews3.TableroControlSicexPos.as_view(), name='tablero-control-sicex-pos'),
    path('tablero-control-estimados/', tviews4.TableroControlEstimados.as_view(), name='tablero-control-estimados'),
    path('tablero-control-promedio/', tviews5.TableroControlPromedio.as_view(), name='tablero-control-promedio'),
    path('tablero-control-compras-cacao-tabla/', tviews7.TableroControlComprasCacaoTabla.as_view(), name='tablero-control-compras-cacao-tabla'),
    path('tablero-control-compras-cacao/', tviews7.TableroControlComprasCacao.as_view(), name='tablero-control-compras-cacao'),
    # Tablero 10: Acuerdos de Pago
    path('select/tipos-documento/', tviews10.TiposDocumentoView.as_view(), name='tipos-documento'),
    path('tablero-acuerdos-pago/', tviews10.TableroAcuerdosPago.as_view(), name='tablero-acuerdos-pago'),
    path('tablero-acuerdos-pago-resumen/', tviews10.TableroAcuerdosPagoResumen.as_view(), name='tablero-acuerdos-pago-resumen'),
    path('tablero-deudores-por-recaudador/', tviews10.TableroDeudoresPorRecaudador.as_view(), name='tablero-deudores-por-recaudador'),
    path('tablero-deudores-por-ubicacion/', tviews10.TableroDeudoresPorUbicacion.as_view(), name='tablero-deudores-por-ubicacion'),
    path('tablero-cartera-por-edad/', tviews10.TableroCarteraPorEdad.as_view(), name='tablero-cartera-por-edad'),


]
