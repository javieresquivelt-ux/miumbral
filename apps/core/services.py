"""Servicios de dominio del núcleo (MiUmbral).

Las vistas y comandos delegan aquí la lógica de negocio para mantenerlas
delgadas y testeables.
"""

from .models import AuditLog


def registrar_audit_log(condominio, usuario, accion, detalle=""):
    """Crea un evento de auditoría inmutable asociado a un condominio."""
    return AuditLog.objects.create(
        condominio=condominio,
        usuario=usuario,
        accion=accion,
        detalle=detalle,
    )
