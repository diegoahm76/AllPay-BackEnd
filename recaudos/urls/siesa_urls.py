from django.urls import path
from recaudos.views.siesa_views import (
    SiesaListCreateView,
    SiesaDetailView,
    SiesaBulkCreateView,
    SiesaOptionsView
)

urlpatterns = [
    # CRUD básico
    path('siesa/', SiesaListCreateView.as_view(), name='siesa-list-create'),
    path('siesa/<int:id>/', SiesaDetailView.as_view(), name='siesa-detail'),
    
    # Operaciones masivas
    path('siesa/bulk-create/', SiesaBulkCreateView.as_view(), name='siesa-bulk-create'),
    
    # Opciones y configuración
    path('siesa/options/', SiesaOptionsView.as_view(), name='siesa-options'),
]
