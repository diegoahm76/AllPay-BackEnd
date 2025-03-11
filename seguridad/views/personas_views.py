from urllib.parse import quote_plus
from rest_framework.exceptions import ValidationError, NotFound, PermissionDenied
from datetime import datetime, date
from rest_framework.decorators import APIView
import copy
import json
import uuid
from backend.settings import FRONTEND_URL
from seguridad.utils import (
    convertir_valores_a_string,
    historico_direcciones_validacion,
    historico_representante_validacion
)


#from seguridad.permissions.permissions_seguridad import PermisoActualizarAutorizacionNotificacionesCuentaPropia
#from seguridad.permissions.permissions_transversal import PermisoActualizarAdministracionPersonas, PermisoActualizarCargos, PermisoActualizarDatosPersonalesModificacionRestringida, PermisoBorrarCargos, PermisoCrearAdministracionPersonas, PermisoCrearCargos
from seguridad.serializers.user_serializers import RegisterExternoSerializer
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from seguridad.utils import Util
from rest_framework import status
from django.db.models import Q
from datetime import datetime
#from dateutil.parser import parse
# from seguridad.permissions.permissions_transversal import (
#     PermisoActualizarTiposDocumentosID,
#     PermisoBorrarEstadoCivil,
#     PermisoBorrarTiposDocumentosID,
#     PermisoCrearEstadoCivil,
#     PermisoActualizarEstadoCivil,
#     PermisoCrearTiposDocumentosID
#     )
from seguridad.models.transversal_models import (
    Cargos,
    DocumentosPersona,
    TipoDocumento,
    HistoricoDireccion,
    HistoricoRepresentLegales,
    Departamento,
    Municipio,
    Personas,
    Paises,
    Sexo
)
from seguridad.models.seguridad_models import (
    User,
    UsuariosRol,
    Roles
)

from seguridad.serializers.transversal_serializers import (
    DocumentosPersonaSerializer,
    PersonaNaturalPostAdminSerializer,
    PersonaNaturalUpdateAdminSerializer,
    PersonasFilterAdminUserSerializer,
    TipoDocumentoSerializer,
    TipoDocumentoPostSerializer,
    TipoDocumentoPutSerializer,
    PersonasSerializer,
    PersonaNaturalPostSerializer,
    PersonaJuridicaPostSerializer,
    PersonaNaturalUpdateSerializer,
    PersonaJuridicaUpdateSerializer,
    HistoricoDireccionSerializer,
    GetPersonaJuridicaByRepresentanteLegalSerializer,
    CargosSerializer,
    PersonasFilterSerializer,
    HistoricoRepresentLegalSerializer,
    DepartamentosSerializer,
    MunicipiosSerializer,
    PaisesSerializer,
    SexoSerializer
)

from django.conf import settings
import jwt
from django.db import transaction
from rest_framework.pagination import PageNumberPagination
import math
from django.db.models import Q



# Views for Sexo
class GetSexo(generics.GenericAPIView):
    serializer_class = SexoSerializer

    def get(self, request):
        sexo = Sexo.objects.all()
        if sexo:
            serializer = self.serializer_class(sexo, many=True)
            return Response({'success':True, 'detail':'Se encontraron los siguientes datos', 'data': serializer.data}, status=status.HTTP_200_OK)
        else:
            return Response({'success':False, 'detail':'No se encontraron datos', 'data': []}, status=status.HTTP_404_NOT_FOUND)


# Views for Paises
class GetPaises(generics.GenericAPIView):
    serializer_class = PaisesSerializer

    def get(self, request):
        pais = Paises.objects.all().order_by('nombre')
        if pais:
            serializer = self.serializer_class(pais, many=True)
            return Response({'success':True, 'detail':'Se encontraron los siguientes paises', 'data': serializer.data}, status=status.HTTP_200_OK)
        else:
            return Response({'success':False, 'detail':'No se encontraron paises', 'data': []}, status=status.HTTP_404_NOT_FOUND)



# Views for Departamento
class GetDepartamento(generics.GenericAPIView):
    serializer_class = DepartamentosSerializer

    def get(self, request, pk):
        if pk:
            departamentos = Departamento.objects.filter(pais=pk)
            if departamentos:
                serializer = self.serializer_class(departamentos, many=True)
                return Response({'success':True, 'detail':'Se encontraron los siguientes departamentos', 'data': serializer.data}, status=status.HTTP_200_OK)
            else:
                return Response({'success':False, 'detail':'No se encontraron departamentos'}, status=status.HTTP_404_NOT_FOUND)
        else:
            return Response({'success':False, 'detail':'Codigo del pais es requerido'}, status=status.HTTP_404_NOT_FOUND)

# View municipio por su departamento
class GetMunicipio(generics.GenericAPIView):
    serializer_class = MunicipiosSerializer

    def get(self, request, pk):
        if pk:
            municipios = Municipio.objects.filter(cod_departamento=pk)
            if municipios:
                serializer = self.serializer_class(municipios, many=True)
                return Response({'success':True, 'detail':'Se encontraron los siguientes municipios', 'data': serializer.data}, status=status.HTTP_200_OK)
            else:
                return Response({'success':False, 'detail':'No se encontraron municipios a la busqueda asociada', 'data': []}, status=status.HTTP_404_NOT_FOUND)
        else:
            raise NotFound('No se envio el parametro de id departamento')

# Views for Tipo Documento
class GetTipoDocumento(generics.GenericAPIView):
    serializer_class = TipoDocumentoSerializer

    def get(self, request):
        active = request.query_params.get('activo')
        tipoDocumento = TipoDocumento.objects.filter(activo=active)
        if tipoDocumento:
            serializer = self.serializer_class(tipoDocumento, many=True)
            return Response({'success':True, 'detail':'Se encontraron los siguientes tipos de documentos', 'data': serializer.data}, status=status.HTTP_200_OK)
        else:
            return Response({'success':False, 'detail':'No se encontraron tipos de documentos'}, status=status.HTTP_404_NOT_FOUND)


class GetTipoDocumentoById(generics.RetrieveAPIView):
    serializer_class = TipoDocumentoSerializer
    permission_classes = [IsAuthenticated] # PermisoConsultarTipoDocumento]

    def get(self, request, pk):
        if pk:
            tipo_documentos = TipoDocumento.objects.filter(cod_tipo_documento=pk, activo=True)
            if tipo_documentos:
                serializer = self.serializer_class(tipo_documentos, many=True)
                return Response({'success':True, 'detail':'Se encontro el siguiente dato', 'data': serializer.data}, status=status.HTTP_200_OK)
            else:
                return Response({'success':False, 'detail':'No se encontró ningún tipo de documento con estos parámetros o esta inactivo'}, status=status.HTTP_404_NOT_FOUND)
        else:
            raise NotFound('No se envio el id del tipo de documento')


class DeleteTipoDocumento(generics.RetrieveDestroyAPIView):
    serializer_class = TipoDocumentoSerializer
    permission_classes = [IsAuthenticated]
    queryset = TipoDocumento.objects.all()

    def delete(self, request, pk):
        tipo_documento = TipoDocumento.objects.filter(cod_tipo_documento=pk).first()
        if tipo_documento:
            if tipo_documento.precargado == False:
                if tipo_documento.item_ya_usado == True:
                    raise PermissionDenied('Este tipo de documento ya está siendo usado, por lo cúal no es eliminable')
                tipo_documento.delete()
                return Response({'success':True, 'detail':'Este tipo de documento ha sido eliminado exitosamente'}, status=status.HTTP_200_OK)
            else:
                raise PermissionDenied('No puedes eliminar un tipo de documento precargado')
        else:
            raise NotFound('No se encontró ningún tipo de documento con estos parámetros')


class RegisterTipoDocumento(generics.CreateAPIView):
    serializer_class = TipoDocumentoPostSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response({'success':True, 'detail':'Se creo el tipo de documento correctamente'}, status=status.HTTP_201_CREATED)



class UpdateTipoDocumento(generics.RetrieveUpdateAPIView):
    serializer_class = TipoDocumentoPutSerializer
    queryset = TipoDocumento.objects.all()
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        tipo_documento = TipoDocumento.objects.filter(cod_tipo_documento=pk).first()
        if tipo_documento:
            if tipo_documento.precargado == False:
                if tipo_documento.item_ya_usado == True:
                    raise PermissionDenied('Este tipo de documento ya está siendo usado, por lo cúal no es actualizable')

                serializer = self.serializer_class(tipo_documento, data=request.data, many=False)
                serializer.is_valid(raise_exception=True)
                serializer.save()

                return Response({'success':True, 'detail':'Registro actualizado exitosamente'}, status=status.HTTP_200_OK)
            else:
                raise PermissionDenied('Este es un dato precargado en el sistema, no se puede actualizar')
        else:
            raise NotFound('No se encontró ningún tipo de documento con estos parámetros')


# Views for Personas

class GetPersonasByTipoDocumentoAndNumeroDocumento(generics.GenericAPIView):
    serializer_class = PersonasFilterSerializer
    queryset = Personas.objects.all()

    def get(self, request, tipodocumento, numerodocumento):
        persona = self.queryset.all().filter(tipo_documento=tipodocumento, numero_documento=numerodocumento).first()
        if persona:
            persona_serializer = self.serializer_class(persona)
            return Response({'success':True, 'detail':'Se encontró la siguiente persona', 'data': persona_serializer.data}, status=status.HTTP_200_OK)
        else:
            return Response({'success':False, 'detail':'No existe una persona con los parametros ingresados'}, status=status.HTTP_404_NOT_FOUND)

class GetPersonasByID(generics.GenericAPIView):
    serializer_class = PersonasFilterSerializer
    queryset = Personas.objects.all()
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        persona = Personas.objects.filter(id_persona=pk)
        if persona:
            serializer = self.serializer_class(persona, many=True)
            return Response({'success':True, 'detail':'Se encontró la persona.','data':serializer.data }, status=status.HTTP_200_OK)
        else:
            raise NotFound('No encontró ninguna persona con los parametros ingresados')

