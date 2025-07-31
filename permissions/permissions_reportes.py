from rest_framework.permissions import BasePermission
from django.db.models import Q
from seguridad.models.seguridad_models import PermisosModuloRol, UsuariosRol


# Módulo "Reporte Libro de Compra"
class PermisoConsultarReporteLibroCompra(BasePermission):
    message = 'No tiene permiso para consultar en reporte libro de compra.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=83))
            if permisos_modulo_rol:
                return True

        return False


#REPORTE CONSOLIDADO DE PAGO
class PermisoConsultarReporteConsolidadoPago(BasePermission):
    message = 'No tiene permiso para consultar en reporte consolidado de pago.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=84))
            if permisos_modulo_rol:
                return True

        return False
    
#REPORTE SABANA DE EXPORTACION
class PermisoConsultarReporteSabanaExportacion(BasePermission):
    message = 'No tiene permiso para consultar en reporte sabana de exportacion.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=85))
            if permisos_modulo_rol:
                return True

        return False
    

#REPORTE DE PAGO DE CUOTA DE FOMENTO
class PermisoConsultarReportePagoCuotaFomento(BasePermission):
    message = 'No tiene permiso para consultar en reporte de pago de cuota de fomento.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=86))
            if permisos_modulo_rol:
                return True

        return False
    

#REPORTE DE PRECIO NACIONAL
class PermisoConsultarReportePrecioNacional(BasePermission):
    message = 'No tiene permiso para consultar en reporte de precio nacional.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=87))
            if permisos_modulo_rol:
                return True

        return False
    
#REPORTE CONSOLIDADO DE PRODUCCION NACIONAL
class PermisoConsultarReporteConsolidadoProduccionNacional(BasePermission):
    message = 'No tiene permiso para consultar en reporte consolidado de produccion nacional.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=88))
            if permisos_modulo_rol:
                return True

        return False
    

#REPORTE CONSOLIDADO DE CUOTAS DE FOMENTO
class PermisoConsultarReporteConsolidadoCuotasFomento(BasePermission):
    message = 'No tiene permiso para consultar en reporte consolidado de cuotas de fomento.'
    def has_permission(self, request, view):
        id_user = request.user.id_usuario
        user_roles = UsuariosRol.objects.filter(id_usuario=id_user)

        for rol in user_roles:
            id_rol=  rol.id_rol
            permisos_modulo_rol = PermisosModuloRol.objects.filter(Q(id_rol=id_rol) & Q(id_permiso_modulo=89))
            if permisos_modulo_rol:
                return True

        return False