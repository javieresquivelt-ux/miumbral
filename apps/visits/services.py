"""Servicios de dominio del libro de visitas."""

from dateutil.relativedelta import relativedelta

from django.utils import timezone

from apps.core.validators import formatear_rut
from apps.parking.models import EstacionamientoVisita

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


def patentes_recientes(condominio, rut, limite_items=5):
    """Patentes sugeridas para un RUT dentro de la ventana de retención.

    Deduplica normalizando (``strip().upper()``), excluye vacías, ``ANON`` y
    ``ANONIMIZADO``, y conserva el orden más reciente hasta ``limite_items``.
    """
    if condominio is None or not rut:
        return []
    limite = timezone.now() - relativedelta(months=condominio.meses_retencion_datos)
    patentes = (
        EstacionamientoVisita.objects.filter(
            condominio=condominio,
            visita__tipo_documento__in=[
                Visita.TipoDocumento.RUT,
                Visita.TipoDocumento.QR_CI_CHILE,
            ],
            visita__rut_documento=rut,
            visita__anonimizado=False,
            visita__fecha_ingreso__gte=limite,
            oculta_sugerencia=False,
        )
        .exclude(patente="")
        .order_by("-hora_inicio")
        .values_list("patente", flat=True)
    )

    sugeridas = []
    vistas = set()
    for patente in patentes:
        normalizada = (patente or "").strip().upper()
        if not normalizada or normalizada in {"ANON", "ANONIMIZADO"}:
            continue
        if normalizada in vistas:
            continue
        vistas.add(normalizada)
        sugeridas.append(normalizada)
        if len(sugeridas) >= limite_items:
            break
    return sugeridas


def visita_excedida(visita, ahora=None) -> bool:
    """Indica si una visita está (o estuvo) fuera del límite de 4 horas.

    Se considera excedida si su estacionamiento tiene `tiempo_excedido=True`
    (marcado en checkout) o, si sigue activa, si ya superó `hora_limite`.
    Las visitas sin estacionamiento nunca están excedidas.
    """
    estacionamiento = getattr(visita, "estacionamiento", None)
    if estacionamiento is None:
        return False
    if estacionamiento.tiempo_excedido:
        return True
    if visita.fecha_salida is None:
        ahora = ahora or timezone.now()
        return ahora > estacionamiento.hora_limite
    return False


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
