"""Servicios de dominio del libro de visitas."""

from dateutil.relativedelta import relativedelta

from django.utils import timezone

from apps.core.validators import formatear_rut

from .models import PreAutorizacion, Visita


def visitante_reciente(condominio, rut):
    """Devuelve la última visita no anonimizada del condominio para un RUT,
    dentro de la ventana de retención (Ley N° 21.442), o None."""
    if condominio is None or not rut:
        return None
    limite = timezone.now() - relativedelta(months=condominio.meses_retencion_datos)
    return (
        Visita.objects.filter(
            unidad__torre__condominio=condominio,
            tipo_documento__in=[Visita.TipoDocumento.RUT, Visita.TipoDocumento.QR_CI_CHILE],
            rut_documento=rut,
            anonimizado=False,
            fecha_ingreso__gte=limite,
        )
        .order_by("-fecha_ingreso")
        .first()
    )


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
