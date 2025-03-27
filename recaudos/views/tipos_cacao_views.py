import json
import uuid
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from recaudos.models.recaudos_models import FacturaUnica, PorcentajesCobro, TiposCacao
from recaudos.serializers.tipos_cacao_serializers import FacturaUnicaSerializer, PersonaProveedorSerializer, PorcentajesCobroSerializer, TiposCacaoSerializer
from seguridad.models.transversal_models import Departamento, Municipio, Personas
from seguridad.utils import Util
from seguridad.views.personas_views import CustomPagination
from django.db.models import Q
from django.utils.timezone import now
from permissions.permissions_seguridad import PermisoConsultarAdministracionUsuarios, PermisoCrearAdministracionUsuarios, PermisoActualizarAdministracionUsuarios, PermisoEliminarAdministracionUsuarios 


#Tipos de cacao

class TiposCacaoGetCreateView(generics.CreateAPIView):
    serializer_class = TiposCacaoSerializer
    permission_classes = [IsAuthenticated]
    
    #Obtener tipo de cacao
    def get(self, request):
        queryset = TiposCacao.objects.all()

        if queryset.exists():  
            serializer = self.serializer_class(queryset, many=True)
            return Response({
                'success': True,
                'detail': 'Se encontraron los siguientes tipos de cacao',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'detail': 'No se encontraron tipos de cacao',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

    #Crear tipo de cacao
    def post(self, request, *args, **kwargs):
        tipo_cacao_data = request.data.copy()

        # Verificar que el usuario tiene una persona asociada
        if not hasattr(request.user, 'persona') or request.user.persona is None:
            return Response({'success': False, 'detail': 'El usuario no tiene una persona asociada'}, status=status.HTTP_400_BAD_REQUEST)

        # Asignar la persona logueada automáticamente
        tipo_cacao_data['id_persona_crea'] = request.user.persona.id_persona

        # Validar si el tipo de cacao ya existe (sin distinguir mayúsculas/minúsculas)
        if TiposCacao.objects.filter(nombre__iexact=tipo_cacao_data['nombre']).exists():
            return Response({'success': False, 'detail': 'El tipo de cacao ya existe'}, status=status.HTTP_400_BAD_REQUEST)

        # Guardar el tipo de cacao
        serializer = self.serializer_class(data=tipo_cacao_data)
        serializer.is_valid(raise_exception=True)
        tipo_cacao = serializer.save()

        # Actualizar estado de `item_ya_usado` si es necesario
        if tipo_cacao_data.get('item_ya_usado'):
            TiposCacao.objects.filter(id_tipo_cacao=tipo_cacao.id_tipo_cacao).update(item_ya_usado=True)

        # # Auditoría (Descomentarlo si es necesario)
        # usuario = request.user.id_usuario
        # descripcion = {
        #     "Mensaje": "Se crea un nuevo tipo de cacao",
        #     "Nombre": str(tipo_cacao.nombre),
        #     "Activo": tipo_cacao.activo
        # }
        # direccion = Util.get_client_ip(request)
        # valores_actualizados = {
        #     "create": {
        #         "Nuevo": {
        #             "Nombre": str(tipo_cacao.nombre),
        #             "Activo": tipo_cacao.activo
        #         }
        #     }
        # }

        # auditoria_data = {
        #     "id_usuario": usuario,
        #     "id_modulo": 2,  # pediente
        #     "cod_permiso": "CR",
        #     "subsistema": 'RECA',  # pediente
        #     "dirip": direccion,
        #     "descripcion": json.dumps(descripcion),
        #     "valores_actualizados": json.dumps(valores_actualizados)
        # }
        # Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Tipo de cacao creado correctamente',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)
    

class UpdateDeleteTiposCacao(generics.GenericAPIView):
    serializer_class = TiposCacaoSerializer
    permission_classes = [IsAuthenticated]

    #Eliminar tipo de cacao
    def delete(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao)

        tipo_cacao.delete()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao eliminado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    

    #Actualizar tipo de cacao
    def put(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        try:
            tipo_cacao = TiposCacao.objects.get(pk=pk)
        except TiposCacao.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El tipo de cacao no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(tipo_cacao, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Tipo de cacao actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    

#Porcentajes de cobro

class PorcentajesCobroGetCreateView(generics.CreateAPIView):
    serializer_class = PorcentajesCobroSerializer
    permission_classes = [IsAuthenticated]

    # Obtener todos los porcentajes de cobro
    def get(self, request):
        queryset = PorcentajesCobro.objects.all()

        if queryset.exists():
            serializer = self.serializer_class(queryset, many=True)
            return Response({
                'success': True,
                'detail': 'Se encontraron los siguientes porcentajes de cobro',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'detail': 'No se encontraron porcentajes de cobro',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

    # Crear un nuevo porcentaje de cobro
    def post(self, request, *args, **kwargs):
        data = request.data.copy()

        if not hasattr(request.user, 'persona') or request.user.persona is None:
            return Response({'success': False, 'detail': 'El usuario no tiene una persona asociada'}, status=status.HTTP_400_BAD_REQUEST)

        data['id_persona_actualiza'] = request.user.persona.id_persona

        if PorcentajesCobro.objects.filter(cod_tipo_cobro=data['cod_tipo_cobro']).exists():
            return Response({'success': False, 'detail': 'El tipo de cobro ya tiene un porcentaje asignado'}, status=status.HTTP_400_BAD_REQUEST)

        if float(data.get('valor', 0)) < 0:
            return Response({'success': False, 'detail': 'El valor del porcentaje de cobro no puede ser negativo'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Porcentaje de cobro creado correctamente',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)
    
class UpdateDeletePorcentajesCobro(generics.GenericAPIView):
    serializer_class = PorcentajesCobroSerializer
    permission_classes = [IsAuthenticated]

    # Eliminar porcentaje de cobro
    def delete(self, request, pk):
        try:
            porcentaje_cobro = PorcentajesCobro.objects.get(pk=pk)
        except PorcentajesCobro.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El porcentaje de cobro no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(porcentaje_cobro)
        porcentaje_cobro.delete()

        return Response({
            'success': True,
            'detail': 'Porcentaje de cobro eliminado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    # Actualizar porcentaje de cobro (PUT)
    def put(self, request, pk):
        try:
            porcentaje_cobro = PorcentajesCobro.objects.get(pk=pk)
        except PorcentajesCobro.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El porcentaje de cobro no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['fecha_actualizacion'] = now()

        serializer = self.serializer_class(porcentaje_cobro, data=data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Porcentaje de cobro actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

    # Actualizar parcialmente un porcentaje de cobro (PATCH)
    def patch(self, request, pk):
        try:
            porcentaje_cobro = PorcentajesCobro.objects.get(pk=pk)
        except PorcentajesCobro.DoesNotExist:
            return Response({
                'success': False,
                'detail': 'El porcentaje de cobro no existe'
            }, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['fecha_actualizacion'] = now()

        serializer = self.serializer_class(porcentaje_cobro, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({
            'success': True,
            'detail': 'Porcentaje de cobro actualizado correctamente',
            'data': serializer.data
        }, status=status.HTTP_200_OK)


#Registro de compras de cacao

class CreateFacturaUnicaUserExternoView(generics.CreateAPIView):
    serializer_class = FacturaUnicaSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        """
        Servicio para crear una Factura Única sin necesidad de enviar `nro_factura_unica`.
        """
        data = request.data.copy()
        archivos = {}

        ultimo_nro = FacturaUnica.objects.order_by('-nro_factura_unica').first()
        nuevo_nro_factura = (ultimo_nro.nro_factura_unica + 1) if ultimo_nro else 1
        data["nro_factura_unica"] = nuevo_nro_factura

        # Validar que los campos requeridos existan en la solicitud
        required_fields = [
            "id_persona_recaudador", "cod_tipo_comprador", "total_kilos",
            "valor_bruto", "cuota_fomento", "valor_neto", "id_persona_proveedor",
            "id_municipio_cacao", "id_departamento_cacao", "id_porcentaje_cobro"
        ]
        missing_fields = [field for field in required_fields if field not in data or data[field] == ""]
        if missing_fields:
            return Response({
                'success': False,
                'detail': f'Campos requeridos faltantes: {", ".join(missing_fields)}',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validar existencia de relaciones en la BD
        try:
            persona_recaudador = Personas.objects.get(id_persona=data.get("id_persona_recaudador"))
            persona_proveedor = Personas.objects.get(id_persona=data.get("id_persona_proveedor"))
            municipio_cacao = Municipio.objects.get(cod_municipio=data.get("id_municipio_cacao"))
            departamento_cacao = Departamento.objects.get(cod_departamento=data.get("id_departamento_cacao"))
            porcentaje_cobro = PorcentajesCobro.objects.get(id_porcentaje_cobro=data.get("id_porcentaje_cobro"))
        except Personas.DoesNotExist:
            return Response({'success': False, 'detail': 'La persona recaudador o proveedor no existe.', 'data': None},
                            status=status.HTTP_400_BAD_REQUEST)
        except Municipio.DoesNotExist:
            return Response({'success': False, 'detail': 'El municipio seleccionado no existe.', 'data': None},
                            status=status.HTTP_400_BAD_REQUEST)
        except Departamento.DoesNotExist:
            return Response({'success': False, 'detail': 'El departamento seleccionado no existe.', 'data': None},
                            status=status.HTTP_400_BAD_REQUEST)
        except PorcentajesCobro.DoesNotExist:
            return Response({'success': False, 'detail': 'El porcentaje de cobro seleccionado no existe.', 'data': None},
                            status=status.HTTP_400_BAD_REQUEST)

        # Manejo de archivos (Renombrado antes de guardar)
        if request.FILES.get('doc_soporte'):
            archivo = request.FILES['doc_soporte']
            extension = archivo.name.split('.')[-1]
            archivo.name = f"{uuid.uuid4()}.{extension}" 
            archivos["doc_soporte"] = archivo
        else:
            return Response({'success': False, 'detail': 'El documento de soporte es obligatorio.', 'data': None},
                            status=status.HTTP_400_BAD_REQUEST)

        # Crear la factura única con el número de factura asignado correctamente
        factura = FacturaUnica.objects.create(
            nro_factura_unica=nuevo_nro_factura,
            id_persona_recaudador=persona_recaudador,
            cod_tipo_comprador=data.get("cod_tipo_comprador"),
            total_kilos=data.get("total_kilos"),
            valor_bruto=data.get("valor_bruto"),
            cuota_fomento=data.get("cuota_fomento"),
            valor_neto=data.get("valor_neto"),
            id_persona_proveedor=persona_proveedor,
            id_municipio_cacao=municipio_cacao,
            id_departamento_cacao=departamento_cacao,
            id_porcentaje_cobro=porcentaje_cobro,
            id_persona_crea=request.user.persona
        )

        # Asignar archivos después de crear la factura
        factura.doc_soporte = archivos["doc_soporte"]
        factura.save()

        # Serializar la respuesta con los datos de la factura creada
        factura_serializada = FacturaUnicaSerializer(factura)

        return Response({
            'success': True,
            'detail': 'Factura creada exitosamente',
            'data': factura_serializada.data
        }, status=status.HTTP_201_CREATED)


    


class ProveedoresListView(generics.ListAPIView):
    serializer_class = PersonaProveedorSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Personas.objects.filter(proveedor=True)

        nombre = self.request.query_params.get('nombre', None)
        apellido = self.request.query_params.get('apellido', None)
        tipo_documento = self.request.query_params.get('tipo_documento', None)
        numero_documento = self.request.query_params.get('numero_documento', None)
        razon_social = self.request.query_params.get('razon_social', None)

        if nombre:
            queryset = queryset.filter(
                Q(primer_nombre__icontains=nombre) | Q(segundo_nombre__icontains=nombre)
            )

        if apellido:
            queryset = queryset.filter(
                Q(primer_apellido__icontains=apellido) | Q(segundo_apellido__icontains=apellido)
            )

        if tipo_documento:
            queryset = queryset.filter(tipo_documento=tipo_documento)

        if numero_documento:
            queryset = queryset.filter(numero_documento__icontains=numero_documento)

        if razon_social:
            queryset = queryset.filter(razon_social__icontains=razon_social)

        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        if not queryset.exists():
            return Response({
                'success': False,
                'detail': 'No se encontraron proveedores con los filtros especificados',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

        # Aplicar paginación
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.serializer_class(page, many=True)
            return self.get_paginated_response(serializer.data)

        # Si no hay paginación, devolver datos sin paginar
        serializer = self.serializer_class(queryset, many=True)
        return Response({
            'success': True,
            'detail': 'Lista de proveedores encontrados',
            'data': serializer.data
        }, status=status.HTTP_200_OK)
    

class RecaudadoresListView(generics.ListAPIView):
    serializer_class = PersonaProveedorSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = Personas.objects.filter(proveedor=False)

        nombre = self.request.query_params.get('nombre', None)
        apellido = self.request.query_params.get('apellido', None)
        tipo_documento = self.request.query_params.get('tipo_documento', None)
        numero_documento = self.request.query_params.get('numero_documento', None)
        razon_social = self.request.query_params.get('razon_social', None)
        municipio = self.request.query_params.get('municipio', None)
        departamento = self.request.query_params.get('departamento', None)

        if nombre:
            queryset = queryset.filter(
                Q(primer_nombre__icontains=nombre) | Q(segundo_nombre__icontains=nombre)
            )

        if apellido:
            queryset = queryset.filter(
                Q(primer_apellido__icontains=apellido) | Q(segundo_apellido__icontains=apellido)
            )

        if tipo_documento:
            queryset = queryset.filter(tipo_documento=tipo_documento)

        if numero_documento:
            queryset = queryset.filter(numero_documento__icontains=numero_documento)

        if razon_social:
            queryset = queryset.filter(razon_social__icontains=razon_social)

        # Filtro por código de municipio
        if municipio:
            queryset = queryset.filter(municipio_residencia__cod_municipio__icontains=municipio)

        # Filtro por código de departamento
        if departamento:
            queryset = queryset.filter(municipio_residencia__cod_departamento__cod_departamento__icontains=departamento)


        return queryset

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        if not queryset.exists():
            return Response({
                'success': False,
                'detail': 'No se encontraron recaudadores con los filtros especificados',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

        # Añadir lógica para determinar si es persona jurídica o natural
        data = []
        for recaudador in queryset:
            recaudador_data = self.serializer_class(recaudador).data

            if recaudador.tipo_persona == 'N':  # Persona Natural
                recaudador_data.update({
                    'pais_nacimiento': recaudador.pais_nacimiento.nombre if recaudador.pais_nacimiento else None,
                    'municipio_residencia': recaudador.municipio_residencia.nombre if recaudador.municipio_residencia else None,
                    'departamento_residencia': recaudador.municipio_residencia.cod_departamento.nombre if recaudador.municipio_residencia and recaudador.municipio_residencia.cod_departamento else None,
                    'celular_persona': recaudador.telefono_celular if recaudador.telefono_celular and recaudador.telefono_celular else None,

                })
            else:  # Persona Jurídica
                recaudador_data.update({
                    'cod_pais_nacionalidad_empresa': recaudador.cod_pais_nacionalidad_empresa.nombre if recaudador.cod_pais_nacionalidad_empresa else None,
                    'cod_municipio_laboral_nal': recaudador.cod_municipio_laboral_nal.nombre if recaudador.cod_municipio_laboral_nal else None,
                    'departamento_laboral': recaudador.cod_municipio_laboral_nal.cod_departamento.nombre if recaudador.cod_municipio_laboral_nal and recaudador.cod_municipio_laboral_nal.cod_departamento else None,
                    'celular_empresa': recaudador.telefono_empresa if recaudador.telefono_empresa and recaudador.telefono_empresa else None,

                })

            data.append(recaudador_data)

        # Aplicar paginación
        page = self.paginate_queryset(data)
        if page is not None:
            return self.get_paginated_response(page)

        return Response({
            'success': True,
            'detail': 'Lista de recaudadores encontrados',
            'data': data
        }, status=status.HTTP_200_OK)
