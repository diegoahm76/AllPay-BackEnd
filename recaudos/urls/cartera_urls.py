from django.urls import path
from recaudos.views import cartera_view as views


urlpatterns = [
    path('cartera-vista/', views.CarteraView.as_view(), name='factura-unica'),
    path('factura-unica/<int:id_factura_unica>/', views.CarteraView.as_view(), name='factura-unica-detail'),
    

]