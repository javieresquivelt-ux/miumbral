"""Permisos de DRF por rol, basados en la membresía activa del request."""

from rest_framework.permissions import BasePermission

from apps.accounts.models import MembresiaCondominio


def _rol(request):
    membresia = getattr(request, "membresia_activa", None)
    return membresia.rol if membresia is not None else None


class IsConserje(BasePermission):
    """Permite escritura a ADMIN y CONSERJE."""

    def has_permission(self, request, view):
        return _rol(request) in (
            MembresiaCondominio.Rol.ADMIN,
            MembresiaCondominio.Rol.CONSERJE,
        )


class IsOperativoRead(BasePermission):
    """Permite lectura a ADMIN, CONSERJE y COMITE."""

    def has_permission(self, request, view):
        return _rol(request) in (
            MembresiaCondominio.Rol.ADMIN,
            MembresiaCondominio.Rol.CONSERJE,
            MembresiaCondominio.Rol.COMITE,
        )
