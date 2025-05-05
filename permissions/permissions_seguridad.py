from rest_framework.permissions import BasePermission
from django.db.models import Q
from seguridad.models.seguridad_models import PermisosModuloRol, UsuariosRol


#ADMINISTRACION DE DOCUMENTOS DE IDENTIFICACION
class PermisoCrearDocumentosDeIdentificacion(BasePermission):
    message = 'No tiene permiso para crear en administración de documentos de identificación.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=1))
            if permisos_modulo_rol:
                return True

        return False
    

class PermisoActualizarDocumentosDeIdentificacion(BasePermission):
    message = 'No tiene permiso para consultar en administración de documentos de identificación.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=2))
            if permisos_modulo_rol:
                return True

        return False
    
class PermisoConsultarDocumentosDeIdentificacion(BasePermission):
    message = 'No tiene permiso para consultar en administración de documentos de identificación.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=3))
            if permisos_modulo_rol:
                return True

        return False

class PermisoEliminarDocumentosDeIdentificacion(BasePermission):
    message = 'No tiene permiso para consultar en administración de documentos de identificación.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=4))
            if permisos_modulo_rol:
                return True

        return False

#ADMINISTRACION DE CARGOS
class PermisoCrearAdministracionDeCargos(BasePermission):
    message = 'No tiene permiso para crear en administración de cargos.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=5))
            if permisos_modulo_rol:
                return True

        return False

class PermisoActualizarAdministracionDeCargos(BasePermission):
    message = 'No tiene permiso para actualizar en administración de cargos.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=6))
            if permisos_modulo_rol:
                return True

        return False
    
class PermisoConsultarAdministracionDeCargos(BasePermission):
    message = 'No tiene permiso para consultar en administración de cargos.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=7))
            if permisos_modulo_rol:
                return True

        return False

class PermisoEliminarAdministracionDeCargos(BasePermission):
    message = 'No tiene permiso para eliminar en administración de cargos.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=8))
            if permisos_modulo_rol:
                return True

        return False

#CREACION DE USUARIO INTERNO
class PermisoCrearUsuarioInterno(BasePermission):
    message = 'No tiene permiso para la creacion de usuario interno.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=17))
            if permisos_modulo_rol:
                return True

        return False
    
class PermisoConsultarUsuarioInterno(BasePermission):
    message = 'No tiene permiso para la consulta de usuarios internos.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=19))
            if permisos_modulo_rol:
                return True

        return False


#ADMINISTRACION DE ROLES
class PermisoCrearAdministracionDeRoles(BasePermission):
    message = 'No tiene permiso para crear en administración de roles.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=20))
            if permisos_modulo_rol:
                return True

        return False


class PermisoActualizarAdministracionDeRoles(BasePermission):
    message = 'No tiene permiso para actualizar en administración de roles.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=21))
            if permisos_modulo_rol:
                return True

        return False

class PermisoConsultarAdministracionDeRoles(BasePermission):
    message = 'No tiene permiso para consultar en administración de roles.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=22))
            if permisos_modulo_rol:
                return True

        return False
    
class PermisoEliminarAdministracionDeRoles(BasePermission):
    message = 'No tiene permiso para eliminar en administración de roles.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=23))
            if permisos_modulo_rol:
                return True

        return False

# ADMINISTRACIÓN DE USUARIOS
class PermisoActualizarAdministracionUsuarios(BasePermission):
    message = 'No tiene permiso para actualizar en Administración de Usuarios'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=rol.id_rol) & Q(id_permiso_modulo=25))
            if permisos_modulo_rol:
                return True
        return False


class PermisoConsultarAdministracionUsuarios(BasePermission):
    message = 'No tiene permiso para consultar en Administración de Usuarios'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=rol.id_rol) & Q(id_permiso_modulo=26))
            if permisos_modulo_rol:
                return True
        return False
    
# DELEGACIÓN DEL ROL DE SUPER USUARIO
class PermisoConsultarDelegacionSuperUsuario(BasePermission):
    message = 'No tiene permiso para consultar la delegación del rol de super usuario'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=22))
            if permisos_modulo_rol:
                return True

        return False

class PermisoDelegarRolSuperUsuario(BasePermission):
    message = 'No tiene permiso para delegar el rol de super usuario a otra persona'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=21))
            if permisos_modulo_rol:
                return True

        return False