class GetPersonaJuridicaByRepresentanteLegal(generics.ListAPIView):
    serializer_class=GetPersonaJuridicaByRepresentanteLegalSerializer

    permission_classes=[IsAuthenticated]
    queryset = Personas.objects.all()

    def get(self,request):
        persona= request.user.persona
        representante_legal=self.queryset.all().filter(representante_legal=persona)
        if representante_legal:
            persona_serializada = self.serializer_class(representante_legal,many=True)
            return Response({'success':True, 'detail':'Se encontraron los siguientes datos.','data': persona_serializada.data}, status=status.HTTP_200_OK)
        raise NotFound('No está asociado en ninguna empresa como representante legal')


# class UpdatePersonaNaturalByself(generics.RetrieveUpdateAPIView):
#     http_method_names = ['patch']
#     serializer_class = PersonaNaturalUpdateSerializer
#     permission_classes = [IsAuthenticated]


#     def patch(self, request):
#         data = request.data
#         persona = request.user.persona
#         previous_persona = copy.copy(persona)

#         if persona.tipo_persona != "N":
#             raise PermissionDenied('No se puede actualizar una persona jurídica con este servicio')

#         if persona.id_persona != persona.id_persona_crea.id_persona:

#             cambio = Util.comparacion_campos_actualizados(data,persona)
#             if cambio:
#                 data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
#                 data['id_persona_ultim_actualiz_diferente_crea'] = persona.id_persona
#         else:
#             data['fecha_ultim_actualiz_diferente_crea'] = None
#             data['id_persona_ultim_actualiz_diferente_crea'] = None

#         persona_serializada = self.serializer_class(persona, data=data, many=False)
#         persona_serializada.is_valid(raise_exception=True)

#         #PARA UTILIZARLO EN EL UTIL
#         data['tipo_persona'] = persona.tipo_persona

#         validaciones_persona = Util.guardar_persona(data)

#         if not validaciones_persona['success']:
#             return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])

#         serializador = persona_serializada.save()

#         # Historico de direcciónes
#         historico_direcciones_validacion(request.data, previous_persona, False)

#         # auditoria actualizar persona
#         usuario = request.user.id_usuario
#         direccion=Util.get_client_ip(request)
#         descripcion = {"Mensaje": "Se actualizaron datos a la siguiente persona:","TipodeDocumentoID": str(serializador.tipo_documento.cod_tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "PrimerNombre": str(serializador.primer_nombre), "PrimerApellido": str(serializador.primer_apellido)}

#         nuevo = {}
#         anterior = {}
#         # Verifico que campos cambiaron y los añado (los campos con llave foranea siempre se guardan)
#         for clave, valor in request.data.items():
#             info = convertir_valores_a_string(getattr(previous_persona, clave))
#             if info != data[clave]:
#                 nuevo[clave] = valor
#                 anterior[clave] = info

#         valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

#         auditoria_data = {
#             "id_usuario" : usuario,
#             "id_modulo" : 1,
#             "cod_permiso": "AC",
#             "subsistema": 'SEGU',
#             "dirip": direccion,
#             "descripcion": json.dumps(descripcion),
#             "valores_actualizados": json.dumps(valores_actualizados)
#         }

#         Util.save_auditoria(auditoria_data)

#         return Response({'success':True, 'detail':'Persona actualizada correctamente'}, status=status.HTTP_201_CREATED)

class UpdatePersonaNaturalByself(generics.RetrieveUpdateAPIView):
    http_method_names = ['patch']
    serializer_class = PersonaNaturalUpdateSerializer
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        """
        Servicio para actualizar información de una persona natural y adjuntar foto de perfil.
        """
        data = request.data.copy()
        persona = request.user.persona
        previous_persona = copy.copy(persona)
        archivos = {}

        if persona.tipo_persona != "N":
            raise PermissionDenied('No se puede actualizar una persona jurídica con este servicio')

        # Validar si hay una nueva foto de perfil
        if request.FILES.get('image_profile'):
            archivo = request.FILES['image_profile']
            extension = archivo.name.split('.')[-1]
            archivo.name = f"{uuid.uuid4()}.{extension}"  # Renombrar archivo con UUID
            archivos["image_profile"] = archivo

        # Si solo se está actualizando la imagen de perfil, evitar validaciones innecesarias
        if "image_profile" in archivos and not any(field in data for field in ["email", "email_empresarial"]):
            usuario = User.objects.get(persona=persona)
            usuario.image_profile = archivos["image_profile"]
            usuario.save()

            return Response({
                'success': True,
                'detail': 'Imagen de perfil actualizada correctamente',
                'data': {
                    "image_profile": usuario.image_profile.url if usuario.image_profile else None
                }
            }, status=status.HTTP_200_OK)

        # Manejo seguro de `id_persona_crea` para evitar `NoneType` error
        if persona.id_persona_crea and persona.id_persona != persona.id_persona_crea.id_persona:
            cambio = Util.comparacion_campos_actualizados(data, persona)
            if cambio:
                data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
                data['id_persona_ultim_actualiz_diferente_crea'] = persona.id_persona
        else:
            data['fecha_ultim_actualiz_diferente_crea'] = None
            data['id_persona_ultim_actualiz_diferente_crea'] = None

        # Serialización y validación de datos
        persona_serializada = self.serializer_class(persona, data=data, partial=True)
        persona_serializada.is_valid(raise_exception=True)

        # PARA UTILIZARLO EN UTIL
        data['tipo_persona'] = persona.tipo_persona

        # Validar datos antes de guardar
        validaciones_persona = Util.guardar_persona(data)
        if not validaciones_persona['success']:
            return Response({
                'success': validaciones_persona['success'],
                'detail': validaciones_persona['detail']
            }, status=validaciones_persona['status'])

        # Guardar la información actualizada de la persona
        persona_actualizada = persona_serializada.save()

        # Guardar la foto de perfil en el modelo `User`
        usuario = User.objects.get(persona=persona_actualizada)
        if "image_profile" in archivos:
            usuario.image_profile = archivos["image_profile"]
            usuario.save()

        # Guardar cambios en el histórico de direcciones
        historico_direcciones_validacion(request.data, previous_persona, False)

        # Auditoría de actualización de persona
        usuario_id = request.user.id_usuario
        direccion = Util.get_client_ip(request)
        descripcion = {
            "Mensaje": "Se actualizaron datos a la siguiente persona:",
            "TipodeDocumentoID": str(persona_actualizada.tipo_documento.cod_tipo_documento),
            "NumeroDocumentoID": str(persona_actualizada.numero_documento),
            "PrimerNombre": str(persona_actualizada.primer_nombre),
            "PrimerApellido": str(persona_actualizada.primer_apellido)
        }

        # Comparar cambios antes y después de la actualización
        nuevo = {}
        anterior = {}
        for clave, valor in request.data.items():
            info = convertir_valores_a_string(getattr(previous_persona, clave, ""))
            if info != data[clave]:
                nuevo[clave] = valor
                anterior[clave] = info

        valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

        auditoria_data = {
            "id_usuario": usuario_id,
            "id_modulo": 1,
            "cod_permiso": "AC",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }

        Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Persona actualizada correctamente',
            'data': {
                "id_persona": persona_actualizada.id_persona,
                "primer_nombre": persona_actualizada.primer_nombre,
                "primer_apellido": persona_actualizada.primer_apellido,
                "tipo_documento": persona_actualizada.tipo_documento.cod_tipo_documento,
                "numero_documento": persona_actualizada.numero_documento,
                "image_profile": usuario.image_profile.url if usuario.image_profile else None
            }
        }, status=status.HTTP_200_OK)

# class UpdatePersonaNaturalAdminPersonas(generics.UpdateAPIView):
#     serializer_class = PersonaNaturalUpdateAdminSerializer
#     permission_classes = [IsAuthenticated]
#     queryset = Personas.objects.all()

#     def put(self,request,id_persona):

#         data = request.data
#         persona_logueada = request.user.persona.id_persona
#         persona = self.queryset.all().filter(id_persona = id_persona).first()
#         id_cargo = data.get('id_cargo', None)
#         tipo_documento = data.get('tipo_documento', None)

#         if persona:
#             persona_previous = copy.copy(persona)
#             if persona.direccion_notificaciones != None:
#                 if data["direccion_notificaciones"] == None:
#                     raise PermissionDenied('No se puede dejar en blanco debido a que ya había una dirección de notificación')

#             if persona.tipo_persona != "N":
#                 raise PermissionDenied('No se puede actualizar una persona jurídica con este servicio')

#             cambio = Util.comparacion_campos_actualizados(data,persona)

#             if persona_logueada != persona.id_persona_crea.id_persona:

#                 if cambio:
#                     data['fecha_ultim_actualiz_diferente_crea'] = datetime.now().date()
#                     data['id_persona_ultim_actualiz_diferente_crea'] = persona_logueada
#             else:
#                 data['fecha_ultim_actualiz_diferente_crea'] = None
#                 data['id_persona_ultim_actualiz_diferente_crea'] = None
#             persona_serializada = self.serializer_class(persona, data=data, many=False)
#             persona_serializada.is_valid(raise_exception=True)

#             #PARA UTILIZARLO EN EL UTIL
#             data['tipo_persona'] = persona.tipo_persona

#             validaciones_persona = Util.guardar_persona(data)

#             if not validaciones_persona['success']:
#                 return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])

#             persona_actualizada = persona_serializada.save()

#             persona_actualizada.fecha_ultim_actualiz_diferente_crea = datetime.now()
#             persona_actualizada.id_persona_ultim_actualiz_diferente_crea = request.user.persona
#             persona_actualizada.save()

