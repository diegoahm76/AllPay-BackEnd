from django.urls import path
from recaudos.views import tipos_cacao_views as views


urlpatterns = [

    #Tipos de Cacao
    path('tipos-cacao/', views.TiposCacaoCreateView.as_view(), name='tipos-cacao-register'),
    # path('tipos-cacao/get-list/', views.GetTiposCacao.as_view(), name='tipos-cacao-get'),
    
]