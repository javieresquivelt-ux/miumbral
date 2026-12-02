"""Servicios de dominio del libro de visitas."""

from django.utils import timezone

from apps.core.validators import formatear_rut

from .models import PreAutorizacion


def preautorizacion_vigente(unidad, rut):
    """Devuelve la pre-autorización vigente para hoy (no usada) de una unidad, o None."""
    if unidad is None or not rut:
        return None
    rut_normalizado = formatear_rut(rut)
    if not rut_normalizado:
        return None
    return (
        PreAutorizacion.objects.filter(
            unidad=unidad,
            rut_visitante=rut_normalizado,
            fecha_programada=timezone.localdate(),
            utilizada=False,
        )
        .first()
    )
