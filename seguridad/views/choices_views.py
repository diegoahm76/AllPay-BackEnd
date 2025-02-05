from seguridad.choices.subsistemas_choices import subsistemas_CHOICES
from seguridad.choices.cod_permiso_choices import cod_permiso_CHOICES
from seguridad.choices.opciones_usuario_choices import opciones_usuario_CHOICES
from seguridad.choices.tipo_usuario_choices import tipo_usuario_CHOICES
from seguridad.choices.direcciones_choices import direcciones_CHOICES
from seguridad.choices.tipo_documento_choices import tipo_documento_CHOICES
from seguridad.choices.tipo_persona_choices import tipo_persona_CHOICES
from seguridad.choices.cod_naturaleza_empresa_choices import cod_naturaleza_empresa_CHOICES
from seguridad.choices.tipo_direccion_choices import tipo_direccion_CHOICES
from seguridad.choices.sexo_choices import sexo_CHOICES
from rest_framework.views import APIView
from rest_framework.response import Response

class SubsistemasChoices(APIView):
    def get(self,request):
        choices = subsistemas_CHOICES
        return Response(choices)

class CodPermisoChoices(APIView):
    def get(self,request):
        choices = cod_permiso_CHOICES
        return Response(choices)
    
class OpcionesUsuarioChoices(APIView):
    def get(self,request):
        choices = opciones_usuario_CHOICES
        return Response(choices)
    
class TipoUsuarioChoices(APIView):
    def get(self,request):
        choices = tipo_usuario_CHOICES
        return Response(choices)
    
class DireccionesChoices(APIView):
    def get(self,request):
        choices = direcciones_CHOICES
        return Response(choices)
    

class TipoDocumentoChoices(APIView):
    def get(self,request):
        choices = tipo_documento_CHOICES
        return Response(choices)

class TipoPersonaChoices(APIView):
    def get(self,request):
        choices = tipo_persona_CHOICES
        return Response(choices)

class CodNaturalezaEmpresaChoices(APIView):
    def get(self,request):
        choices = cod_naturaleza_empresa_CHOICES
        return Response(choices)

class TipoDireccionChoices(APIView):
    def get(self,request):
        choices = tipo_direccion_CHOICES
        return Response(choices)
    
class SexoChoices(APIView):
    def get(self,request):
        choices = sexo_CHOICES
        return Response(choices)
    