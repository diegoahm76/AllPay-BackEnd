from django.urls import path
from recaudo.views import choices_views as views

urlpatterns = [

    path('cod-tipo-cobro/', views.CodigoTipoCobro.as_view(), name='cod-naturaleza-empresa'),
    path('cod-estado/', views.CodigoEstado.as_view(), name='cod-naturaleza-empresa')
    
]