#             if id_cargo:
#                 cargo = Cargos.objects.filter(id_cargo=id_cargo)
#                 if cargo:
#                     cargo.update(item_ya_usado=True)

#             if tipo_documento:
#                 tipo = TipoDocumento.objects.filter(cod_tipo_documento=tipo_documento)
#                 if tipo:
#                     tipo.update(item_ya_usado=True)

#             fecha_inicio = data.get("fecha_inicio_cargo_actual")
#             if not fecha_inicio:
#                     fecha_inicio = datetime.now()
#             else:
#                 fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
#                 fecha_ahora = date.today()
#                 if fecha_formateada > fecha_ahora:
#                     raise PermissionDenied('La fecha de inicio del cargo no debe ser superior a la del sistema')

#             fecha_fin = data.get("fecha_a_finalizar_cargo_actual")
#             if not fecha_fin:
#                     fecha_fin = datetime.now()
#             else:
#                 fecha_formateada_fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
#                 fecha_ahora = date.today()
#                 if fecha_formateada_fin < fecha_formateada:
#                     raise PermissionDenied('La fecha de fin del cargo no debe ser inferior a la fecha de inicio del cargo')

#             # Historico de direcciónes
#             historico_direcciones_validacion(request.data, persona_previous, False)

#             # AUDITORIA ACTUALIZAR PERSONA
#             usuario = request.user.id_usuario
#             direccion=Util.get_client_ip(request)
#             descripcion = {"Mensaje": "Se actualizaron datos a la siguiente persona natural por administrador:","TipodeDocumentoID": str(persona_actualizada.tipo_documento.cod_tipo_documento), "NumeroDocumentoID": str(persona_actualizada.numero_documento), "PrimerNombre": str(persona_actualizada.primer_nombre), "PrimerApellido": str(persona_actualizada.primer_apellido)}

#             nuevo = {}
#             anterior = {}
#             # Verifico que campos cambiaron y los añado (los campos con llave foranea siempre se guardan)
#             for clave, valor in request.data.items():
#                 info = convertir_valores_a_string(getattr(persona_previous, clave))
#                 if info != data[clave]:
#                     nuevo[clave] = valor
#                     anterior[clave] = info

#             valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

#             auditoria_data = {
#                 "id_usuario" : usuario,
#                 "id_modulo" : 1,
#                 "cod_permiso": "AC",
#                 "subsistema": 'SEGU',
#                 "dirip": direccion,
#                 "descripcion": json.dumps(descripcion),
#                 "valores_actualizados": json.dumps(valores_actualizados)
#             }
#             Util.save_auditoria(auditoria_data)

#             return Response({'success':True, 'detail':'Se actualizó la persona correctamente'},status=status.HTTP_200_OK)

#         raise NotFound('No existe la persona')

from datetime import datetime

class UpdatePersonaNaturalAdminPersonas(generics.UpdateAPIView):
    serializer_class = PersonaNaturalUpdateAdminSerializer
    permission_classes = [IsAuthenticated]
    queryset = Personas.objects.all()
    lookup_field = "id_persona"  # Configurar para buscar por id_persona

    def patch(self, request, id_persona):
        """
        Servicio para actualizar parcialmente la información de una persona natural
        por un administrador y adjuntar foto de perfil si se proporciona.
        """
        data = request.data.copy()
        persona_logueada = request.user.persona.id_persona
        persona = self.get_object()  # Obtiene la persona a actualizar
        archivos = {}

        if not persona:
            raise NotFound('No existe la persona')

        persona_previous = copy.copy(persona)

        # Validar que la persona sea de tipo Natural
        if persona.tipo_persona != "N":
            raise PermissionDenied('No se puede actualizar una persona jurídica con este servicio')

        # Permitir actualizar solo la imagen sin exigir dirección de notificación
        if "direccion_notificaciones" in data and persona.direccion_notificaciones and not data["direccion_notificaciones"]:
            raise PermissionDenied('No se puede dejar en blanco debido a que ya había una dirección de notificación')

        # Manejo de archivos adjuntos (Imagen de perfil)
        if request.FILES.get('image_profile'):
            archivo = request.FILES['image_profile']
            extension = archivo.name.split('.')[-1]
            archivo.name = f"{uuid.uuid4()}.{extension}"  # Renombrar archivo con UUID
            archivos["image_profile"] = archivo

        # Si solo se está actualizando la imagen, evitar validaciones innecesarias
        if "image_profile" in archivos and not any(field in data for field in ["email", "email_empresarial"]):
            usuario = User.objects.get(persona=persona)
            usuario.image_profile = archivos["image_profile"]
            usuario.save(update_fields=["image_profile"])  # Guardar solo el campo actualizado
            return Response({
                'success': True,
                'detail': 'Imagen de perfil actualizada correctamente',
                'data': {
                    "id_persona": persona.id_persona,
                    "image_profile": usuario.image_profile.url if usuario.image_profile else None
                }
            }, status=status.HTTP_200_OK)

        # Validar cambios en la información de la persona
        cambio = Util.comparacion_campos_actualizados(data, persona)
        if persona_logueada != persona.id_persona_crea.id_persona:
            if cambio:
                data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()  # ✅ Asegura formato correcto
                data['id_persona_ultim_actualiz_diferente_crea'] = persona_logueada
        else:
            data['fecha_ultim_actualiz_diferente_crea'] = None
            data['id_persona_ultim_actualiz_diferente_crea'] = None

        # Serialización y validación de datos
        persona_serializada = self.serializer_class(persona, data=data, partial=True)
        persona_serializada.is_valid(raise_exception=True)

        # Validaciones adicionales antes de guardar
        data['tipo_persona'] = persona.tipo_persona

        # 🔹 Verificar si el email fue enviado antes de validarlo
        if "email" in data or "email_empresarial" in data:
            validaciones_persona = Util.guardar_persona(data)
            if not validaciones_persona['success']:
                return Response({'success': validaciones_persona['success'], 'detail': validaciones_persona['detail']}, status=validaciones_persona['status'])

        # Guardar la información actualizada de la persona
        persona_actualizada = persona_serializada.save()

        # Guardar la foto de perfil en el modelo `User`
        try:
            usuario = User.objects.get(persona=persona_actualizada)
            if "image_profile" in archivos:
                usuario.image_profile = archivos["image_profile"]
                usuario.save(update_fields=["image_profile"])  # Guardar solo el campo actualizado
        except User.DoesNotExist:
            return Response({'success': False, 'detail': 'El usuario asociado no existe'}, status=status.HTTP_400_BAD_REQUEST)

        # Guardar cambios en el histórico de direcciones
        historico_direcciones_validacion(request.data, persona_previous, False)

        # Auditoría de actualización de persona
        usuario_id = request.user.id_usuario
        direccion = Util.get_client_ip(request)
        descripcion = {
            "Mensaje": "Se actualizaron datos a la siguiente persona natural por administrador:",
            "TipodeDocumentoID": str(persona_actualizada.tipo_documento.cod_tipo_documento),
            "NumeroDocumentoID": str(persona_actualizada.numero_documento),
            "PrimerNombre": str(persona_actualizada.primer_nombre),
            "PrimerApellido": str(persona_actualizada.primer_apellido)
        }

        # Comparar cambios antes y después de la actualización
        nuevo, anterior = {}, {}
        for clave, valor in request.data.items():
            info = convertir_valores_a_string(getattr(persona_previous, clave, ""))
            if info != str(valor):
                nuevo[clave] = valor
                anterior[clave] = info

        valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

        auditoria_data = {
            "id_usuario": usuario_id,
            "id_modulo": 1,
            "cod_permiso": "AC",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Se actualizó la persona correctamente',
            'data': {
                "id_persona": persona_actualizada.id_persona,
                "primer_nombre": persona_actualizada.primer_nombre,
                "primer_apellido": persona_actualizada.primer_apellido,
                "tipo_documento": persona_actualizada.tipo_documento.cod_tipo_documento,
                "numero_documento": persona_actualizada.numero_documento,
                "image_profile": usuario.image_profile.url if usuario.image_profile else None
            }
        }, status=status.HTTP_200_OK)




# class UpdatePersonaJuridicaAdminPersonas(generics.UpdateAPIView):
#     serializer_class = PersonaJuridicaUpdateSerializer
#     permission_classes = [IsAuthenticated]
#     queryset = Personas.objects.all()

#     def put (self,request,id_persona):

#         persona_logueada = request.user.persona.id_persona
#         data = request.data
#         persona = self.queryset.all().filter(id_persona = id_persona).first()

#         request.POST._mutable = True

#         if request.FILES.get('archivo_rut'):
#             archivo_rut = request.FILES.get('archivo_rut')
#             nameFile = archivo_rut.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             archivo_rut.name = str(uuid.uuid4()) + "." + extension

#         if request.FILES.get('camaraComercio'):
#             camaraComercio= request.FILES.get('camaraComercio')
#             nameFile = camaraComercio.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             camaraComercio.name = str(uuid.uuid4()) + "." + extension

#         if request.FILES.get('documentoRepresentante'):
#             documentoRepresentante= request.FILES.get('documentoRepresentante')
#             nameFile = documentoRepresentante.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             documentoRepresentante.name = str(uuid.uuid4()) + "." + extension

#         if persona:
#             persona_previous = copy.copy(persona)
#             if persona.tipo_persona != "J":
#                 raise PermissionDenied('No se puede actualizar una persona jurídica con este servicio')

#             cambio = Util.comparacion_campos_actualizados(data,persona)

#             if not persona.id_persona_crea or persona_logueada != persona.id_persona_crea.id_persona:
#                 if cambio:
#                     data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
#                     data['id_persona_ultim_actualiz_diferente_crea'] = persona_logueada
#             else:
#                 data['fecha_ultim_actualiz_diferente_crea'] = None
#                 data['id_persona_ultim_actualiz_diferente_crea'] = None

