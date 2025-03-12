from rest_framework.permissions import BasePermission
from django.db.models import Q
from seguridad.models.seguridad_models import PermisosModuloRol, UsuariosRol

class PermisoBaseAdministracionUsuarios(BasePermission):
    """
    Permiso base para verificar si el usuario tiene un permiso específico en Administración de Usuarios.
    """
    message = "No tiene los permisos necesarios."

    def __init__(self, id_permiso_modulo):
        self.id_permiso_modulo = id_permiso_modulo

    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            if PermisosModuloRol.objects.filter(Q(id_rol=rol.id_rol) & Q(id_permiso_modulo=self.id_permiso_modulo)).exists():
                return True
        return False


class PermisoCrearAdministracionUsuarios(PermisoBaseAdministracionUsuarios):
    """
    Permiso para verificar si el usuario puede crear en Administración de Usuarios.
    """
    def __init__(self):
        super().__init__(1)  # IdPermisos_Modulo para "Crear"
    message = "No tiene permiso para crear en Administración de Usuarios"


class PermisoActualizarAdministracionUsuarios(PermisoBaseAdministracionUsuarios):
    """
    Permiso para verificar si el usuario puede actualizar en Administración de Usuarios.
    """
    def __init__(self):
        super().__init__(2)  # IdPermisos_Modulo para "Actualizar"
    message = "No tiene permiso para actualizar en Administración de Usuarios"


class PermisoConsultarAdministracionUsuarios(PermisoBaseAdministracionUsuarios):
    """
    Permiso para verificar si el usuario puede consultar en Administración de Usuarios.
    """
    def __init__(self):
        super().__init__(3)  # IdPermisos_Modulo para "Consultar"
    message = "No tiene permiso para consultar en Administración de Usuarios"


class PermisoEliminarAdministracionUsuarios(PermisoBaseAdministracionUsuarios):
    """
    Permiso para verificar si el usuario puede eliminar en Administración de Usuarios.
    """
    def __init__(self):
        super().__init__(4)  # IdPermisos_Modulo para "Borrar"
    message = "No tiene permiso para eliminar en Administración de Usuarios"
