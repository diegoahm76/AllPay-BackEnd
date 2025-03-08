from django.urls import path
from recaudos.views import tipos_cacao_views as views


urlpatterns = [

    #Tipos de Cacao
    path('tipos-cacao/', views.TiposCacaoGetCreateView.as_view(), name='tipos-cacao-register-get'),
    path('tipos-cacao/<int:pk>/', views.UpdateDeleteTiposCacao.as_view(), name='update-delete-tipos-cacao'),
   
    # path('tipos-cacao/get-list/', views.GetTiposCacao.as_view(), name='tipos-cacao-get'),
    path('get-proveedores/', views.ProveedoresListView.as_view(), name='proveedores-list'),

]