#             #Validacion de Fecha de cambio de representante legal y fecha de incio de representantele legalñ

#             if str(persona.representante_legal.id_persona) != str(data["representante_legal"]):
#                 data['fecha_cambio_representante_legal'] = datetime.now()
#                 fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
#                 if not fecha_inicio:
#                     fecha_inicio = datetime.now()
#                 else:
#                     fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
#                     fecha_ahora = date.today()

#                     if fecha_formateada > fecha_ahora or fecha_formateada < persona.fecha_inicio_cargo_rep_legal:
#                         raise PermissionDenied('La fecha de inicio del cargo del representante no debe ser superior a la del sistema y tiene que ser mayor a la fecha de inicio del representante legal anterior')

#             else:
#                 fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
#                 if fecha_inicio:
#                     fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
#                     if persona.fecha_inicio_cargo_rep_legal != fecha_formateada:
#                         raise PermissionDenied('No se puede actualizar la fecha de inicio de representante legal sin haber cambiado el representante')
#                 data['fecha_cambio_representante_legal'] = None

#             persona_serializada = self.serializer_class(persona, data=data, many=False)
#             persona_serializada.is_valid(raise_exception=True)

#             #PARA UTILIZARLO EN EL UTIL
#             data['tipo_persona'] = persona.tipo_persona

#             request.POST._mutable = False

#             validaciones_persona = Util.guardar_persona(data)

#             if not validaciones_persona['success']:
#                 return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])

#             persona_actualizada= persona_serializada.save()
#             persona_actualizada.fecha_ultim_actualiz_diferente_crea = datetime.now()
#             persona_actualizada.id_persona_ultim_actualiz_diferente_crea = request.user.persona
#             persona_actualizada.save()

#             # Asignamos los archivos después de serializar
#             persona_actualizada.archivo_rut = archivo_rut
#             persona_actualizada.camaraComercio = camaraComercio
#             persona_actualizada.documentoRepresentante = documentoRepresentante
#             persona_actualizada.save()

#             # Historico de direcciónes
#             historico_direcciones_validacion(request.data, persona_previous, False)

#             # Historico de representantes legales
#             if str(persona_previous.representante_legal.id_persona) != str(data["representante_legal"]):
#                 result_representante = historico_representante_validacion(request.data, persona_previous)

#                 if not result_representante:
#                     return Response({'success': False, 'detail': 'No se encontro al representante legal'}, status=status.HTTP_400_BAD_REQUEST)

#             # AUDITORIA ACTUALIZAR PERSONA
#             usuario = request.user.id_usuario
#             direccion=Util.get_client_ip(request)
#             descripcion = {"Mensaje":"Se actualiza persona por usuario administrador","TipodeDocumentoID": str(persona_actualizada.tipo_documento), "NumeroDocumentoID": str(persona_actualizada.numero_documento), "RazonSocial": str(persona_actualizada.razon_social), "NombreComercial": str(persona_actualizada.nombre_comercial)}

#             nuevo = {}
#             anterior = {}
#             # Verifico que campos cambiaron y los añado (los campos con llave foranea siempre se guardan)
#             for clave, valor in request.data.items():
#                 info = convertir_valores_a_string(getattr(persona_previous, clave))
#                 if info != data[clave]:
#                     nuevo[clave] = valor
#                     anterior[clave] = info

#             valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

#             auditoria_data = {
#                 "id_usuario" : usuario,
#                 "id_modulo" : 1,
#                 "cod_permiso": "AC",
#                 "subsistema": 'SEGU',
#                 "dirip": direccion,
#                 "descripcion": json.dumps(descripcion),
#                 "valores_actualizados": json.dumps(valores_actualizados)
#             }
#             Util.save_auditoria(auditoria_data)

#             return Response({'success':True, 'detail':'Se actualizó la persona correctamente'},status=status.HTTP_200_OK)

#         raise NotFound('No existe la persona')

class UpdatePersonaJuridicaAdminPersonas(generics.UpdateAPIView):
    serializer_class = PersonaJuridicaUpdateSerializer
    permission_classes = [IsAuthenticated]
    queryset = Personas.objects.all()

    def patch(self, request, id_persona):
        """
        Servicio para actualizar parcialmente la información de una persona jurídica
        por un administrador, incluyendo la imagen de perfil y documentos adjuntos.
        """
        data = request.data.copy()
        persona_logueada = request.user.persona.id_persona
        persona = self.queryset.filter(id_persona=id_persona).first()
        archivos = {}

        if not persona:
            raise NotFound('No existe la persona')

        persona_previous = copy.copy(persona)

        if persona.tipo_persona != "J":
            raise PermissionDenied('No se puede actualizar una persona natural con este servicio')

        # Manejo de archivos adjuntos (imagen de perfil y documentos)
        if request.FILES.get('image_profile'):
            archivo = request.FILES['image_profile']
            extension = archivo.name.split('.')[-1]
            archivo.name = f"{uuid.uuid4()}.{extension}"
            archivos["image_profile"] = archivo

        if request.FILES.get('archivo_rut'):
            archivo_rut = request.FILES['archivo_rut']
            extension = archivo_rut.name.split('.')[-1]
            archivo_rut.name = f"{uuid.uuid4()}.{extension}"
            archivos["archivo_rut"] = archivo_rut

        if request.FILES.get('camaraComercio'):
            camaraComercio = request.FILES['camaraComercio']
            extension = camaraComercio.name.split('.')[-1]
            camaraComercio.name = f"{uuid.uuid4()}.{extension}"
            archivos["camaraComercio"] = camaraComercio

        if request.FILES.get('documentoRepresentante'):
            documentoRepresentante = request.FILES['documentoRepresentante']
            extension = documentoRepresentante.name.split('.')[-1]
            documentoRepresentante.name = f"{uuid.uuid4()}.{extension}"
            archivos["documentoRepresentante"] = documentoRepresentante

        # Si solo se está actualizando la imagen, evitar validaciones innecesarias
        if "image_profile" in archivos and not any(field in data for field in ["email", "email_empresarial", "razon_social"]):
            usuario = User.objects.get(persona=persona)
            usuario.image_profile = archivos["image_profile"]
            usuario.save(update_fields=["image_profile"])
            return Response({
                'success': True,
                'detail': 'Imagen de perfil actualizada correctamente',
                'data': {
                    "id_persona": persona.id_persona,
                    "image_profile": usuario.image_profile.url if usuario.image_profile else None
                }
            }, status=status.HTTP_200_OK)

        # Validar cambios en la información de la persona
        cambio = Util.comparacion_campos_actualizados(data, persona)
        if persona_logueada != persona.id_persona_crea.id_persona:
            if cambio:
                data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
                data['id_persona_ultim_actualiz_diferente_crea'] = persona_logueada
        else:
            data['fecha_ultim_actualiz_diferente_crea'] = None
            data['id_persona_ultim_actualiz_diferente_crea'] = None

        # Validar cambios en representante legal
        if str(persona.representante_legal.id_persona) != str(data.get("representante_legal", "")):
            data['fecha_cambio_representante_legal'] = datetime.now()
            fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")

            if not fecha_inicio:
                fecha_inicio = datetime.now()
            else:
                fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                if fecha_formateada > date.today() or fecha_formateada < persona.fecha_inicio_cargo_rep_legal:
                    raise PermissionDenied(
                        'La fecha de inicio del cargo del representante no debe ser superior a la del sistema y '
                        'tiene que ser mayor a la fecha de inicio del representante legal anterior')

        persona_serializada = self.serializer_class(persona, data=data, partial=True)
        persona_serializada.is_valid(raise_exception=True)

        # Validaciones antes de guardar
        data['tipo_persona'] = persona.tipo_persona
        validaciones_persona = Util.guardar_persona(data)

        if not validaciones_persona['success']:
            return Response({'success': validaciones_persona['success'], 'detail': validaciones_persona['detail']}, status=validaciones_persona['status'])

        # Guardar la información actualizada de la persona
        persona_actualizada = persona_serializada.save()

        # Guardar la foto de perfil en el modelo `User`
        try:
            usuario = User.objects.get(persona=persona_actualizada)
            if "image_profile" in archivos:
                usuario.image_profile = archivos["image_profile"]
                usuario.save(update_fields=["image_profile"])
        except User.DoesNotExist:
            return Response({'success': False, 'detail': 'El usuario asociado no existe'}, status=status.HTTP_400_BAD_REQUEST)

        # Asignamos los archivos después de serializar
        if "archivo_rut" in archivos:
            persona_actualizada.archivo_rut = archivos["archivo_rut"]
        if "camaraComercio" in archivos:
            persona_actualizada.camaraComercio = archivos["camaraComercio"]
        if "documentoRepresentante" in archivos:
            persona_actualizada.documentoRepresentante = archivos["documentoRepresentante"]
        persona_actualizada.save()

        # Auditoría de actualización de persona
        usuario_id = request.user.id_usuario
        direccion = Util.get_client_ip(request)
        descripcion = {
            "Mensaje": "Se actualizaron datos a la siguiente persona jurídica por administrador:",
            "TipodeDocumentoID": str(persona_actualizada.tipo_documento.cod_tipo_documento),
            "NumeroDocumentoID": str(persona_actualizada.numero_documento),
            "RazonSocial": str(persona_actualizada.razon_social),
            "NombreComercial": str(persona_actualizada.nombre_comercial)
        }

        # Comparar cambios antes y después de la actualización
        nuevo, anterior = {}, {}
        for clave, valor in request.data.items():
            info = convertir_valores_a_string(getattr(persona_previous, clave, ""))
            if info != str(valor):
                nuevo[clave] = valor
                anterior[clave] = info

        valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

        auditoria_data = {
            "id_usuario": usuario_id,
            "id_modulo": 1,
            "cod_permiso": "AC",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Se actualizó la persona correctamente',
            'data': {
                "id_persona": persona_actualizada.id_persona,
                "razon_social": persona_actualizada.razon_social,
                "nombre_comercial": persona_actualizada.nombre_comercial,
                "image_profile": usuario.image_profile.url if usuario.image_profile else None
            }
        }, status=status.HTTP_200_OK)



