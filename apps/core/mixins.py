"""Mixins reutilizables de multi-tenancy y control de acceso (RBAC)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class TenantQuerySetMixin:
    """Fuerza el filtrado por el condominio activo del request (anti-IDOR).

    Atributos:
        tenant_lookup: ruta del campo FK hacia el condominio (ej. ``condominio``,
            ``torre__condominio`` o ``unidad__torre__condominio``).
    """

    tenant_lookup = "condominio"

    def get_queryset(self):
        queryset = super().get_queryset()
        condominio = self.request.condominio_activo
        if condominio is None:
            return queryset.none()
        return queryset.filter(**{self.tenant_lookup: condominio})


class RoleRequiredMixin:
    """Restringe una vista a un conjunto de roles permitidos.

    Atributos:
        roles_permitidos: iterable de roles (``ADMIN``, ``CONSERJE``,
            ``COMITE``, ``RESIDENTE``) autorizados para acceder a la vista.
    """

    roles_permitidos = ()

    def dispatch(self, request, *args, **kwargs):
        membresia = getattr(request, "membresia_activa", None)
        if membresia is None or membresia.rol not in self.roles_permitidos:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class SuperuserRequiredMixin(LoginRequiredMixin):
    """Restringe la vista a superusuarios de la plataforma.

    Un ADMIN de edificio (miembro con rol ADMIN) **no** es superusuario y
    recibe 403: este mantenedor gestiona la plataforma completa, no un tenant.
    """

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_superuser:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
