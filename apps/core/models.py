"""Modelos núcleo multi-comunidad de MiUmbral.

Contiene `Condominio` (entidad raíz de aislamiento lógico) y `AuditLog`
(bitácora inmutable de auditoría, Ley N° 21.442).
"""

from django.conf import settings
from django.db import models


class Condominio(models.Model):
    """Comunidad/edificio que opera como tenant lógico de la plataforma."""

    nombre = models.CharField(max_length=150)
    direccion = models.CharField(max_length=255, blank=True)
    capacidad_estacionamientos_total = models.PositiveIntegerField(default=10)
    meses_retencion_datos = models.PositiveIntegerField(default=12)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Condominio"
        verbose_name_plural = "Condominios"

    def __str__(self):
        return self.nombre


class AuditLog(models.Model):
    """Bitácora inmutable de acciones sensibles por condominio."""

    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    accion = models.CharField(max_length=80)
    detalle = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Evento de auditoría"
        verbose_name_plural = "Eventos de auditoría"
        ordering = ["-timestamp"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValueError("AuditLog es inmutable y no puede modificarse.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("AuditLog es inmutable y no puede eliminarse.")

    def __str__(self):
        return f"{self.accion} ({self.timestamp:%Y-%m-%d %H:%M})"