class RegisterPersonaJuridicaAdmin(generics.CreateAPIView):
    serializer_class = PersonaJuridicaPostSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        persona = request.data
        persona_logueada = request.user.persona.id_persona
        request.POST._mutable = True

        if request.FILES.get('archivo_rut'):
            archivo_rut = request.FILES.get('archivo_rut')
            nameFile = archivo_rut.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            archivo_rut.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar rut'}, status=status.HTTP_400_BAD_REQUEST)

        if request.FILES.get('camaraComercio'):
            camaraComercio= request.FILES.get('camaraComercio')
            nameFile = camaraComercio.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            camaraComercio.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar camara de comercio'}, status=status.HTTP_400_BAD_REQUEST)

        if request.FILES.get('documentoRepresentante'):
            documentoRepresentante= request.FILES.get('documentoRepresentante')
            nameFile = documentoRepresentante.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            documentoRepresentante.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar documento del representante'}, status=status.HTTP_400_BAD_REQUEST)

        persona['id_persona_crea'] = persona_logueada
        id_cargo = persona.get('id_cargo', None)
        tipo_documento = persona.get('tipo_documento', None)

        request.POST._mutable = False

        serializer = self.serializer_class(data=persona)
        serializer.is_valid(raise_exception=True)

        validaciones_persona = Util.guardar_persona(persona)

        if not validaciones_persona['success']:
            return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])

        serializador = serializer.save()
        serializador.archivo_rut = archivo_rut
        serializador.camaraComercio = camaraComercio
        serializador.documentoRepresentante = documentoRepresentante
        serializador.save()

        # persona_creada = Personas.objects.filter(id_persona=serializador.id_persona)
        # if persona_creada:
        #     persona_creada.update(archivo_rut=persona['archivo_rut'], camaraComercio=persona['camaraComercio'],
        #                           documentoRepresentante=persona['documentoRepresentante'])

        if id_cargo:
            cargo = Cargos.objects.filter(id_cargo=id_cargo)
            if cargo:
                cargo.update(item_ya_usado=True)

        if tipo_documento:
            tipo = TipoDocumento.objects.filter(cod_tipo_documento=tipo_documento)
            if tipo:
                tipo.update(item_ya_usado=True)


        # Historico de direcciónes
        historico_direcciones_validacion(request.data, serializador, True)

        # Historico de representantes legales
        result_representante = historico_representante_validacion(request.data, serializador)

        if not result_representante:
            return Response({'success': False, 'detail': 'No se encontro al representante legal'}, status=status.HTTP_400_BAD_REQUEST)

        # AUDITORIA CREAR PERSONA
        usuario = request.user.id_usuario
        descripcion = {"Mensaje":"Se crea persona juridica por usuario administrador", "TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "RazonSocial": str(serializador.razon_social), "NombreComercial": str(serializador.nombre_comercial)}
        direccion=Util.get_client_ip(request)
        valores_actualizados = {"create": {"Nuevo": {"TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "RazonSocial": str(serializador.razon_social), "NombreComercial": str(serializador.nombre_comercial)}}}

        auditoria_data = {
            "id_usuario" : usuario,
            "id_modulo" : 1,
            "cod_permiso": "CR",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        return Response({'success':True, 'detail':'Se creo la persona jurídica correctamente'}, status=status.HTTP_201_CREATED)


class RegisterPersonaNaturalAdmin(generics.CreateAPIView):
    serializer_class = PersonaNaturalPostAdminSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        persona = request.data
        persona_logueada = request.user.persona.id_persona
        persona['id_persona_crea'] = persona_logueada
        id_cargo = persona.get('id_cargo', None)
        tipo_documento = persona.get('tipo_documento', None)

        serializer = self.serializer_class(data=persona)
        serializer.is_valid(raise_exception=True)
    
        validaciones_persona = Util.guardar_persona(persona)
        if not validaciones_persona['success']:
            return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])

        serializador = serializer.save()

        if id_cargo:
            cargo = Cargos.objects.filter(id_cargo=id_cargo)
            if cargo:
                cargo.update(item_ya_usado=True)

        if tipo_documento:
            tipo = TipoDocumento.objects.filter(cod_tipo_documento=tipo_documento)
            if tipo:
                tipo.update(item_ya_usado=True)

        fecha_inicio = persona.get("fecha_inicio_cargo_actual")
        if not fecha_inicio:
                fecha_inicio = datetime.now()
        else:
            fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fecha_ahora = date.today()
            if fecha_formateada > fecha_ahora:
                raise PermissionDenied('La fecha de inicio del cargo no debe ser superior a la del sistema')

        fecha_fin = persona.get("fecha_a_finalizar_cargo_actual")
        if not fecha_fin:
                fecha_fin = datetime.now()
        else:
            fecha_formateada_fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            fecha_ahora = date.today()
            if fecha_formateada_fin < fecha_ahora:
                raise PermissionDenied('La fecha de fin del cargo no debe ser inferior a la del sistema')
            if fecha_formateada_fin < fecha_formateada:
                raise PermissionDenied('La fecha de fin del cargo no debe ser inferior a la fecha de inicio del cargo')

        # Historico de direcciónes
        historico_direcciones_validacion(request.data, serializador, True)

        # AUDITORIA CREAR PERSONA
        usuario = request.user.id_usuario
        descripcion = {"Mensaje":"Se crea persona natural por usuario administrador", "TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "PrimerNombre": str(serializador.primer_nombre), "PrimerApellido": str(serializador.primer_apellido)}
        direccion=Util.get_client_ip(request)
        valores_actualizados = {"create": {"Nuevo": {"TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "PrimerNombre": str(serializador.primer_nombre), "PrimerApellido": str(serializador.primer_apellido)}}}


        auditoria_data = {
            "id_usuario" : usuario,
            "id_modulo" : 1,
            "cod_permiso": "CR",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        
        # Buscar si existe un usuario relacionado con la persona recién creada
        usuario_relacionado = User.objects.filter(persona=serializador).first()

        # Verificar si el usuario existe y obtener su nombre
        nombre_usuario = usuario_relacionado.nombre_de_usuario if usuario_relacionado else "Usuario Desconocido"

        # NOTIFICACIÓN POR CORREO
        subject = "Registro exitoso Fedecacao"
        template = "email-register-persona-natural.html"
        Util.notificacion(serializador, subject, template, nombre_de_usuario=nombre_usuario)

        return Response({'success':True, 'detail':'Se creo la persona natural correctamente', 'data':serializer.data}, status=status.HTTP_201_CREATED)


# class UpdatePersonaJuridicaBySelf(generics.UpdateAPIView):
#     http_method_names = ['patch']
#     serializer_class = PersonaJuridicaUpdateSerializer
#     permission_classes = [IsAuthenticated]
#     queryset = Personas.objects.all()

#     def patch(self,request):

#         data = request.data
#         persona = request.user.persona
#         previous_persona = copy.copy(persona)

#         request.POST._mutable = True

#         if request.FILES.get('archivo_rut'):
#             archivo_rut = request.FILES.get('archivo_rut')
#             nameFile = archivo_rut.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             archivo_rut.name = str(uuid.uuid4()) + "." + extension

#         if request.FILES.get('camaraComercio'):
#             camaraComercio= request.FILES.get('camaraComercio')
#             nameFile = camaraComercio.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             camaraComercio.name = str(uuid.uuid4()) + "." + extension

#         if request.FILES.get('documentoRepresentante'):
#             documentoRepresentante= request.FILES.get('documentoRepresentante')
#             nameFile = documentoRepresentante.name  # Obtengo nombre del archivo
#             arreglo = nameFile.split(".")  # separo por .
#             lenArr = len(arreglo)  # arreglo del string del nombre del archivo
#             extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
#             documentoRepresentante.name = str(uuid.uuid4()) + "." + extension

#         if persona.tipo_persona != "J":
#             raise PermissionDenied('No se puede actualizar una persona natural con este servicio')

#         if persona.id_persona != persona.id_persona_crea.id_persona:
#             cambio = Util.comparacion_campos_actualizados(data,persona)
#             if cambio:
#                 data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
#                 data['id_persona_ultim_actualiz_diferente_crea'] = persona.id_persona
#         else:
#             data['fecha_ultim_actualiz_diferente_crea'] = None
#             data['id_persona_ultim_actualiz_diferente_crea'] = None

#         #Validacion de Fecha de cambio de representante legal y fecha de incio de representantele legalñ
#         if str(persona.representante_legal.id_persona) != str(data["representante_legal"]):
#             data['fecha_cambio_representante_legal'] = datetime.now()

#             fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
#             if not fecha_inicio:
#                 fecha_inicio = datetime.now()
#             else:
#                 fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
#                 fecha_ahora = date.today()
#                 if fecha_formateada > fecha_ahora or fecha_formateada < persona.fecha_inicio_cargo_rep_legal:
#                     raise PermissionDenied('La fecha de inicio del cargo del representante no debe ser superior a la del sistema y tiene que ser mayor a la fecha de inicio del representante legal anterior')

#         else:
#             fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
#             if fecha_inicio:
#                 fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
#                 if persona.fecha_inicio_cargo_rep_legal != fecha_formateada:
#                     raise PermissionDenied('No se puede actualizar la fecha de inicio de representante legal sin haber cambiado el representante')
#             data['fecha_cambio_representante_legal'] = None

#         persona_serializada = self.serializer_class(persona, data=data, many=False)
#         persona_serializada.is_valid(raise_exception=True)

#         #PARA UTULIZARLO EN EL UTIL
#         data['tipo_persona'] = persona.tipo_persona

#         request.POST._mutable = False

#         validaciones_persona = Util.guardar_persona(data)
#         if not validaciones_persona['success']:
#             return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])       

#         serializador = persona_serializada.save()
#         serializador.archivo_rut = archivo_rut
#         serializador.camaraComercio = camaraComercio
#         serializador.documentoRepresentante = documentoRepresentante
#         serializador.save()


#         # Historico de direcciónes
#         historico_direcciones_validacion(request.data, previous_persona, False)

#         # Historico de representantes legales
#         if str(previous_persona.representante_legal.id_persona) != str(data["representante_legal"]):
#             result_representante = historico_representante_validacion(request.data, previous_persona)

#             if not result_representante:
#                 return Response({'success': False, 'detail': 'No se encontro al representante legal'}, status=status.HTTP_400_BAD_REQUEST)

#         # auditoria actualizar persona
#         usuario = request.user.id_usuario
#         direccion=Util.get_client_ip(request)
#         descripcion = {"TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "RazonSocial": str(serializador.razon_social), "NombreComercial": str(serializador.nombre_comercial)}
#         nuevo = {}
#         anterior = {}
#         # Verifico que campos cambiaron y los añado (los campos con llave foranea siempre se guardan)
#         for clave, valor in request.data.items():
#             info = convertir_valores_a_string(getattr(previous_persona, clave))
#             if info != data[clave]:
#                 nuevo[clave] = valor
#                 anterior[clave] = info

#         valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

#         auditoria_data = {
#             "id_usuario" : usuario,
#             "id_modulo" : 1,
#             "cod_permiso": "AC",
#             "subsistema": 'SEGU',
#             "dirip": direccion,
#             "descripcion": json.dumps(descripcion),
#             "valores_actualizados": json.dumps(valores_actualizados)
#         }
#         Util.save_auditoria(auditoria_data)

#         return Response({'success':True, 'detail':'Persona actualizada correctamente'}, status=status.HTTP_201_CREATED)


class UpdatePersonaJuridicaBySelf(generics.UpdateAPIView):
    http_method_names = ['patch']
    serializer_class = PersonaJuridicaUpdateSerializer
    permission_classes = [IsAuthenticated]
    queryset = Personas.objects.all()

    def patch(self, request):
        """
        Servicio para actualizar información de una persona jurídica y adjuntar documentos.
        """
        data = request.data.copy()
        persona = request.user.persona
        previous_persona = copy.copy(persona)
        archivos = {}

        if persona.tipo_persona != "J":
            raise PermissionDenied('No se puede actualizar una persona natural con este servicio')

        # Manejo de archivos adjuntos
        for field in ['archivo_rut', 'camaraComercio', 'documentoRepresentante']:
            if request.FILES.get(field):
                archivo = request.FILES[field]
                extension = archivo.name.split('.')[-1]
                archivo.name = f"{uuid.uuid4()}.{extension}"  # Renombrar archivo con UUID
                archivos[field] = archivo

        # Validar si hay una nueva foto de perfil
        if request.FILES.get('image_profile'):
            archivo = request.FILES['image_profile']
            extension = archivo.name.split('.')[-1]
            archivo.name = f"{uuid.uuid4()}.{extension}"  # Renombrar archivo con UUID
            archivos["image_profile"] = archivo

        # Si solo se está actualizando la imagen de perfil, evitar validaciones innecesarias
        if "image_profile" in archivos and not any(field in data for field in ["razon_social", "nombre_comercial"]):
            usuario = User.objects.get(persona=persona)
            usuario.image_profile = archivos["image_profile"]
            usuario.save()

            return Response({
                'success': True,
                'detail': 'Imagen de perfil actualizada correctamente',
                'data': {
                    "image_profile": usuario.image_profile.url if usuario.image_profile else None
                }
            }, status=status.HTTP_200_OK)

        # Verificar cambios en la información
        if persona.id_persona_crea and persona.id_persona != persona.id_persona_crea.id_persona:
            cambio = Util.comparacion_campos_actualizados(data, persona)
            if cambio:
                data['fecha_ultim_actualiz_diferente_crea'] = datetime.now()
                data['id_persona_ultim_actualiz_diferente_crea'] = persona.id_persona
        else:
            data['fecha_ultim_actualiz_diferente_crea'] = None
            data['id_persona_ultim_actualiz_diferente_crea'] = None

        # Validación de fecha de cambio de representante legal
        if "representante_legal" in data and str(persona.representante_legal.id_persona) != str(data["representante_legal"]):
            data['fecha_cambio_representante_legal'] = datetime.now()

            fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
            if not fecha_inicio:
                fecha_inicio = datetime.now()
            else:
                fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                fecha_ahora = date.today()
                if fecha_formateada > fecha_ahora or fecha_formateada < persona.fecha_inicio_cargo_rep_legal:
                    raise PermissionDenied('La fecha de inicio del cargo del representante no debe ser superior a la del sistema y tiene que ser mayor a la fecha de inicio del representante legal anterior')
        else:
            fecha_inicio = data.get("fecha_inicio_cargo_rep_legal")
            if fecha_inicio:
                fecha_formateada = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
                if persona.fecha_inicio_cargo_rep_legal != fecha_formateada:
                    raise PermissionDenied('No se puede actualizar la fecha de inicio de representante legal sin haber cambiado el representante')
            data['fecha_cambio_representante_legal'] = None

        # Serialización y validación de datos
        persona_serializada = self.serializer_class(persona, data=data, partial=True)
        persona_serializada.is_valid(raise_exception=True)

        # Validar antes de guardar
        validaciones_persona = Util.guardar_persona(data)
        if not validaciones_persona['success']:
            return Response({'success': validaciones_persona['success'], 'detail': validaciones_persona['detail']}, status=validaciones_persona['status'])

        # Guardar la información actualizada de la persona
        persona_actualizada = persona_serializada.save()

        # Guardar archivos en el modelo `Personas`
        for field, archivo in archivos.items():
            setattr(persona_actualizada, field, archivo)
        persona_actualizada.save()

        # Guardar la foto de perfil en el modelo `User`
        usuario = User.objects.get(persona=persona_actualizada)
        if "image_profile" in archivos:
            usuario.image_profile = archivos["image_profile"]
            usuario.save()

        # Guardar cambios en el histórico de direcciones
        historico_direcciones_validacion(request.data, previous_persona, False)

        # Histórico de representantes legales
        if "representante_legal" in data and str(previous_persona.representante_legal.id_persona) != str(data["representante_legal"]):
            result_representante = historico_representante_validacion(request.data, previous_persona)
            if not result_representante:
                return Response({'success': False, 'detail': 'No se encontró al representante legal'}, status=status.HTTP_400_BAD_REQUEST)

        # Auditoría de actualización de persona
        usuario_id = request.user.id_usuario
        direccion = Util.get_client_ip(request)
        descripcion = {
            "TipodeDocumentoID": str(persona_actualizada.tipo_documento),
            "NumeroDocumentoID": str(persona_actualizada.numero_documento),
            "RazonSocial": str(persona_actualizada.razon_social),
            "NombreComercial": str(persona_actualizada.nombre_comercial)
        }

        # Comparar cambios antes y después de la actualización
        nuevo = {}
        anterior = {}
        for clave, valor in request.data.items():
            info = convertir_valores_a_string(getattr(previous_persona, clave, ""))
            if info != data[clave]:
                nuevo[clave] = valor
                anterior[clave] = info

        valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

        auditoria_data = {
            "id_usuario": usuario_id,
            "id_modulo": 1,
            "cod_permiso": "AC",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        return Response({
            'success': True,
            'detail': 'Persona actualizada correctamente',
            'data': {
                "id_persona": persona_actualizada.id_persona,
                "razon_social": persona_actualizada.razon_social,
                "nombre_comercial": persona_actualizada.nombre_comercial,
                "tipo_documento": persona_actualizada.tipo_documento.cod_tipo_documento,
                "numero_documento": persona_actualizada.numero_documento,
                "image_profile": usuario.image_profile.url if usuario.image_profile else None
            }
        }, status=status.HTTP_200_OK)

# Views for Historico Direcciones
class HistoricoDireccionByIdPersona(generics.ListAPIView):
    serializer_class = HistoricoDireccionSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if pk:
            queryset = HistoricoDireccion.objects.filter(id_persona=pk)
            if queryset:
                serializer = self.serializer_class(queryset, many=True)
                return Response({'success':True, 'detail':'Se encontraron los siguientes datos', 'data': serializer.data}, status=status.HTTP_200_OK)
            else:
                return Response({'success':False, 'detail':'No se encontraron datos relacionados a la busqueda', 'data': []}, status=status.HTTP_404_NOT_FOUND)
        else:
            raise NotFound('Debe ingresar id de la persona')


class GetCargosList(generics.ListAPIView):
    serializer_class = CargosSerializer

    def get(self, request):
        cargos = Cargos.objects.filter(activo=True).order_by('nombre')
        serializador = self.serializer_class(cargos, many=True)
        if cargos:
            return Response({'success':True, 'detail':'Se encontraron cargos', 'data':serializador.data}, status=status.HTTP_200_OK)
        else:
            return Response({'success':False, 'detail':'No se encontró ningún cargo'}, status=status.HTTP_404_NOT_FOUND)


class RegisterCargos(generics.CreateAPIView):
    serializer_class =  CargosSerializer
    queryset = Cargos.objects.all()
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        serializador = self.serializer_class(data=data)
        serializador.is_valid(raise_exception=True)
        serializador.save()
        return Response({'success':True, 'detail':'Se ha creado el cargo exitosamente'}, status=status.HTTP_201_CREATED)


class UpdateCargos(generics.UpdateAPIView):
    serializer_class = CargosSerializer
    queryset = Cargos.objects.all()
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        cargo = Cargos.objects.filter(id_cargo=pk).first()

        if cargo:
            if not cargo.item_ya_usado:
                serializer = self.serializer_class(cargo, data=request.data)
                serializer.is_valid(raise_exception=True)
                serializer.save()
                return Response({'success':True, 'detail':'Registro actualizado exitosamente'}, status=status.HTTP_201_CREATED)
            else:
                raise PermissionDenied('Este cargo ya está siendo usado, por lo cual no es actualizable')
        else:
            raise NotFound('No existe el cargo')

class DeleteCargo(generics.DestroyAPIView):
    serializer_class = CargosSerializer
    queryset = Cargos.objects.all()
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        cargo = Cargos.objects.filter(id_cargo=pk).first()
        if cargo:
            if not cargo.item_ya_usado:
                cargo.delete()
                return Response({'success':True, 'detail':'El cargo ha sido eliminado exitosamente'}, status=status.HTTP_200_OK)
            else:
                raise PermissionDenied('Este cargo ya está siendo usado, no se pudo eliminar. Intente desactivar')
        else:
            raise NotFound('No existe el cargo')

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size' 
    max_page_size = 100  

    def get_paginated_response(self, data):
        total_pages = math.ceil(self.page.paginator.count / self.page.paginator.per_page)
        current_page = self.page.number

        return Response({
            "success": True,
            "count": self.page.paginator.count,
            "total_pages": total_pages,
            "current_page": current_page,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "data": data
        })
    
class GetPersonasByFilters(generics.ListAPIView):
    serializer_class = PersonasFilterSerializer
    queryset = Personas.objects.all()
    pagination_class = CustomPagination

    def get(self, request):
        filter = {}
        for key, value in request.query_params.items():
            if key in ['numero_documento', 'primer_nombre', 'primer_apellido', 'razon_social', 'nombre_comercial', 'tipo_documento', 'tipo_persona']:
                if value:
                    filter[key] = value if key in ['tipo_documento', 'tipo_persona'] else value + '__icontains'

        personas = self.queryset.filter(**filter)

        # Aplicar paginación correctamente
        page = self.paginate_queryset(personas)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        # Si no hay paginación, devolver datos sin paginar
        serializer = self.get_serializer(personas, many=True)
        return Response({
            'success': True,
            'detail': 'Se encontraron las siguientes personas que coinciden con los criterios de búsqueda',
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class CreatePersonaJuridicaAndUsuario(generics.CreateAPIView):

    serializer_class = PersonaJuridicaPostSerializer
    serializer_class_usuario = RegisterExternoSerializer
    queryset = Personas.objects.all()

    def post(self,request):

        data = request.data
        request.POST._mutable = True
        #CREACION DE PERSONA JURIDICA
        serializer = self.serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        archivo_rut = None


        if request.FILES.get('archivo_rut'):
            # data['archivo_rut'] = request.FILES.get('archivo_rut')
            archivo_rut = request.FILES.get('archivo_rut')
            nameFile = archivo_rut.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            archivo_rut.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar rut'}, status=status.HTTP_400_BAD_REQUEST)

        if request.FILES.get('camaraComercio'):
            # data['camaraComercio']= request.FILES.get('camaraComercio')
            camaraComercio= request.FILES.get('camaraComercio')
            nameFile = camaraComercio.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            camaraComercio.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar camara de comercio'}, status=status.HTTP_400_BAD_REQUEST)

        if request.FILES.get('documentoRepresentante'):
            # data['documentoRepresentante']= request.FILES.get('documentoRepresentante')
            documentoRepresentante= request.FILES.get('documentoRepresentante')
            nameFile = documentoRepresentante.name  # Obtengo nombre del archivo
            arreglo = nameFile.split(".")  # separo por .
            lenArr = len(arreglo)  # arreglo del string del nombre del archivo
            extension = arreglo[lenArr - 1]  # ultimo arreglo que contiene extension
            documentoRepresentante.name = str(uuid.uuid4()) + "." + extension
        else:
            return Response({'success': False, 'detail': 'Para creación de persona juridica es obligatorio anexar documento del representante'}, status=status.HTTP_400_BAD_REQUEST)

        validaciones_persona = Util.guardar_persona(data)

        if not validaciones_persona['success']:
            return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])       

        #CREACION DE USUARIO PARA LA PERSONA JURIDICA
        redirect_url=request.data.get('redirect_url','')
        redirect_url=quote_plus(redirect_url)

        if not request.data.get('nombre_de_usuario'):
            return Response({'success': False, 'detail': 'Nombre de usuario es requerido'}, status=status.HTTP_400_BAD_REQUEST)

        if " " in data['nombre_de_usuario']:
            raise PermissionDenied('No puede contener espacios en el nombre de usuario')
        #GUARDAR PERSONA
        serializador = serializer.save()
        serializador.id_persona_crea = serializador
        serializador.archivo_rut = archivo_rut
        serializador.camaraComercio = camaraComercio
        serializador.documentoRepresentante = documentoRepresentante
        
        serializador.save()

        # persona_creada = Personas.objects.filter(id_persona=serializador.id_persona)
        # if persona_creada:
        #     persona_creada.update(archivo_rut=data['archivo_rut'], camaraComercio=data['camaraComercio'],
        #                           documentoRepresentante=data['documentoRepresentante'])

        #USUARIO
        data['creado_por_portal'] = True
        data['is_active'] = False
        data['persona'] = serializador.id_persona

        request.POST._mutable = False

        serializer = self.serializer_class_usuario(data=data)
        serializer.is_valid(raise_exception=True)
        if not data['nombre_de_usuario']:
            return Response({'success': False, 'detail': 'Nombre de usuario es requerido'}, status=status.HTTP_400_BAD_REQUEST)
        nombre_de_usuario = str(serializer.validated_data.get('nombre_de_usuario', '')).lower()
        serializer_response = serializer.save()


        #ASIGNARLE ROL USUARIO EXTERNO POR DEFECTO
        rol = Roles.objects.get(id_rol=2)
        usuario_por_asignar = User.objects.get(nombre_de_usuario=nombre_de_usuario)
        UsuariosRol.objects.create(
            id_rol = rol,
            id_usuario = usuario_por_asignar
        )

        # Historico de direcciónes
        historico_direcciones_validacion(request.data, serializador, True)

        # Historico de representantes legales
        result_representante = historico_representante_validacion(request.data, serializador)

        if not result_representante:
            return Response({'success': False, 'detail': 'No se encontro al representante legal'}, status=status.HTTP_400_BAD_REQUEST)


        # AUDITORIA AL REGISTRAR USUARIO
        dirip = Util.get_client_ip(request)
        descripcion = {"Mensaje": "Se crea usuario", 'NombreUsuario': str(request.data["nombre_de_usuario"]).lower()}
        valores_actualizados = {"create": {"Nuevo": {'NombreUsuario': str(request.data["nombre_de_usuario"]).lower()}}}

        auditoria_data = {
            'id_usuario': serializer_response.pk,
            'id_modulo': 1,
            'cod_permiso': 'CR',
            'subsistema': 'SEGU',
            'dirip': dirip,
            'descripcion': json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        #AUDITORIA AL ASIGNARLE ROL DE USUARIO EXTERNO POR DEFECTO
        dirip = Util.get_client_ip(request)
        descripcion = {"Mensaje":"Se asigna rol", "NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}
        valores_actualizados = {"create": {"Nuevo": {"NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}}}
        auditoria_data = {
            'id_usuario': serializer_response.pk,
            'id_modulo': 2,
            'cod_permiso': 'CR',
            'subsistema': 'SEGU',
            'dirip': dirip,
            'descripcion': json.dumps(descripcion),
            'valores_actualizados': json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        # AUDITORIA CREAR PESONA
        descripcion = {"Mensaje":"Se crea persona","TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "RazonSocial": str(serializador.razon_social), "NombreComercial": str(serializador.nombre_comercial)}
        direccion=Util.get_client_ip(request)

        valores_actualizados = {"create": {"Nuevo": {"TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "RazonSocial": str(serializador.razon_social), "NombreComercial": str(serializador.nombre_comercial)}}}

        auditoria_data = {
            "id_usuario" : serializer_response.pk,
            "id_modulo" : 1,
            "cod_permiso": "CR",
            "subsistema": 'SEGU',
            "dirip": direccion,
            "descripcion": json.dumps(descripcion),
            "valores_actualizados": json.dumps(valores_actualizados)
        }
        Util.save_auditoria(auditoria_data)

        #NOTIFICACIÓN POR CORREO
        subject = "Registro exitoso Fedecaco"
        template = "email-register-persona-juridica.html"
        Util.notificacion(serializador, subject, template, nombre_de_usuario=nombre_de_usuario)


        return Response({'success':True, 'detail':'Se creo la persona jurídica y el usuario correctamente'},status=status.HTTP_200_OK)


class CreatePersonaNaturalAndUsuario(generics.CreateAPIView):

    serializer_class = PersonaNaturalPostSerializer
    serializer_class_usuario = RegisterExternoSerializer
    queryset = Personas.objects.all()

    def post(self,request):
        try:
            data = request.data
            fecha_nacimiento_str = data['fecha_nacimiento']

            try:
                fecha_nacimiento = datetime.strptime(fecha_nacimiento_str, '%Y-%m-%d').date()
            except ValueError:
                raise ValidationError('Formato de fecha de nacimiento inválido')

            if fecha_nacimiento >= datetime.now().date():
                raise ValidationError('La fecha de nacimiento es incorrecta')

            #CREACION DE PERSONA

            serializer_persona = self.serializer_class(data=data)
            serializer_persona.is_valid(raise_exception=True)

            validaciones_persona = Util.guardar_persona(data)

            if not validaciones_persona['success']:
                return Response({'success':validaciones_persona['success'], 'detail':validaciones_persona['detail']}, status=validaciones_persona['status'])       

            #CREACION DE USUARIO

            if not request.data.get('nombre_de_usuario'):
                return Response({'success': False, 'detail': 'Nombre de usuario es requerido'}, status=status.HTTP_400_BAD_REQUEST)

            if " " in data['nombre_de_usuario']:
                raise PermissionDenied('No puede contener espacios en el nombre de usuario')

            #GUARDAR PERSONA
            serializador = serializer_persona.save()
            serializador.id_persona_crea = serializador
            serializador.save()

            data['creado_por_portal'] = True
            data['is_active'] = False
            data['persona'] = serializador.id_persona

            serializer = self.serializer_class_usuario(data=data)
            serializer.is_valid(raise_exception=True)

            nombre_de_usuario = str(serializer.validated_data.get('nombre_de_usuario', '')).lower()


            serializer_response = serializer.save()
            serializer_response.id_usuario_creador = serializer_response
            serializer_response.save()

            #ASIGNARLE ROL USUARIO EXTERNO POR DEFECTO
            rol = Roles.objects.get(id_rol=2)
            usuario_por_asignar = User.objects.get(nombre_de_usuario=nombre_de_usuario)
            UsuariosRol.objects.create(
                id_rol = rol,
                id_usuario = usuario_por_asignar
            )

            # Historico de direcciónes
            historico_direcciones_validacion(request.data, serializador, True)

            # AUDITORIA AL REGISTRAR USUARIO
            dirip = Util.get_client_ip(request)
            descripcion = {"Mensaje": "Se crea usuario", "NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}
            valores_actualizados = {"create": {"Nuevo": {"NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}}}

            auditoria_data = {
                "id_usuario": serializer_response.pk,
                "id_modulo": 1,
                "cod_permiso": 'CR',
                "subsistema": 'SEGU',
                "dirip": dirip,
                "descripcion": json.dumps(descripcion),
                "valores_actualizados": json.dumps(valores_actualizados)
            }
            Util.save_auditoria(auditoria_data)

            #AUDITORIA AL ASIGNARLE ROL DE USUARIO EXTERNO POR DEFECTO
            dirip = Util.get_client_ip(request)
            descripcion = {"Mensaje":"Se asigna rol", "NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}
            valores_actualizados = {"create": {"Nuevo": {"NombreUsuario": str(request.data["nombre_de_usuario"]).lower()}}}
            auditoria_data = {
                "id_usuario": serializer_response.pk,
                "id_modulo": 2,
                "cod_permiso": 'CR',
                "subsistema": 'SEGU',
                "dirip": dirip,
                "descripcion": json.dumps(descripcion),
                "valores_actualizados": json.dumps(valores_actualizados)
            }
            Util.save_auditoria(auditoria_data)

            # AUDITORIA CREAR PESONA
            descripcion = {"Mensaje":"Se crea persona","TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "PrimerNombre": str(serializador.primer_nombre), "PrimerApellido": str(serializador.primer_apellido)}
            direccion=Util.get_client_ip(request)

            valores_actualizados = {"create": {"Nuevo": {"TipodeDocumentoID": str(serializador.tipo_documento), "NumeroDocumentoID": str(serializador.numero_documento), "PrimerNombre": str(serializador.primer_nombre), "PrimerApellido": str(serializador.primer_apellido)}}}

            auditoria_data = {
                "id_usuario" : serializer_response.pk,
                "id_modulo" : 1,
                "cod_permiso": "CR",
                "subsistema": 'SEGU',
                "dirip": direccion,
                "descripcion": json.dumps(descripcion),
                "valores_actualizados": json.dumps(valores_actualizados)
            }
            Util.save_auditoria(auditoria_data)


            #NOTIFICACIÓN POR CORREO
            subject = "Registro exitoso Fedecaco"
            template = "email-register-persona-natural.html"
            Util.notificacion(serializador, subject, template, nombre_de_usuario=nombre_de_usuario)


            return Response({'success':True, 'detail':'Se creo la persona natural y el usuario correctamente'},status=status.HTTP_200_OK)

        except ValidationError  as e:
            #error_message = {'error': }
            raise ValidationError(e.detail)



class AutorizacionNotificacionesPersonas(generics.RetrieveUpdateAPIView):
    queryset = Personas.objects.all()
    permission_classes = [IsAuthenticated]

    def put(self, request):
        persona_ = self.request.user.id_usuario
        persona = self.request.user.persona
        data = request.data
        previous_user = copy.copy(persona)

        if 'acepta_autorizacion_email' in data and 'acepta_autorizacion_sms' in data:
            acepta_autorizacion_email = data['acepta_autorizacion_email']
            acepta_autorizacion_sms = data['acepta_autorizacion_sms']

            persona.acepta_notificacion_email = acepta_autorizacion_email
            persona.acepta_notificacion_sms = acepta_autorizacion_sms
            persona.save()

            # AUDITORIA AUTORIZACION NOTIFICACIONES
            dirip = Util.get_client_ip(request)
            tipo = persona.tipo_documento
            print(tipo.pk)
            print(type(tipo.pk))
            descripcion = {"Mensaje":"Se actualiza la autorización de notificaciones", "tipo_documento": persona.tipo_documento.pk, "numero_documento":persona.numero_documento}

            nuevo = {}
            anterior = {}
            # Verifico que campos cambiaron y los añado (los campos con llave foranea siempre se guardan)
            if previous_user.acepta_notificacion_email != data['acepta_autorizacion_email']:
                nuevo['acepta_notificacion_email'] = data['acepta_autorizacion_email']
                anterior['acepta_notificacion_email'] = previous_user.acepta_notificacion_email

            if previous_user.acepta_notificacion_sms != data['acepta_autorizacion_sms']:
                nuevo['acepta_notificacion_sms'] = data['acepta_autorizacion_sms']
                anterior['acepta_notificacion_sms'] = previous_user.acepta_notificacion_sms

            valores_actualizados = {"update": {"Nuevo": nuevo, "Anterior": anterior}}

            auditoria_data = {
                "id_usuario": persona_,
                "id_modulo": 1,
                "cod_permiso": 'AC',
                "subsistema": 'SEGU',
                "dirip": dirip,
                "descripcion": json.dumps(descripcion),
                "valores_actualizados": json.dumps(valores_actualizados)
            }

            Util.save_auditoria(auditoria_data)

            if acepta_autorizacion_email and acepta_autorizacion_sms:
                return Response({'success':True, 'detail':'Autorización por correo electrónico y teléfono aceptada'}, status=status.HTTP_200_OK)
            elif acepta_autorizacion_email:
                return Response({'success':True, 'detail':'Autorización por correo electrónico aceptada'}, status=status.HTTP_200_OK)
            elif acepta_autorizacion_sms:
                return Response({'success':True, 'detail':'Autorización por teléfono aceptada'}, status=status.HTTP_200_OK)
            else:
                return Response({'success':True, 'detail':'Autorizacion no aceptada'}, status=status.HTTP_200_OK)
        else:
            raise ValidationError('No envió las autorizaciones')

class GetPersonasByTipoDocumentoAndNumeroDocumentoAdminUser(GetPersonasByTipoDocumentoAndNumeroDocumento):
    serializer_class = PersonasFilterAdminUserSerializer
    queryset = Personas.objects.all()



class GetPersonasByFiltersAdminUser(GetPersonasByFilters):
    serializer_class = PersonasFilterAdminUserSerializer
    queryset = Personas.objects.all()


class HistoricoRepresentLegalView(generics.ListAPIView):
    serializer_class = HistoricoRepresentLegalSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, id_persona_empresa):
        if id_persona_empresa:
            queryset = HistoricoRepresentLegales.objects.filter(id_persona_empresa=id_persona_empresa)
            if queryset:
                serializer = self.serializer_class(queryset, many=True)
                return Response({'success':True, 'detail':'Se encontraron los siguientes datos', 'data': serializer.data}, status=status.HTTP_200_OK)
            else:
                return Response({'success':False, 'detail':'No se encontraron datos relacionados a la busqueda', 'data': []}, status=status.HTTP_404_NOT_FOUND)
        else:
            raise NotFound('No se envio el id de persona empresa a busacar')


class ValidacionTokenView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        #received_token = request.query_params.get('token', None)
        received_token = request.data.get('token', None)

        if received_token is None:
            return Response({'success': False, 'detail': 'No se ha ingresado el token.'}, status=status.HTTP_400_BAD_REQUEST)

        generated_token = request.user

        try:
            decoded_token = jwt.decode(received_token, algorithms=[], options={"verify_signature": False})
            if decoded_token['user_id'] != generated_token.id_usuario:
                return Response({'success': False, 'detail': 'El token no coincide con el usuario autenticado.'}, status=status.HTTP_401_UNAUTHORIZED)
            return Response({'success': True, 'detail': 'El token es válido y coincide con el usuario autenticado.'}, status=status.HTTP_200_OK)
        except jwt.ExpiredSignatureError:
            return Response({'success': False, 'detail': 'El token ha expirado'}, status=status.HTTP_401_UNAUTHORIZED)
        except jwt.DecodeError:
            return Response({'success': False, 'detail': 'El token no es válido'}, status=status.HTTP_401_UNAUTHORIZED)



class DocumentosPersonaView(APIView):
    serializer_class = DocumentosPersonaSerializer

    def get(self, request):
        queryset = DocumentosPersona.objects.all()
        serializer = self.serializer_class(queryset, many=True)
        return Response({'success':True, 'detail':'Se encontraron los siguientes documentos', 'data':serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        print(request.FILES)
        data = DocumentosPersona.objects.create(
            archivo_rut=request.FILES.get('archivo')
        )
        print(data)
        # serializer = self.serializer_class(data=data)
        # serializer.is_valid(raise_exception=True)
        # serializer.save()
        return Response({'success':True, 'detail':'Se ha creado el documento'}, status=status.HTTP_201_CREATED)