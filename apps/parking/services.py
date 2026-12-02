"""Lógica de capacidad de estacionamientos de visita."""

from django.db.models import Sum

from .models import BloqueoEstacionamiento, EstacionamientoVisita


def capacidad_operativa(condominio) -> int:
    """Capacidad total menos los cupos bloqueados por mantención."""
    bloqueados = (
        BloqueoEstacionamiento.objects.filter(condominio=condominio, activo=True).aggregate(
            total=Sum("cantidad_bloqueada")
        )["total"]
        or 0
    )
    return max(0, condominio.capacidad_estacionamientos_total - bloqueados)


def estacionamientos_ocupados(condominio) -> int:
    """Estacionamientos ocupados con visita aún activa (sin salida)."""
    return EstacionamientoVisita.objects.filter(
        condominio=condominio, visita__fecha_salida__isnull=True
    ).count()


def cupos_libres(condominio) -> int:
    """Cupos disponibles, sin permitir valores negativos."""
    return max(0, capacidad_operativa(condominio) - estacionamientos_ocupados(condominio))
