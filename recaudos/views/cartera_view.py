from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from recaudos.models.recaudos_models import DetallesFacturaUnica, FacturaUnica, PorcentajesCobro, TiposCacao, CargueSicex
from recaudos.serializers.tipos_cacao_serializers import DetallesFacturaUnicaSerializer, FacturaUnicaSerializer, PersonaProveedorSerializer, PorcentajesCobroSerializer, TiposCacaoSerializer, CargueSicexSerializer
from seguridad.models.transversal_models import Departamento, Municipio, Personas
from seguridad.utils import Util
from seguridad.views.personas_views import CustomPagination
from django.db.models import Q
from datetime import datetime
from django.utils.timezone import now
from django.db import transaction
from permissions.permissions_seguridad import PermisoConsultarAdministracionUsuarios, PermisoCrearAdministracionUsuarios, PermisoActualizarAdministracionUsuarios, PermisoEliminarAdministracionUsuarios 
from recaudos.models.recaudos_models import cod_tipo_comprador_CHOICES
from django.core.exceptions import ObjectDoesNotExist
from django.core.files.storage import default_storage
import pandas as pd
import openpyxl
from django.db.models import Max, Min, Count
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from django.utils.dateparse import parse_date
from django.core.files.storage import default_storage
from django.core.files import File
from dateutil.relativedelta import relativedelta

class CarteraView(APIView):
    serializer_class = FacturaUnicaSerializer
    def get(self, request):

        
        facturas_unicas = FacturaUnica.objects.all()

        serializer = self.serializer_class(facturas_unicas, many=True)
        return Response({
            'success': True,
            'detail': 'Se encontraron los siguientes tipos de cacao',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    