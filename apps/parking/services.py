"""Lógica de capacidad de estacionamientos de visita.

Semántica de los bloqueos (aditivos por diseño):
- ``Estacionamiento.bloqueado``: bloqueo **estructural / de mantenedor**, dado
  de alta por ADMIN en el mantenedor de estacionamientos; descuenta 1 cupo por
  espacio marcado como bloqueado.
- ``BloqueoEstacionamiento``: bloqueo **temporal de conserjería**, con una
  cantidad arbitraria de cupos; descuenta la suma de los bloqueos activos.

Ambos se descuentan juntos de la capacidad total. No deben solaparse sobre el
mismo espacio físico: si un ADMIN bloquea "V-01" en el mantenedor, el conserje
no debe crear además un ``BloqueoEstacionamiento`` para ese mismo espacio.
"""

from django.db.models import Sum

from .models import BloqueoEstacionamiento, Estacionamiento, EstacionamientoVisita


def capacidad_total(condominio) -> int:
    """Capacidad total del condominio.

    El mantenedor de estacionamientos es la fuente de verdad: si hay espacios
    registrados, el total es la cantidad de espacios (incluidos los bloqueados,
    que se descuentan de la capacidad operativa). Si no hay espacios yet,
    se usa ``Condominio.capacidad_estacionamientos_total`` como fallback.
    """
    espacios = Estacionamiento.objects.filter(condominio=condominio).count()
    return espacios if espacios > 0 else condominio.capacidad_estacionamientos_total


def capacidad_operativa(condominio) -> int:
    """Capacidad total menos bloqueos estructurales y temporales (aditivos)."""
    bloqueos_temporales = (
        BloqueoEstacionamiento.objects.filter(condominio=condominio, activo=True).aggregate(
            total=Sum("cantidad_bloqueada")
        )["total"]
        or 0
    )
    bloqueos_estructurales = Estacionamiento.objects.filter(
        condominio=condominio, bloqueado=True
    ).count()
    return max(
        0,
        capacidad_total(condominio) - bloqueos_temporales - bloqueos_estructurales,
    )


def estacionamientos_ocupados(condominio) -> int:
    """Estacionamientos ocupados con visita aún activa (sin salida)."""
    return EstacionamientoVisita.objects.filter(
        condominio=condominio, visita__fecha_salida__isnull=True
    ).count()


def cupos_libres(condominio) -> int:
    """Cupos disponibles, sin permitir valores negativos."""
    return max(0, capacidad_operativa(condominio) - estacionamientos_ocupados(condominio))
